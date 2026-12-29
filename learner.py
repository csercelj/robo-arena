"""Self-play training (PPO). Start it with train.bat, not directly.

Each round: many fights run with the newest brains, then both brains are
adjusted so that decisions that worked out better than expected become more
likely. Then the next round starts.
"""
import argparse
import copy
import csv
import multiprocessing as mp
import random
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

import torch
from torch import nn

from brain import CHOICES, FOLDER, NAMES, SIZE_IN, SIZE_OUT, load, save, swap_in
from arena import LEARNING, PAIRS
from fights import FOCUS, TRAINED, WEAKER, plan, worker
from recording import HISTORY, LIVE, LIVE_PAIRS, record, record_live, save_levels, weaker_version

NAMES = NAMES[:LEARNING]

ARENAS = 360           # fights per process: 4 for each pair, 24 with a newcomer
STEPS = 128            # decisions per fight and round
HIDDEN = 256           # brain size
LEARN_RATE = 3e-4
PASSES = 3             # how often each round's fights are studied
BATCH = 4096
LOOK_AHEAD = 0.998     # how much later rewards count (1 = as much as rewards now)
SMOOTHING = 0.95
CURIOSITY = 0.01       # reward for staying unpredictable, so they keep trying things
CLIP = 0.2             # largest change per round, keeps learning stable
KEEP_OLD_EVERY = 25    # rounds between saved versions (old rivals, and fights for replay.bat)
SAVE_EVERY = 5
LIVE_EVERY = 5         # rounds between new fights in the live window

# How good the weaker enemies of the newcomers are: 0 is the first version of a robot, 1 the
# newest. A newcomer who wins often gets better ones, and one who loses often gets easier ones.
WATCHED = 40           # fights that count for this
TOO_EASY, TOO_HARD = 0.6, 0.4
LEVEL_STEP = 0.03
CHECKPOINT = FOLDER / "training.pt"


def network(size_out, last_scale):
    layers = [nn.Linear(SIZE_IN, HIDDEN), nn.ReLU(), nn.Linear(HIDDEN, HIDDEN), nn.ReLU(),
              nn.Linear(HIDDEN, size_out)]
    for layer in layers[::2]:
        nn.init.orthogonal_(layer.weight, 2 ** 0.5)
        nn.init.zeros_(layer.bias)
    nn.init.orthogonal_(layers[-1].weight, last_scale)
    return nn.Sequential(*layers)


def widen(table):
    """Add inputs that count nothing yet, if a brain is older than the newest robot."""
    if table.dim() != 2 or not SIZE_IN - 90 < table.shape[1] < SIZE_IN or table.shape[0] != HIDDEN \
            or table.shape[1] == HIDDEN:
        return table
    return nn.functional.pad(table, (0, SIZE_IN - table.shape[1]))


class Student:
    """One robot's brain plus a judge that guesses how well a fight is going."""

    def __init__(self, device):
        self.device = device
        self.brain = network(SIZE_OUT, 0.01).to(device)
        self.judge = network(1, 1.0).to(device)
        self.params = [*self.brain.parameters(), *self.judge.parameters()]
        self.optimizer = torch.optim.Adam(self.params, LEARN_RATE, eps=1e-5)

    def weights(self):
        out = []
        for layer in self.brain:
            if isinstance(layer, nn.Linear):
                out += [layer.weight.detach().T.cpu().numpy().copy(),
                        layer.bias.detach().cpu().numpy().copy()]
        return out

    def state(self):
        return [self.brain.state_dict(), self.judge.state_dict(), self.optimizer.state_dict()]

    def restore(self, state):
        brain, judge, optimizer = state
        for weights in (brain, judge):
            weights["0.weight"] = widen(weights["0.weight"])
        for memory in optimizer["state"].values():
            for name in ("exp_avg", "exp_avg_sq"):
                memory[name] = widen(memory[name])
        for part, saved in zip((self.brain, self.judge, self.optimizer), (brain, judge, optimizer)):
            part.load_state_dict(saved)

    def healthy(self):
        """A brain with a number that is not finite can never fight or learn again."""
        return all(torch.isfinite(table).all() for table in self.params)

    def learn_safely(self, *fights):
        """Learn from these fights, but forget them again if that broke the brain."""
        before = copy.deepcopy(self.state())
        self.learn(*fights)
        if self.healthy():
            return True
        self.restore(before)
        return False

    def learn(self, seen, picks, likely, reward, done):
        with torch.no_grad():
            value = self.judge(seen).squeeze(-1)
            better = torch.zeros_like(reward)
            running = torch.zeros_like(reward[0])
            for t in range(len(reward) - 1, -1, -1):
                alive = 1 - done[t]
                surprise = reward[t] + LOOK_AHEAD * alive * value[t + 1] - value[t]
                running = surprise + LOOK_AHEAD * SMOOTHING * alive * running
                better[t] = running
            target = (better + value[:-1]).flatten()
            better = better.flatten()
            seen = seen[:-1].flatten(0, 1)
            picks = picks.flatten(0, 1)
            likely = likely.flatten()

        for _ in range(PASSES):
            change = []
            for rows in torch.randperm(len(seen), device=self.device).split(BATCH):
                if len(rows) < BATCH // 2:
                    continue
                now, surprise_level = 0, 0
                for group, scores in enumerate(self.brain(seen[rows]).split(CHOICES, dim=1)):
                    logs = scores.log_softmax(1)
                    now = now + logs.gather(1, picks[rows, group:group + 1]).squeeze(1)
                    surprise_level = surprise_level - (logs.exp() * logs).sum(1)
                ratio = (now - likely[rows]).exp()
                gain = better[rows]
                gain = (gain - gain.mean()) / (gain.std() + 1e-8)
                act_loss = -torch.min(ratio * gain, ratio.clamp(1 - CLIP, 1 + CLIP) * gain).mean()
                judge_loss = (self.judge(seen[rows]).squeeze(-1) - target[rows]).pow(2).mean()
                loss = act_loss + 0.5 * judge_loss - CURIOSITY * surprise_level.mean()
                self.optimizer.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(self.params, 0.5)
                self.optimizer.step()
                change.append((ratio.detach() - 1 - (now - likely[rows]).detach()).mean())
            if torch.stack(change).mean() > 0.03:   # changed enough for this round
                break


