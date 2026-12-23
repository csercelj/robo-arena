"""Saves fights during training, so replay.bat can show how the robots learned.

Every step of a fight is stored as numbers, so old fights still look the same
after the rules in arena.py change.
"""
import io
import math

import numpy as np

from arena import PAIRS, ROBOTS, Arena, Bullet
from brain import (DECIDE_EVERY, FOLDER, NAMES, Eyes, choose, decode, load, observe, swap_in,
                   think)

FIGHTS = FOLDER / "fights"
LIVE = FOLDER / "live.npz"         # the newest fight, for the live window

NUMBERS = ("x", "y", "vx", "facing", "angle", "health", "attack_charge", "guard",
           "stun", "down_timer", "spike_timer", "flip")
SWITCHES = ("on_ground", "blocking", "guard_broken", "jets_on")
BULLETS = 3                                # saved per moment, there are hardly ever more
MAYBE = ("attack_time", "charge")          # numbers that can also be None
EVENTS = ("hit", "block", "spike", "fall", "jump", "break", "cancel", "hook", "trip",
          "flash", "lift", "float", "bounce")
SPECIALS = (None, "aim", "out", "pull", "back", "slide", "glow", "flash",
            "crouch", "rise", "coil")


def _attacks(robot):
    """Everything that comes out of a gun. The gun bot sprays small shots while he rolls."""
    return robot.spec.heavy, robot.spec.stab, getattr(robot.spec.roll, "spray", None)


def _picture(arena):
    row = [arena.time_left]
    for r in arena.robots:
        row += [getattr(r, name) for name in NUMBERS + SWITCHES]
        row += [-1 if getattr(r, name) is None else getattr(r, name) for name in MAYBE]
        row.append(r.attack is r.spec.stab)
    row += [r.duck for r in arena.robots]
    for r in arena.robots:
        row += [SPECIALS.index(r.special), r.special_time, r.special_wait, r.hook_x, r.hook_y]
    for r in arena.robots:
        row += [r.stone, r.roll, r.roll_way]
    for k in range(BULLETS):
        if k < len(arena.bullets):
            b = arena.bullets[k]
            row += [1, arena.robots.index(b.owner), _attacks(b.owner).index(b.attack),
                    b.x, b.y, *b.way, b.charge]
        else:
            row += [0] * 8
    for k in range(BULLETS):                   # rings get bigger on their way
        row.append(arena.bullets[k].left if k < len(arena.bullets) else -1)
    row += [r.aim for r in arena.robots] + [r.fly for r in arena.robots]
    row += [r.roll_down for r in arena.robots]
    return row


def show(arena, row):
    """The reverse of _picture: put one saved moment into an arena."""
    values = iter(row.tolist())
    arena.time_left = next(values)
    for r in arena.robots:
        for name in NUMBERS:
            setattr(r, name, next(values))
        for name in SWITCHES:
            setattr(r, name, bool(next(values)))
        for name in MAYBE:
            value = next(values)
            setattr(r, name, None if value < 0 else value)
        r.attack = r.spec.stab if next(values) else r.spec.heavy
    for r in arena.robots:
        r.duck = next(values, 0.0)         # fights from before ducking lack it
    for r in arena.robots:                 # and older ones have no hook and slide
        r.special = SPECIALS[int(next(values, 0))]
        r.special_time, r.special_wait = next(values, 0.0), next(values, 0.0)
        r.hook_x, r.hook_y = next(values, 0.0), next(values, 0.0)
    for r in arena.robots:
        r.stone, r.roll, r.roll_way = next(values, 0.0), next(values, 0.0), next(values, 1)
    arena.bullets = []
    for _ in range(BULLETS):
        there, owner, stab, x, y, *way, charge = (next(values, 0.0) for _ in range(8))
        if there:
            b = Bullet(arena.robots[int(owner)])
            b.attack = _attacks(b.owner)[int(stab)]
            b.x, b.y, b.way, b.charge = x, y, tuple(way), charge
            arena.bullets.append(b)
    left = [next(values, -1) for _ in range(BULLETS)]
    for r in arena.robots:                 # before she could aim, her arm pointed forward
        r.aim = next(values, r.angle + (0 if r.facing > 0 else math.pi))
    for r in arena.robots:
        r.fly = next(values, 0.0)
    for r in arena.robots:
        r.roll_down = bool(next(values, 0))
    for b, b.left in zip(arena.bullets, left):
        if b.left < 0:                     # older fights lack it: measure from the arm
            x, y = b.owner.muzzle()
            b.left = max(0.0, b.attack.reach - math.hypot(b.x - x, b.y - y))


def _fight(brains, pair, rng):
    arena, eyes, rows, events = Arena(tuple(ROBOTS[k] for k in pair)), Eyes(), [], []
    while arena.winner is None:
        actions = []
        past = eyes.look(arena)
        for i in (0, 1):
            seen, m = observe(arena, i, past)
            picks, _ = choose(think(brains[pair[i]], np.array([seen], dtype=np.float32)), rng)
            actions.append(decode(picks[0].tolist(), m))
        for _ in range(DECIDE_EVERY):
            arena.step(actions)
            events += [(len(rows), EVENTS.index(kind), *rest) for kind, *rest in arena.events]
            rows.append(_picture(arena))
            if arena.winner is not None:
                break
    winner = -1 if arena.winner == "draw" else arena.winner
    return np.array(rows, np.float32), np.array(events, np.float32).reshape(-1, 6), winner


def fresh_fight(pair):
    """A new fight between the brains that were saved last."""
    brains = {k: load(FOLDER / f"{NAMES[k]}.npz") for k in pair}
    return _fight(brains, pair, np.random.default_rng())


def record(rounds, minutes, brains):
    """Let the brains fight a few times from the normal start and save it all."""
    data = {"minutes": minutes}
    for k, pair in enumerate(PAIRS):
        data[f"pair{k}"] = pair
        data[f"rows{k}"], data[f"events{k}"], data[f"winner{k}"] = _fight(
            brains, pair, np.random.default_rng(k))
    _save(FIGHTS / f"{rounds:06d}.npz", data)


def record_live(minutes, brains, pair, left_share):
    """Save one new fight for the live window."""
    rows, events, winner = _fight(brains, pair, np.random.default_rng())
    _save(LIVE, dict(minutes=minutes, pair0=pair, rows0=rows, events0=events, winner0=winner,
                     left_share=-1 if left_share is None else left_share))


def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with open(temporary, "wb") as file:
        np.savez_compressed(file, **data)
    swap_in(temporary, path)


def _load(path):
    return np.load(io.BytesIO(path.read_bytes()))      # closes the file right away


def load_share(path):
    """How many of the latest matches of this pair the left robot won, or None."""
    with _load(path) as data:
        share = float(data["left_share"]) if "left_share" in data.files else -1
    return None if share < 0 else share


def count_fights(path):
    """How many fights a step has: one for every pair of robots there was then."""
    with _load(path) as data:
        return sum(name.startswith("rows") for name in data.files)


def load_fight(path, k):
    """Returns minutes of training, both robots, the rows, the events and the winner."""
    with _load(path) as data:
        winner = int(data[f"winner{k}"])
        # Fights from before the gun bot do not say who fights.
        pair = data[f"pair{k}"].tolist() if f"pair{k}" in data.files else (0, 1)
        return (float(data["minutes"]), tuple(ROBOTS[kind] for kind in pair),
                data[f"rows{k}"], data[f"events{k}"], "draw" if winner < 0 else winner)
