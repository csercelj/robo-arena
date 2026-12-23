"""What a robot sees, how it decides, and how a brain is saved.

Needs only numpy, so the game can use trained brains without PyTorch.
"""
import copy
import math
import time
from collections import deque
from pathlib import Path

import numpy as np

from arena import FLOOR, MATCH_TIME, ROBOTS, WIDTH, Action

FOLDER = Path(__file__).parent / "brains"
NAMES = ("hammer", "blade", "gun", "ring")    # same order as ROBOTS

DECIDE_EVERY = 4               # game steps per decision, so 15 decisions a second
REACTION = 3                   # decisions until a robot notices what the enemy does: 0.2 s

# Each decision has one choice per group:
# move (3), jump (2), spin (3), stab (2), heavy (2), block (2), down (2), special (2)
CHOICES = (3, 2, 3, 2, 2, 2, 2, 2)
STARTS = tuple(sum(CHOICES[:i]) for i in range(len(CHOICES)))


def _robot_view(r, m):
    s = r.spec
    phase = r.attack_phase
    hit = r.attack
    total = hit.windup_time + hit.hit_time + hit.recover_time
    return (
        (r.x - WIDTH / 2) * m / (WIDTH / 2), (FLOOR - r.y) / 200,
        r.vx * m / 400, r.vy / 800,
        r.facing * m, math.sin(r.angle) * m, math.cos(r.angle), r.spin * m / 10,
        r.health / s.health, r.on_ground, r.stun * 3, r.down_timer * 3,
        0.0, r.spike_timer,      # the 0 was a rule that is gone, brains still expect it
        r.drop_timer * 5,
        phase == "windup", phase == "active", phase == "recover",
        0.0 if r.attack_time is None else r.attack_time / total,
        r.attack_landed, r.attack_charge,
        r.charge is not None, r.charge or 0.0,
        r.blocking, r.guard, r.guard_broken,
        r.jump_held, r.jumping, r.jets_on,
        phase is not None and hit is s.stab, r.can_double_jump, r.flip * m / 6,
        r.duck,
    )


def _special_view(r, m):
    """The hook or slide. Kept apart from the rest, because it was added later.
    The first number is the warning before either of them."""
    hook = r.special in ("aim", "out", "pull", "back")
    return (
        r.special in ("aim", "coil"), r.special == "out", r.special == "pull",
        r.special == "back", r.special == "slide",
        r.special_time * 2 if r.special else 0.0, r.special_wait == 0,
        (r.hook_x - r.x) * m / 300 if hook else 0.0,
        (r.y - r.hook_y) / 300 if hook else 0.0,
    )


def _newest_view(r, m):
    """Flash and roll, which came with the gun bot."""
    roll = r.spec.roll
    return (
        r.special == "glow", r.special == "flash", r.stone,
        r.roll / roll.roll_time if roll else 0.0, r.roll_way * m if r.roll else 0,
        roll is not None and r.roll_wait == 0, roll is not None and r.can_air_roll,
    )


def _tornado_view(r):
    """The updraft, which came with the ring bot."""
    rising = r.special == "rise"
    return r.special == "crouch", rising, rising and r.carrying


BULLETS_SEEN = 2


def _bullet_view(me, enemy, bullets, m):
    """The closest bullets that were fired at this robot."""
    x, y = me.middle()
    coming = sorted((b for b in bullets if b.owner == enemy),
                    key=lambda b: abs(b.x - x) + abs(b.y - y))[:BULLETS_SEEN]
    out = []
    for b in coming:
        speed = b.attack.bullet_speed / 1000
        out += [1, (b.x - x) * m / 400, (b.y - y) / 200, b.way[0] * m * speed,
                b.way[1] * speed, b.half / 10, b.charge]
    return tuple(out) + (0,) * (7 * (BULLETS_SEEN - len(coming)))


class SeenBullet:
    """What a bullet looked like at one moment."""

    def __init__(self, bullet, owner):
        self.x, self.y, self.way = bullet.x, bullet.y, bullet.way
        self.attack, self.charge, self.owner = bullet.attack, bullet.charge, owner
        self.half = bullet.half


