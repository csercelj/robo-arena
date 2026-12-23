"""Training fights. Several copies of this run at once, one per processor thread."""
import math
import random

import numpy as np

from arena import FLOOR, PAIRS, ROBOTS, WIDTH, Arena
from brain import (CHOICES, DECIDE_EVERY, SIZE_IN, Eyes, choose, decode, observe, think)

# ---- Rewards: what the robots are trying to achieve ----
WIN = 1.0               # knocked the enemy out
LOSE = -1.0             # got knocked out
BOTH_OUT = -0.5         # both knocked out in the same moment
TIME_UP_AHEAD = -0.5    # time ran out with more health: still bad, finish the fight!
TIME_UP_BEHIND = -1.0   # time ran out with less or equal health: as bad as losing
DAMAGE = 0.3            # for taking the enemy's whole health, minus the same for your own


def final_rewards(arena):
    a, b = arena.robots
    if a.health <= 0 and b.health <= 0:
        return BOTH_OUT, BOTH_OUT
    if b.health <= 0:
        return WIN, LOSE
    if a.health <= 0:
        return LOSE, WIN
    return tuple(TIME_UP_AHEAD if arena.winner == i else TIME_UP_BEHIND for i in (0, 1))


def random_start(arena, rng):
    """Start somewhere in the middle of a fight, so every situation is practised."""
    left = rng.uniform(80, WIDTH - 200)
    right = rng.uniform(left + 70, WIDTH - 80)
    spots = [left, right] if rng.random() < 0.5 else [right, left]
    for robot, x in zip(arena.robots, spots):
        robot.x = x
        robot.facing = rng.choice((-1, 1))
        robot.health = robot.spec.health * rng.uniform(0.25, 1)
        if rng.random() < 0.3:
            robot.y = rng.uniform(150, FLOOR - 20)
            robot.angle = rng.uniform(-math.pi, math.pi) if rng.random() < 0.5 else 0.0
            robot.on_ground = False
    arena.time_left = rng.uniform(8, 60)


def plan(count):
    """Who fights in which arena. Returns two tables with one row per side:
    which robot plays there, and whether it uses its newest brain. Every pair of
    robots gets the same number of arenas. In half of those both brains are the
    newest. In the rest one side uses an older one, so nobody forgets old tricks."""
    assert count % (4 * len(PAIRS)) == 0, "every pair needs a multiple of 4 arenas"
    kinds = np.empty((2, count), int)
    newest = np.ones((2, count), bool)
    each = count // len(PAIRS)
    for p, pair in enumerate(PAIRS):
        start = p * each
        kinds[:, start:start + each] = np.array(pair)[:, None]
        half, quarter = start + each // 2, each // 4
        newest[1, half:half + quarter] = False
        newest[0, half + quarter:start + each] = False
    return kinds, newest


class Fights:
    """A group of arenas."""

    def __init__(self, count, seed):
        self.rng = np.random.default_rng(seed)
        self.random = random.Random(seed)
        self.kinds, newest = plan(count)
        self.arenas = [Arena((ROBOTS[left], ROBOTS[right])) for left, right in self.kinds.T]
        self.eyes = [Eyes() for _ in range(count)]
        self.normal = [False] * count      # started like a real match?
        self.both_newest = newest[0] & newest[1]
        # For every robot: the places (side, arena) where it plays with each brain.
        self.new_spots = [np.nonzero((self.kinds == k) & newest) for k in range(len(ROBOTS))]
        self.old_spots = [np.nonzero((self.kinds == k) & ~newest) for k in range(len(ROBOTS))]
        for k in range(count):
            self._restart(k)

    def _restart(self, k):
        self.arenas[k].reset()
        self.eyes[k] = Eyes()
        self.normal[k] = self.random.random() < 0.5
        if not self.normal[k]:
            random_start(self.arenas[k], self.random)

    def _look(self):
        seen = np.empty((2, len(self.arenas), SIZE_IN), dtype=np.float32)
        mirror = [[], []]
        past = [eyes.look(arena) for eyes, arena in zip(self.eyes, self.arenas)]
        for i in (0, 1):
            rows = []
            for arena, before in zip(self.arenas, past):
                view, m = observe(arena, i, before)
                rows.append(view)
                mirror[i].append(m)
            seen[i] = rows
        return seen, mirror

    def run(self, steps, new_brains, old_brains):
        n = len(self.arenas)
        seen = np.empty((2, steps + 1, n, SIZE_IN), dtype=np.float32)
        picks = np.empty((2, steps, n, len(CHOICES)), dtype=np.int8)
        likely = np.empty((2, steps, n), dtype=np.float32)
        reward = np.zeros((2, steps, n), dtype=np.float32)
        done = np.zeros((steps, n), dtype=np.float32)
        results = []                       # (left robot, right robot, winner, knockout, seconds)

        view, mirror = self._look()
        for t in range(steps):
            seen[:, t] = view
            scores = np.empty((2, n, sum(CHOICES)), dtype=np.float32)
            for k in range(len(ROBOTS)):
                new, old = self.new_spots[k], self.old_spots[k]
                scores[new] = think(new_brains[k], view[new])
                scores[old] = think(old_brains[k], view[old])
            choices = []
            for i in (0, 1):
                picks[i, t], likely[i, t] = choose(scores[i], self.rng)
                choices.append(picks[i, t].tolist())

            for k, arena in enumerate(self.arenas):
                a, b = arena.robots
                before = a.health / a.spec.health, b.health / b.spec.health
                actions = (decode(choices[0][k], mirror[0][k]),
                           decode(choices[1][k], mirror[1][k]))
                for _ in range(DECIDE_EVERY):
                    arena.step(actions)
                    if arena.winner is not None:
                        break
                lost_a = before[0] - a.health / a.spec.health
                lost_b = before[1] - b.health / b.spec.health
                reward[0, t, k] = DAMAGE * (lost_b - lost_a)
                reward[1, t, k] = DAMAGE * (lost_a - lost_b)
                if arena.winner is not None:
                    end = final_rewards(arena)
                    reward[0, t, k] += end[0]
                    reward[1, t, k] += end[1]
                    done[t, k] = 1
                    if self.normal[k] and self.both_newest[k]:
                        results.append((*self.kinds[:, k].tolist(), arena.winner, min(a.health, b.health) <= 0,
                                        60 - arena.time_left))
                    self._restart(k)
            view, mirror = self._look()
        seen[:, steps] = view
        return seen, picks, likely, reward, done, results


def worker(pipe, count, seed):
    """Runs in its own process: receives brains, sends back finished fights."""
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)   # the main program handles Ctrl+C
    _be_polite()
    fights = Fights(count, seed)
    try:
        while True:
            pipe.send(fights.run(*pipe.recv()))
    except (EOFError, BrokenPipeError, OSError):
        pass                                       # training ended


def _be_polite():
    """Lower priority, so the computer stays usable while training."""
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass(ctypes.c_void_p(kernel.GetCurrentProcess()), 0x4000)
    except (ImportError, AttributeError):
        pass                                       # not on Windows
