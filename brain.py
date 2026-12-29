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
NAMES = ("hammer", "blade", "gun", "ring", "ninja", "knight", "squid", "old", "spring", "oven")  # as in ROBOTS, spring is the boxer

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
        phase is not None and hit is not s.heavy, r.can_double_jump, r.flip * m / 6,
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


SAIS_SEEN = 2


def _ninja_view(r, watcher, m):
    """Sais, climbing and poison, which came with the ninja bot. The places are where
    the robot that looks at them would have to go."""
    x, y = watcher.middle()
    out = [r.armed / 2, r.climb * m, r.grip_left / 2.5, r.special == "brew"]
    for sai in r.sais[:SAIS_SEEN]:
        out += [1, (sai.x - x) * m / 400, (sai.y - y) / 200,
                0 if sai.stuck else sai.vx * m / 1000, 0 if sai.stuck else sai.vy / 1000]
    out += [0] * (5 * (SAIS_SEEN - len(r.sais)))
    c = r.cloud
    return tuple(out) + ((1, (c.x - x) * m / 200, (c.y - y) / 200, c.left / 3) if c else (0,) * 4)


def _knight_view(r):
    """Wheel, lance and whirl, which came with the knight bot. The hammer bot has no wheel, so
    his first number is how much steam he has used up."""
    return (r.rev or r.steam / 2, r.ride / 1000, r.track / 4, r.skewer, r.ride_wait == 0 and r.spec.wheel is not None,
            r.special in ("wind", "whirl"), r.special in ("tip", "plunge", "stuck", "wedge"))


def _teleport_view(r):
    """Can he teleport again, and is he helpless because he is in the middle of it?"""
    return r.spec.throw is not None and r.teleport_wait == 0, 2 * r.teleport


def _mist_view(r):
    """How much longer he is a cloud that nobody can hurt."""
    return (1 - r.special_time / r.spec.special.mist_time if r.special == "mist" else 0,)


def _squid_view(r):
    """Water, ink and bubbles, which came with the squid bot."""
    return r.tank, r.glue / 2, r.bubble, {"gulp": 1, "spray": 0.5}.get(r.special, 0), r.surge or 0


def _old_view(r):
    """Thorns and the boulder, which came with the old bot."""
    return r.special == "sprout", r.special == "thorns", r.bowling, r.bowl_wait * 2


def _spring_view(r):
    """Stomp and flurry, which came with the boxer bot."""
    return r.special in ("hang", "drop"), r.special in ("squash", "cool"), r.special == "heat", r.special == "beat"


def _coal_view(r, watcher, m):
    """The lump of coal that the oven bot has thrown, and how often he has ridden on its explosion.
    The last number is how long heavy has to wait: until he can blow it up, or throw the next one."""
    if not r.coal:
        return (0,) * 5 + (r.blown / 2, 0, r.coal_wait)
    x, y = watcher.middle()
    return 1, (r.coal.x - x) * m / 400, (r.coal.y - y) / 200, r.coal.vx * m / 600, r.coal.vy / 1000, r.blown / 2, 3 * (r.coal.fuse or 0), max(0.0, r.coal.arm - r.coal.age)


OIL_SEEN = 3


def _oil_view(r, watcher, m):
    """The trails of oil on the ground, and whether they burn."""
    x, y = watcher.middle()
    out = []
    for oil in r.oil[-OIL_SEEN:]:
        near, far = sorted(((oil.x1 - x) * m, (oil.x2 - x) * m))
        out += [1, near / 400, far / 400, (oil.y - y) / 200, oil.fire is not None, oil.left / 5]
    return tuple(out) + (0,) * (6 * OIL_SEEN - len(out))


def _gust_view(r):
    """The wind full of oil, and who is covered in oil or burns."""
    return r.special == "inhale", r.special == "blow", r.special == "blow" and r.torch, r.oily / 4, r.burning / 2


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
        robots = [copy.copy(robot) for robot in arena.robots]
        for robot in robots:               # these move on, too
            robot.sais = [copy.copy(sai) for sai in robot.sais]
            robot.cloud = copy.copy(robot.cloud)
            robot.coal = copy.copy(robot.coal)
            robot.oil = [copy.copy(oil) for oil in robot.oil]
        self.moments.append(robots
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
        + _tornado_view(me) + _tornado_view(other) + (other.spec is ROBOTS[3],)
        + _ninja_view(me, me, m) + _ninja_view(other, me, m) + (other.spec is ROBOTS[4],)
        + _knight_view(me) + _knight_view(other) + (other.spec is ROBOTS[5],)
        + _teleport_view(me) + _teleport_view(other) + _mist_view(me) + _mist_view(other)
        + (me.marked / 2, other.marked / 2)
        + _squid_view(me) + _squid_view(other) + (other.spec is ROBOTS[6],)
        + _old_view(me) + _old_view(other) + (other.spec is ROBOTS[7],)
        + _spring_view(me) + _spring_view(other) + (other.spec is ROBOTS[8],)
        + _coal_view(me, me, m) + _coal_view(other, me, m) + (other.spec is ROBOTS[9],)
        + _oil_view(me, me, m) + _oil_view(other, me, m)
        + _gust_view(me) + _gust_view(other)
        + (me.spark_wait / 3, other.spark_wait / 3)), m


SIZE_IN = (2 * 33 + 3 + 2 * 9 + 2 * 7 + len(ROBOTS) + 7 * BULLETS_SEEN + 2 * 3
           + 2 * (8 + 5 * SAIS_SEEN) + 2 * 7 + 2 * 2 + 2 + 2 + 2 * 5 + 2 * 4 + 2 * 4 + 2 * 8
           + 2 * 6 * OIL_SEEN + 2 * 5 + 2)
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


def swap_in(temporary, path, tries=40):
    """Replace a file in one go, so nobody ever reads a half-written one."""
    for _ in range(tries):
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
        weights = [data[f"arr_{k}"] for k in range(len(data.files))]
    missing = SIZE_IN - len(weights[0])        # it is older than the newest robot
    if missing > 0:                            # new inputs count nothing until it learns more
        weights[0] = np.pad(weights[0], ((0, missing), (0, 0)))
    return weights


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