class Eyes:
    """Remembers the last moments of a match, because robots see their enemy
    with a delay, like humans. They feel their own body without any delay."""

    def __init__(self):
        self.moments = deque(maxlen=REACTION + 1)

    def look(self, arena):
        """Call this once per decision. Returns both robots and the bullets as they were."""
        self.moments.append([copy.copy(robot) for robot in arena.robots]
                            + [[SeenBullet(b, arena.robots.index(b.owner))
                                for b in arena.bullets]])
        return self.moments[0]


def observe(arena, i, past):
    """Everything robot i knows, as numbers around -1 to 1. Eyes.look() gives
    the past robots, which is how robot i sees its enemy.

    The picture is mirrored so the enemy is always on the right. That way a
    trick learned on one side also works on the other. Returns the numbers and
    the mirror sign that decode() needs.
    """
    me, other = arena.robots[i], past[1 - i]
    m = 1 if other.x >= me.x else -1
    return (_robot_view(me, m) + _robot_view(other, m) + (
        (other.x - me.x) * m / 400, (other.y - me.y) / 200,
        arena.time_left / MATCH_TIME) + _special_view(me, m) + _special_view(other, m)
        + _newest_view(me, m) + _newest_view(other, m)
        + tuple(other.spec is spec for spec in ROBOTS[:3])
        + _bullet_view(me, 1 - i, past[2], m)
        # New things always go to the end, so older brains can be extended.
        + _tornado_view(me) + _tornado_view(other) + (other.spec is ROBOTS[3],)), m


SIZE_IN = 2 * 33 + 3 + 2 * 9 + 2 * 7 + len(ROBOTS) + 7 * BULLETS_SEEN + 2 * 3
SIZE_OUT = sum(CHOICES)


def decode(choice, m):
    move, jump, spin, stab, heavy, block, down, special = choice
    return Action(move=(move - 1) * m, jump=jump == 1, down=down == 1,
                  stab=stab == 1, heavy=heavy == 1, block=block == 1,
                  spin=(spin - 1) * m, special=special == 1)


def think(weights, seen):
    """Run the network: a list of [weight, bias, weight, bias, ...]."""
    x = seen
    for k in range(0, len(weights), 2):
        x = x @ weights[k] + weights[k + 1]
        if k < len(weights) - 2:
            np.maximum(x, 0, out=x)
    return x


def choose(scores, rng):
    """Pick one option per group by chance, better scores more often.
    Returns the choices and the log of how likely they were."""
    n = len(scores)
    rows = np.arange(n)
    picks = np.empty((n, len(CHOICES)), dtype=np.int64)
    likely = np.zeros(n, dtype=np.float32)
    for g, (start, size) in enumerate(zip(STARTS, CHOICES)):
        part = scores[:, start:start + size]
        top = part.max(axis=1, keepdims=True)
        part = part - top - np.log(np.exp(part - top).sum(axis=1, keepdims=True))
        picks[:, g] = (part + rng.gumbel(size=part.shape)).argmax(axis=1)
        likely += part[rows, picks[:, g]]
    return picks, likely


def swap_in(temporary, path):
    """Replace a file in one go, so nobody ever reads a half-written one."""
    for _ in range(40):
        try:
            temporary.replace(path)
            return
        except PermissionError:    # Windows refuses while a game window reads it
            time.sleep(0.05)
    temporary.replace(path)


def save(path, weights):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp.npz")
    np.savez(temporary, *weights)
    swap_in(temporary, path)


def load(path):
    with np.load(path) as data:
        return [data[f"arr_{k}"] for k in range(len(data.files))]


class Pilot:
    """Plays one robot in the game with a trained brain."""

    def __init__(self, player, name):
        self.player = player       # the side it plays on
        self.name = name
        self.rng = np.random.default_rng()
        self.reload()

    def reload(self):
        self.weights = load(FOLDER / f"{self.name}.npz")
        self.eyes = Eyes()
        self.wait = 0
        self.action = Action()

    def act(self, arena):
        if self.wait == 0:
            seen, m = observe(arena, self.player, self.eyes.look(arena))
            scores = think(self.weights, np.array([seen], dtype=np.float32))
            picks, _ = choose(scores, self.rng)
            self.action = decode(picks[0].tolist(), m)
        self.wait = (self.wait + 1) % DECIDE_EVERY
        return self.action