def open_live_window():
    LIVE.unlink(missing_ok=True)       # do not start with a fight from last time
    python = Path(sys.executable).with_name("pythonw.exe")
    subprocess.Popen([python if python.exists() else sys.executable,
                      Path(__file__).with_name("live.py")],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL)


def receive(pipe):
    while not pipe.poll(0.2):      # wait in short pieces, so Ctrl+C works
        pass
    return pipe.recv()


def main():
    parser = argparse.ArgumentParser(description="Train the robots by letting them fight.")
    parser.add_argument("--minutes", type=float, help="stop after this many minutes")
    parser.add_argument("--processes", type=int, default=max(1, mp.cpu_count() - 2))
    parser.add_argument("--new", action="store_true",
                        help="start from zero (the old brains are kept in a backup folder)")
    parser.add_argument("--no-window", action="store_true", help="do not open the live window")
    args = parser.parse_args()

    if args.new and FOLDER.exists():
        backup = FOLDER.with_name(time.strftime("brains backup %Y-%m-%d %H-%M-%S"))
        FOLDER.rename(backup)
        print(f"Old brains moved to '{backup.name}'.")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    students = [Student(device) for _ in NAMES]
    rounds = decisions = 0
    trained = 0.0                  # seconds, over all sessions
    levels = {pair: 0.0 for pair in WEAKER}
    lately = {pair: deque(maxlen=WATCHED) for pair in WEAKER}    # did the newcomer win?
    if CHECKPOINT.exists():
        saved = torch.load(CHECKPOINT, map_location=device, weights_only=True)
        for student, state in zip(students, saved["students"]):
            student.restore(state)
        rounds, decisions, trained = saved["rounds"], saved["decisions"], saved["trained"]
        levels.update({pair: saved["levels"][f"{NAMES[pair[0]]} {NAMES[pair[1]]}"] for pair in levels
                       if f"{NAMES[pair[0]]} {NAMES[pair[1]]}" in saved.get("levels", {})})
        print(f"Continuing after {trained / 60:.0f} minutes of training.")
    old = [[load(path) for path in sorted(HISTORY.glob(f"{name}_*.npz"))] for name in NAMES]
    for brains, student in zip(old, students):
        if not brains:                 # a new robot has no older versions yet
            brains.append(student.weights())

    def save_all():
        for name, student in zip(NAMES, students):
            save(FOLDER / f"{name}.npz", student.weights())
        temporary = CHECKPOINT.with_suffix(".tmp")
        torch.save(dict(students=[s.state() for s in students], rounds=rounds,
                        decisions=decisions, trained=trained,
                        levels={f"{NAMES[a]} {NAMES[b]}": level for (a, b), level in levels.items()}),
                   temporary)
        save_levels(levels)
        swap_in(temporary, CHECKPOINT, 400)      # another program may be reading it right now

    pipes = []
    for k in range(args.processes):
        ours, theirs = mp.Pipe()
        mp.Process(target=worker, args=(theirs, ARENAS, random.randrange(2 ** 31)),
                   daemon=True).start()
        theirs.close()
        pipes.append(ours)
    print(f"Training on {torch.cuda.get_device_name(0) if device == 'cuda' else 'the processor'}"
          f" with {args.processes} fight processes. Press Ctrl+C to stop and save.", flush=True)
    if FOCUS:
        print(f"All robots learn. The {FOCUS} bot is in every fight.", flush=True)

    FOLDER.mkdir(exist_ok=True)
    log_path = FOLDER / "training_log_10_robots.csv"
    new_log = not log_path.exists()
    log = open(log_path, "a", newline="", encoding="utf-8")
    writer = csv.writer(log)
    if new_log:
        writer.writerow(["minutes", "decisions", "matches", "knockout_share", "average_seconds"]
                        + [f"{NAMES[a]}_wins_against_{NAMES[b]}" for a, b in PAIRS])

    if not args.no_window:
        open_live_window()
    results = []
    recent = {pair: deque(maxlen=200) for pair in PAIRS}   # did the left robot win?
    kinds, newest_there = plan(ARENAS)
    # For every robot: where it played with its newest brain, over all processes.
    spots = [torch.from_numpy(((kinds == k) & newest_there)).to(device).repeat(1, args.processes)
             for k in range(len(NAMES))]
    start = last = time.time()
    try:
        while args.minutes is None or time.time() - start < args.minutes * 60:
            newest = [s.weights() for s in students]
            if rounds % KEEP_OLD_EVERY == 0:
                for i, name in enumerate(NAMES):
                    save(HISTORY / f"{name}_{rounds:06d}.npz", newest[i])
                    old[i].append(newest[i])
                record(rounds, trained / 60, newest)   # for replay.bat
            if rounds % LIVE_EVERY == 0:
                pair = LIVE_PAIRS[rounds // LIVE_EVERY % len(LIVE_PAIRS)]      # take turns
                wins = recent[pair]
                record_live(trained / 60, newest, pair,
                            sum(wins) / len(wins) if len(wins) >= 30 else None)
            for pipe in pipes:
                rivals = [random.choice(brains) for brains in old]
                weaker = {pair: weaker_version(old[pair[0]], level) for pair, level in levels.items()}
                pipe.send((STEPS, newest, rivals, weaker))
            parts = [receive(pipe) for pipe in pipes]

            def join(k, axis):
                return torch.cat([torch.from_numpy(p[k]) for p in parts], axis).to(device)
            seen, picks, likely, reward = join(0, 2), join(1, 2).long(), join(2, 2), join(3, 2)
            done = join(4, 1)
            both_done = torch.stack([done, done])
            for name, student, mine in zip(NAMES, students, spots):
                # From (side, step, arena) to (step, place where this robot played).
                def played(table):
                    return table.transpose(1, 2)[mine].transpose(0, 1)
                if not student.learn_safely(played(seen), played(picks), played(likely),
                                            played(reward), played(both_done)):
                    print(f"WARNING: round {rounds} broke the {name} bot's brain, so it was "
                          "undone.", flush=True)

            for part in parts:
                results += part[5]
                for left, right, winner, *_ in part[5]:
                    recent[left, right].append(winner == 0)
                for left, right, won in part[6]:
                    lately[left, right].append(won)
            for pair, wins in lately.items():
                if len(wins) == WATCHED:
                    share = sum(wins) / WATCHED
                    if share > TOO_EASY or share < TOO_HARD:
                        change = LEVEL_STEP if share > TOO_EASY else -LEVEL_STEP
                        levels[pair] = min(1.0, max(0.0, levels[pair] + change))
                        wins.clear()
            rounds += 1
            decisions += STEPS * ARENAS * len(pipes)
            now = time.time()
            trained += now - last
            last = now
            if rounds % SAVE_EVERY == 0:
                save_all()
            if rounds % SAVE_EVERY == 0 and results:
                n = len(results)
                knockouts = sum(r[3] for r in results) / n
                seconds = sum(r[4] for r in results) / n
                shares = []
                for pair in PAIRS:
                    wins = [r[2] == 0 for r in results if r[:2] == pair]
                    shares.append(sum(wins) / len(wins) if wins else float("nan"))
                writer.writerow([round(trained / 60, 2), decisions, n, round(knockouts, 3),
                                 round(seconds, 1)] + [round(share, 3) for share in shares])
                log.flush()
                words = ", ".join(f"{NAMES[a]} {share:.0%} against {NAMES[b]}"
                                  for (a, b), share in zip(PAIRS, shares) if (a, b) in TRAINED)
                print(f"{trained / 60:6.1f} min | {decisions / 1e6:6.1f} million decisions | "
                      f"{n:4d} matches: {knockouts:4.0%} knockouts, {seconds:4.1f} s long | "
                      f"wins: {words}", flush=True)
                if levels:
                    print("       weaker enemies: " + ", ".join(
                        f"{NAMES[a]} for {NAMES[b]} {level:.2f}" for (a, b), level in levels.items()), flush=True)
                results = []
    except KeyboardInterrupt:
        print("Stopping...")
    save_all()
    record(rounds, trained / 60, [s.weights() for s in students])
    log.close()
    print("Saved. Start watch.bat to see them fight, or replay.bat to see how they learned.")
