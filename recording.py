"""Saves fights during training, so replay.bat can show how the robots learned.

Every step of a fight is stored as numbers, so old fights still look the same
after the rules in arena.py change.
"""
import io
import json
import math
import random

import numpy as np

from arena import PAIRS, ROBOTS, Arena, Bullet, Coal, Oil, Poison, Sai, Thorns
from brain import (DECIDE_EVERY, FOLDER, NAMES, Eyes, choose, decode, load, observe, swap_in,
                   think)

FIGHTS = FOLDER / "fights"
LIVE = FOLDER / "live.npz"         # the newest fight, for the live window
HISTORY = FOLDER / "history"       # older versions of all brains
LEVELS = FOLDER / "levels.json"    # how good the weaker enemies of a new robot are now
EARLY = 3              # above 1: small steps through the first versions, which improve fastest
SHOWN = PAIRS                     # which fights the replays show

# Write names here, such as ("squid", "old"), and the live window only shows fights with at
# least one of them. None shows all.
LIVE_ONLY = ("oven",)
LIVE_PAIRS = [pair for pair in PAIRS if LIVE_ONLY is None or any(NAMES[k] in LIVE_ONLY for k in pair)]
_far = -(-len(LIVE_PAIRS) // 3)            # mixed, or the newest robot would come only at the very end
LIVE_PAIRS = [LIVE_PAIRS[k] for start in range(_far) for k in range(start, len(LIVE_PAIRS), _far)]
LIVE_OFTEN = None                          # the newest robot is in every second fight, None for nobody
_often = [pair for pair in LIVE_PAIRS if any(NAMES[k] == LIVE_OFTEN for k in pair)]
_rest = [pair for pair in LIVE_PAIRS if pair not in _often]
if _often and _rest:
    LIVE_PAIRS = [pair for k in range(max(len(_often), len(_rest)))
                  for pair in (_often[k % len(_often)], _rest[k % len(_rest)])]

NUMBERS = ("x", "y", "vx", "facing", "angle", "health", "attack_charge", "guard",
           "stun", "down_timer", "spike_timer", "flip")
SWITCHES = ("on_ground", "blocking", "guard_broken", "jets_on")
DRIPS = 16             # drops of oil that fall at the same time
BULLETS = 3                                # saved per moment, there are hardly ever more
MAYBE = ("attack_time", "charge")          # numbers that can also be None
EVENTS = ("hit", "block", "spike", "fall", "jump", "break", "cancel", "hook", "trip",
          "flash", "lift", "float", "bounce", "poof", "poison", "pierce", "slam", "grind", "splash", "glue", "trap", "burst",
          "stomp", "boing", "burn", "bury", "bleed", "blast", "boom")
SPECIALS = (None, "aim", "out", "pull", "back", "slide", "glow", "flash",
            "crouch", "rise", "coil", "brew",
            "wind", "whirl", "plunge", "stuck", "tip", "wedge", "mist", "gulp", "spray", "sprout", "thorns",
            "hang", "drop", "squash", "heat", "beat", "cool", "inhale", "blow")
DROPS = 22                                 # and this many more with the squid bot, for ink and waves
SAIS = 2                                   # the ninja bot never has more in the air


def _attacks(robot):
    """Everything that comes out of a gun. The gun bot sprays small shots while he rolls,
    and the squid bot spits ink and sends waves."""
    return (robot.spec.heavy, robot.spec.stab,
            getattr(robot.spec.roll, "spray", None) or getattr(robot.spec.special, "shot", None),
            getattr(robot.spec.water, "loose", None))


def _bullet(arena, k):
    if k >= len(arena.bullets):
        return [0] * 8
    b = arena.bullets[k]
    there = {1: 2, -1: 3}.get(b.loop, 1)   # also which way a magic ball swings around
    return [there, arena.robots.index(b.owner), _attacks(b.owner).index(b.attack), b.x, b.y, *b.way, b.charge]


def _show_bullet(arena, values):
    there, owner, attack, x, y, *way, charge = (next(values, 0.0) for _ in range(8))
    if there:
        b = Bullet(arena.robots[int(owner)])
        b.attack = _attacks(b.owner)[int(attack)]
        b.x, b.y, b.way, b.charge = x, y, tuple(way), charge
        b.loop = {2: 1, 3: -1}.get(int(there), 0)
        arena.bullets.append(b)


def _picture(arena):
    row = [arena.time_left]
    for r in arena.robots:
        row += [getattr(r, name) for name in NUMBERS + SWITCHES]
        row += [-1 if getattr(r, name) is None else getattr(r, name) for name in MAYBE]
        row.append(3 if r.cutting else 2 if r.spec.air_stab and r.attack is r.spec.air_stab else r.attack is r.spec.stab)
    row += [r.duck for r in arena.robots]
    for r in arena.robots:
        row += [SPECIALS.index(r.special), r.special_time, r.special_wait, r.hook_x, r.hook_y]
    for r in arena.robots:
        row += [r.stone, r.roll, r.roll_way]
    for k in range(BULLETS):
        row += _bullet(arena, k)
    for k in range(BULLETS):                   # rings get bigger on their way
        row.append(arena.bullets[k].left if k < len(arena.bullets) else -1)
    row += [r.aim for r in arena.robots] + [r.fly for r in arena.robots]
    row += [r.roll_down for r in arena.robots]
    for r in arena.robots:
        row += [r.climb, r.hand]
        for k in range(SAIS):
            if k < len(r.sais):
                sai = r.sais[k]
                row += [1, sai.x, sai.y, *sai.way, sai.stuck is not None, sai.charge]
            else:
                row += [0] * 7
        row += [r.cloud.x, r.cloud.y, r.cloud.left] if r.cloud else [0, 0, 0]
    row += [r.teleport for r in arena.robots]
    for r in arena.robots:
        row += [r.rev, r.ride, r.track, r.skewer]
    row += [r.marked for r in arena.robots]
    for r in arena.robots:
        row += [r.tank, r.glue, r.bubble]
    if any(r.spec.water or r.spec.leap or r.spec.lob or isinstance(r.spec.special, Thorns) for r in arena.robots):
        for k in range(BULLETS, BULLETS + DROPS):
            row += _bullet(arena, k)
        for r in arena.robots:
            row += [-1 if r.surge is None else r.surge, r.wave]
        row += [r.buried for r in arena.robots]
    for r in arena.robots:
        if r.spec.lob:
            row += [1, r.coal.x, r.coal.y, r.coal.vx, r.coal.vy, r.coal.age, r.coal.lies] if r.coal else [0] * 7
    for r in arena.robots:
        if r.spec.slick:
            for k in range(r.spec.slick.most):
                if k < len(r.oil):
                    oil = r.oil[k]
                    row += [oil.left, oil.x1, oil.x2, oil.y, *(oil.fire or (-1, -1))]
                else:
                    row += [0] * 6
            row += [r.torch, bool(r.coal and r.coal.oily), r.blown, r.coal.fuse or 0 if r.coal else 0, r.coal_wait,
                    r.spark_wait, r.sparking]
            for k in range(DRIPS):
                row += [*r.drips[k][:2], r.drips[k][5]] if k < len(r.drips) else [0] * 3
    if any(r.spec.slick for r in arena.robots):
        for r in arena.robots:
            row += [r.oily, r.burning]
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
        r.attack = (r.spec.heavy, r.spec.stab, r.spec.air_stab, r.spec.throw and r.spec.throw.cut)[int(next(values))]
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
        _show_bullet(arena, values)
    left = [next(values, -1) for _ in range(BULLETS)]
    for r in arena.robots:                 # before she could aim, her arm pointed forward
        r.aim = next(values, r.angle + (0 if r.facing > 0 else math.pi))
    for r in arena.robots:
        r.fly = next(values, 0.0)
    for r in arena.robots:
        r.roll_down = bool(next(values, 0))
    for r in arena.robots:                 # fights from before the ninja bot lack this
        r.climb, r.hand = int(next(values, 0)), int(next(values, 0))
        r.sais, r.cloud = [], None
        for _ in range(SAIS):
            there, x, y, way_x, way_y, stuck, charge = (next(values, 0.0) for _ in range(7))
            if there:
                sai = Sai(r)
                sai.x, sai.y, sai.way, sai.charge = x, y, (way_x, way_y), charge
                sai.stuck = "ground" if stuck else None
                r.sais.append(sai)
        x, y, left_over = (next(values, 0.0) for _ in range(3))
        if left_over > 0:
            r.cloud = Poison(x, y, r.spec.special)
            r.cloud.left = left_over
    for r in arena.robots:
        r.teleport = next(values, 0.0)
    for r in arena.robots:                 # and these came with the knight bot
        r.rev, r.ride, r.track = (next(values, 0.0) for _ in range(3))
        r.skewer = bool(next(values, 0))
    for r in arena.robots:
        r.marked = next(values, 0.0)
    for r in arena.robots:                 # and these with the squid bot
        r.tank, r.glue, r.bubble = next(values, 1.0), next(values, 0.0), next(values, 0.0)
    first = len(arena.bullets)
    for _ in range(DROPS):
        _show_bullet(arena, values)
    for b in arena.bullets[first:]:
        far = math.dist((b.x, b.y), b.owner.muzzle())      # they get bigger on their way
        b.left = max(0.0, b.attack.reach - far)
    for r in arena.robots:
        surge, r.wave = next(values, -1), next(values, 0.0)
        r.surge = None if surge < 0 else surge
    for r in arena.robots:
        r.buried = next(values, 0.0)
    for r in arena.robots:
        r.coal = None
        there, *where, lies = (next(values, 0.0) for _ in range(7)) if r.spec.lob else (0,) * 7
        if there:
            r.coal = Coal(r)
            r.coal.x, r.coal.y, r.coal.vx, r.coal.vy, r.coal.age = where
            r.coal.lies = bool(lies)
    for r in arena.robots:
        r.oil = []
        for _ in range(r.spec.slick.most if r.spec.slick else 0):
            left_over, x1, x2, y, *fire = (next(values, 0.0) for _ in range(6))
            if left_over > 0:
                oil = Oil(x1, y, r.spec.slick)
                oil.x2, oil.left, oil.fire = x2, left_over, tuple(fire) if fire[0] >= 0 else None
                r.oil.append(oil)
        r.drips = []
        if r.spec.slick:
            r.torch, oily, r.blown = bool(next(values, 0)), bool(next(values, 0)), int(next(values, 0))
            fuse, r.coal_wait = next(values, 0), next(values, 0.0)
            r.spark_wait, r.sparking = next(values, 0.0), bool(next(values, 0))
            if r.coal:
                r.coal.fuse = fuse or None
                r.coal.oily = oily
        for _ in range(DRIPS if r.spec.slick else 0):
            x, y, burns = (next(values, 0.0) for _ in range(3))
            if x or y:
                r.drips.append([x, y, 0.0, 0, 0.0, bool(burns)])
    for r in arena.robots:
        r.oily, r.burning = next(values, 0.0), next(values, 0.0)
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


def weaker_version(versions, level):
    """A version close to this level, not always the same one."""
    level = max(0.0, level - random.uniform(0, 0.08))
    return versions[round(level ** EARLY * (len(versions) - 1))]


def save_levels(levels):
    temporary = LEVELS.with_suffix(".tmp")
    temporary.write_text(json.dumps({f"{NAMES[a]} {NAMES[b]}": level for (a, b), level in levels.items()}))
    swap_in(temporary, LEVELS)


def fresh_fight(pair):
    """A new fight between the brains that were saved last. A new robot meets a weaker enemy, just
    as in its training. Returns the fight and how good that enemy is, or None for the newest one."""
    paths = [FOLDER / f"{NAMES[k]}.npz" for k in pair]
    try:
        level = json.loads(LEVELS.read_text()).get(" ".join(NAMES[k] for k in pair))
    except (OSError, ValueError):
        level = None
    older = sorted(HISTORY.glob(f"{NAMES[pair[0]]}_*.npz")) if level is not None else []
    if older:
        paths[0] = weaker_version(older, level)
    brains = {k: load(path) for k, path in zip(pair, paths)}
    return _fight(brains, pair, np.random.default_rng()), level if older else None


def record(rounds, minutes, brains):
    """Let the brains fight a few times from the normal start and save it all."""
    data = {"minutes": minutes}
    for k, pair in enumerate(SHOWN):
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
