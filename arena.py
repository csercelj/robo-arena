"""Robo Arena game rules.

No graphics or keyboard code in here, so matches can later run at full speed
for machine learning. Positions are in pixels, y points down, and a robot's
(x, y) is the middle of its lowest edge. Angles are in radians, clockwise.
"""
import math
from dataclasses import dataclass

DT = 1 / 60            # one step of the game, in seconds
WIDTH = 1160
FLOOR = 430
GRAVITY = 1900
SHORT_JUMP = 3         # extra gravity while rising after letting go of jump
JET_BRAKE = 3500       # how hard jets slow down a fast fall
MATCH_TIME = 60

# (left, right, y): robots can jump up through these and drop down again
PLATFORMS = [(130, 370, 340), (790, 1030, 340), (460, 700, 250)]

SPIN_GRIP = 70         # how quickly a spin starts and stops, in radians/s per second
SAFE_ANGLE = math.radians(50)   # tilt further than this on landing and you fall over
DOWN_TIME = 0.3        # seconds spent lying down after a fall
FLIP_TIME = 0.33       # seconds a double jump flip takes; done before it can land
STAND_UP = 12          # how quickly a robot straightens up, in radians per second

CHARGE_WALK = 0.6      # walking speed while charging, compared to normal
CHARGE_PUSH = 1.5      # knockback of a fully charged hit, compared to normal
CHARGE_WINDUP = 0.5    # share of the windup that a full charge skips
LEAN_TIME = 0.10       # how long the ring bot takes to tip over in a pirouette
DUCK_HEIGHT = 0.58     # height while ducking, compared to standing
DOUBLE_PRESS = 0.3     # seconds in which pressing down twice drops through a platform
ARM = 3                # the shoulder of an aiming arm is this far in front of the middle
DUCK_TIME = 0.08       # seconds to get down or up again
HIT_ADVANTAGE = 0.05   # after landing a close hit, seconds the attacker is free before the enemy
COMBO_TIME = 0.6       # only for the first hit in this time, or stabbing would never stop
BLOCKED_DAMAGE = 0.2   # share of the damage that gets through a block

SPIKE_WIDTH = 54       # spikes on the floor beside each wall
SPIKE_DAMAGE = 8
SPIKE_COOLDOWN = 0.8   # seconds before spikes can hurt the same robot again


@dataclass(frozen=True)
class Attack:
    """The stats of one attack. Times are in seconds."""
    damage: int
    reach: int           # how far it goes past the body, or how far a bullet flies
    knockback: int       # how hard a hit pushes the other robot away
    stun_time: float     # how long a hit stops the other robot
    windup_time: float   # wait between starting the attack and the hit
    hit_time: float      # how long the attack can hit
    recover_time: float  # wait after the hit before the next attack
    armor: bool = False  # True: getting hit does not cancel this attack

    # Only for guns
    bullet_speed: int = 0       # 0 means no gun
    bullet_size: int = 0        # half the height of the bullet
    bullet_growth: int = 0      # how much is added to that until the end of its way


    # Only for heavy attacks
    charge_time: float = 0.0    # how long to hold the key for a full charge
    charge_damage: float = 1.0  # damage of a fully charged hit, compared to normal


@dataclass(frozen=True)
class Hook:
    """A hook on a chain that shoots out of the mouth and pulls the enemy close.
    The game aims it: it flies straight to where the enemy is at the throw. A block
    does not stop it."""
    damage: int
    reach: int           # length of the chain
    speed: int           # flying speed
    size: int            # half the width of the hook
    aim_time: float      # wait before the throw, a warning for the enemy
    pull_speed: int
    hold_time: float     # how long the enemy stays stunned after the pull
    miss_time: float     # helpless for this long after a miss
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Slide:
    """A fast slide on the ground, below stabs, that trips the enemy and
    ends behind him. In the air it is a dash in a straight line at the enemy, and
    after landing the rest of the way is a slide."""
    damage: int
    reach: int           # how far the feet go past the body
    speed: int
    ready_time: float    # crouches first, as a warning
    slide_time: float
    trip_time: float     # how long a tripped enemy lies on the ground, or is stunned in the air
    blocked_time: float  # how long he is stunned himself after sliding into a block
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Flash:
    """A bright light out of the visor. It stuns an enemy who looks at it."""
    reach: int
    angle: float         # the light goes this far up and down, in radians
    glow_time: float     # the visor glows before the flash, time to look away
    flash_time: float
    stun_time: float
    knockback: int       # how hard the light pushes the enemy away
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Updraft:
    """A tornado that carries her up into the air, and an enemy who is close."""
    damage: int
    reach: int           # how far away it still catches the enemy
    reach_below: int     # the same, but straight below her
    speed: int           # upwards at the start, it gets slower on the way
    ready_time: float    # wait before it starts
    rise_time: float     # how long it carries them
    stun_time: float     # how long the enemy is stunned after that
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Roll:
    """Down and a direction: a quick low roll, once per jump also in the air.
    The ring bot does a pirouette instead: she flies head first and spins. She can
    also do it upwards, or press down twice to go down, through platforms too."""
    speed: int
    roll_time: float
    cooldown: float      # seconds from one roll to the next
    low: bool = True     # False: a pirouette
    attacks: bool = False    # can attack and charge during it
    lift: int = 0        # goes through the enemy, who floats up this fast, without any damage
    blocked_time: float = 0.0     # how long she is stunned herself after dashing into a block
    spray: Attack | None = None   # small shots all around while the quick attack is held
    spray_shots: int = 0          # how many in one full turn


@dataclass(frozen=True)
class Rush:
    """Left or right twice, and hold: he builds up steam, storms forward and gets faster
    until the key is let go. Attacks hurt and slow him, but only spikes stop him, not
    even the flash. He can attack, charge, jump and throw his hook on the way."""
    windup_time: float   # stands and builds up steam first
    speed: int           # top speed
    speed_up: int        # how much faster he gets per second
    push: float          # share of the knockback that he still feels
    hurt: float          # share of all damage that he still takes
    cooldown: float      # seconds from the end of one rush to the next
    low: bool = True
    attacks: bool = False    # only for a roll, he always can

    @property
    def roll_time(self):
        """Robot.roll goes up to this during the windup and stays there."""
        return self.windup_time


@dataclass(frozen=True)
class Fly:
    """Jump a second time in the air, and hold: the jets push him up. He steers with left
    and right. It counts as steam mode, like his Rush: half damage, and hits do not stop
    him. He can also take off during a Rush and keeps its speed. Once per jump."""
    speed: int           # upwards
    lift: int            # how quickly he gets that fast, in speed per second
    fly_time: float      # how long the fuel lasts
    cooldown: float      # seconds from the end of one flight to the next


@dataclass(frozen=True)
class Spec:
    """The stats every robot has. Times are in seconds."""
    name: str

    # Body
    width: int
    height: int
    health: int

    # Movement
    walk_speed: int
    jump_power: int      # takeoff speed: higher means a higher full jump
    spin_speed: float    # top spin speed in the air, in radians per second
    double_jump: int     # takeoff speed of the second jump, whose flip blocks everything; 0: none
    jet_fall_speed: int  # top falling speed while holding jump; 0 means no jets

    # Attacks
    stab: Attack         # fast and weak
    heavy: Attack        # slow and strong, hold to charge; a full charge breaks blocks
    special: Hook | Slide | Flash | Updraft
    roll: Roll | Rush | None = None
    fly: Fly | None = None
    ducks_and_attacks: bool = False    # can attack and charge while ducking
    muzzle: tuple = (36, -57)          # where bullets come out, for an upright robot
    weight: float = 1.0                # below 1 it floats: weaker gravity
    grip: float = 1.0                  # below 1 it glides: slower to start and stop
    floats_through: bool = False       # platforms do not stop it while its jets are on
    shoots_through: bool = False       # platforms do not stop its shots
    aims: bool = False                 # shoots in any direction, to where the enemy is at the start


# Tune the balance here.
HAMMER = Spec(
    name="Hammer bot",
    width=56,
    height=88,
    health=120,

    walk_speed=210,
    jump_power=680,
    spin_speed=7.5,
    double_jump=0,
    jet_fall_speed=150,

    stab=Attack(
        damage=12,
        reach=71,
        knockback=260,
        stun_time=0.15,
        windup_time=0.20,
        hit_time=0.08,
        recover_time=0.22,
        armor=True,
    ),
    heavy=Attack(
        damage=25,
        reach=72,
        knockback=480,
        stun_time=0.30,
        windup_time=0.36,
        hit_time=0.10,
        recover_time=0.35,
        charge_time=0.8,
        charge_damage=1.5,
    ),
    special=Hook(
        damage=8,
        reach=400,
        speed=950,
        size=13,
        aim_time=0.50,
        pull_speed=900,
        hold_time=0.30,
        miss_time=0.30,
        cooldown=4.0,
    ),
    roll=Rush(
        windup_time=0.40,
        speed=480,
        speed_up=600,
        push=0.25,
        hurt=0.5,
        cooldown=3.5,
    ),
    fly=Fly(
        speed=250,
        lift=1500,
        fly_time=1.0,
        cooldown=3.0,
    ),
)

BLADE = Spec(
    name="Blade bot",
    width=40,
    height=84,
    health=85,

    walk_speed=320,
    jump_power=800,
    spin_speed=11.0,
    double_jump=640,
    jet_fall_speed=0,

    stab=Attack(
        damage=10,
        reach=61,
        knockback=260,
        stun_time=0.12,
        windup_time=0.10,
        hit_time=0.06,
        recover_time=0.16,
    ),
    heavy=Attack(
        damage=12,
        reach=52,
        knockback=260,
        stun_time=0.20,
        windup_time=0.24,
        hit_time=0.08,
        recover_time=0.28,
        charge_time=0.6,
        charge_damage=2.0,
    ),
    special=Slide(
        damage=5,
        reach=12,
        speed=620,
        ready_time=0.20,
        slide_time=0.35,
        trip_time=0.45,
        blocked_time=0.35,
        cooldown=2.5,
    ),
)


GUNNER = Spec(
    name="Gun bot",
    width=36,
    height=86,
    health=80,

    walk_speed=255,
    jump_power=820,
    spin_speed=9.0,
    double_jump=0,
    jet_fall_speed=0,

    stab=Attack(             # quick shot, flies over ducking robots
        damage=5,
        reach=450,
        knockback=115,
        stun_time=0.08,
        windup_time=0.08,
        hit_time=0.04,
        recover_time=0.16,
        bullet_speed=900,
        bullet_size=3,
    ),
    heavy=Attack(            # big shot
        damage=13,
        reach=650,
        knockback=220,
        stun_time=0.20,
        windup_time=0.25,
        hit_time=0.04,
        recover_time=0.40,
        bullet_speed=1100,
        bullet_size=9,
        charge_time=0.7,
        charge_damage=2.1,
    ),
    special=Flash(
        reach=350,
        angle=math.radians(40),
        glow_time=0.40,
        flash_time=0.12,
        stun_time=1.0,
        knockback=260,
        cooldown=4.5,
    ),
    roll=Roll(
        speed=430,
        roll_time=0.40,
        cooldown=0.9,
        spray_shots=8,
        spray=Attack(
            damage=3,
            reach=100,
            knockback=60,
            stun_time=0.08,
            windup_time=0,
            hit_time=0,
            recover_time=0,
            bullet_speed=900,
            bullet_size=3,
        ),
    ),
    ducks_and_attacks=True,  # low shots hit ducking robots
)

RINGER = Spec(
    name="Ring bot",
    width=38,
    height=88,
    health=90,

    walk_speed=290,
    jump_power=490,
    spin_speed=6.0,
    double_jump=0,
    jet_fall_speed=80,       # holding jump lets her sink very slowly
    roll=Roll(               # a pirouette, which is a small dash
        speed=480,
        roll_time=0.40,
        cooldown=0.8,
        low=False,
        attacks=True,
        lift=560,
        blocked_time=0.40,
    ),
    weight=0.42,
    grip=0.4,
    floats_through=True,     # let go of jump to land on a platform
    shoots_through=True,
    aims=True,               # turns her arm to the enemy, all around her
    muzzle=(26, -43),

    stab=Attack(             # quick beam: short, with rings that get bigger
        damage=9,
        reach=170,
        knockback=240,
        stun_time=0.14,
        windup_time=0.14,
        hit_time=0.04,
        recover_time=0.12,
        bullet_speed=620,
        bullet_size=6,
        bullet_growth=16,
    ),
    heavy=Attack(            # big beam
        damage=17,
        reach=260,
        knockback=380,
        stun_time=0.24,
        windup_time=0.28,
        hit_time=0.04,
        recover_time=0.40,
        bullet_speed=700,
        bullet_size=8,
        bullet_growth=28,
        charge_time=0.65,
        charge_damage=26 / 17,     # 26 with a full charge
    ),
    special=Updraft(
        damage=4,
        reach=185,
        reach_below=285,
        speed=585,
        ready_time=0.15,
        rise_time=0.75,
        stun_time=0.35,
        cooldown=4.5,
    ),
)

ROBOTS = (HAMMER, BLADE, GUNNER, RINGER)
# Who can fight whom, as numbers in ROBOTS.
PAIRS = ((0, 1), (0, 2), (1, 2), (0, 3), (1, 3), (2, 3))


@dataclass
class Action:
    """What a robot wants to do in one step."""
    move: int = 0      # -1 left, 0 stay, 1 right
    jump: bool = False
    down: bool = False # duck; twice, or with jump: drop through a platform
    stab: bool = False
    heavy: bool = False    # hold to charge, let go to hit
    block: bool = False
    spin: int = 0      # -1 counterclockwise, 0 none, 1 clockwise; only in the air
    special: bool = False  # hook, slide, flash or updraft
    dash: int = 0      # a pirouette or rush without pressing down: -1 left, 1 right, 2 up


class Robot:
    def __init__(self, spec, x, facing):
        self.spec = spec
        self.x, self.y = float(x), float(FLOOR)
        self.vx = self.vy = 0.0
        self.facing = facing       # 1 right, -1 left
        self.angle = 0.0           # 0 is upright
        self.spin = 0.0
        self.down_timer = 0.0      # above 0 while lying on the ground
        self.lifted = False        # hit while lying: lands on its feet, or it would never get up
        self.health = float(spec.health)
        self.on_ground = True
        self.attack = spec.heavy   # the current or latest attack
        self.attack_time = None    # seconds since the attack began
        self.attack_landed = False
        self.attack_pace = 1.0     # above 1 the rest of the attack goes faster
        self.aim = 0.0 if facing > 0 else math.pi    # where an aiming arm points, 0 is right
        self.next_aim = self.aim   # where the enemy is, for the next shot
        self.charge = None         # 0 to 1 while charging
        self.attack_charge = 0.0   # the charge behind the current attack
        self.duck = 0.0            # 0 standing, 1 all the way down
        self.blocking = False
        self.guard = 1.0           # block energy, 0 to 1
        self.guard_broken = False
        self.stun = 0.0
        self.hit_lately = 0.0      # above 0 shortly after getting hit
        self.spike_timer = 0.0
        self.drop_timer = 0.0
        self.jump_held = False
        self.down_held = False
        self.down_again = 0.0      # time left to press down a second time
        self.jumping = False       # rising from its own jump, not from a hit
        self.jets_on = False
        self.can_double_jump = spec.double_jump > 0 or spec.fly is not None    # or fly
        self.fly = 0.0             # seconds of fuel left while flying
        self.fly_wait = 0.0        # seconds until the next flight
        self.flip = 0.0            # how far a double jump flip still has to turn
        self.flip_time = 0.0       # and how many seconds it still takes
        # hook: "aim", "out", "pull", "back"; or "coil", "slide"; flash: "glow", "flash"
        # updraft: "crouch", "rise"
        self.special = None
        self.carrying = False      # the enemy is in her tornado
        self.rising = 0.0          # speed at which a tornado carries it right now
        self.special_time = 0.0    # seconds since this stage began
        self.special_wait = 0.0    # seconds until it can be used again
        self.hook_x = self.hook_y = 0.0    # the hook, or a point a slide is heading to
        self.special_way = (0.0, 0.0)      # direction of the hook or slide
        self.passing = False       # sliding through a tripped enemy, or the flash has worked
        self.stone = 0.0           # seconds it still stays stunned by a flash
        self.roll = 0.0            # seconds left of a roll; for a rush see there
        self.roll_way = 1          # 1 right, -1 left, 0 up or down
        self.roll_down = False
        self.has_lifted = False    # the enemy, during this pirouette
        self.inside = False        # went into the enemy with it and is not out yet
        self.roll_from = 0.0       # she never gets lower than this during a pirouette
        self.roll_wait = 0.0       # seconds until the next roll
        self.can_air_roll = not isinstance(spec.roll, Rush)

    @property
    def attack_phase(self):
        """None, 'windup', 'active' or 'recover'."""
        if self.attack_time is None:
            return None
        s = self.attack
        if self.attack_time < s.windup_time:
            return "windup"
        if self.attack_time < s.windup_time + s.hit_time:
            return "active"
        return "recover"

    @property
    def hooking(self):
        """Nothing can interrupt the hammer bot from the aiming to the end of the pull."""
        return self.special in ("aim", "out", "pull")

    @property
    def rushing(self):
        """Attacks cannot interrupt this either."""
        return self.roll > 0 and isinstance(self.spec.roll, Rush)

    @property
    def steaming(self):
        """Storming forward or flying: hard to hurt and to stop."""
        return self.rushing or self.fly > 0

    @property
    def hurt(self):
        """Share of the damage that gets through to him right now."""
        return self.spec.roll.hurt if self.steaming else 1

    @property
    def height(self):
        return self.spec.height * (1 - (1 - DUCK_HEIGHT) * self.duck)

    def half_size(self):
        """Half the width and height of the space the rotated robot fills."""
        c, s = abs(math.cos(self.angle)), abs(math.sin(self.angle))
        w, h = self.spec.width / 2, self.height / 2
        return w * c + h * s, w * s + h * c

    def body(self):
        """The upright box around the robot, used for bumping into things."""
        w, h = self.half_size()
        return self.x - w, self.y - 2 * h, self.x + w, self.y

    def place(self, points):
        """Turn points drawn on an upright robot facing right, with (0, 0) at
        its feet, into arena positions."""
        c, s = math.cos(self.angle), math.sin(self.angle)
        middle_y = self.y - self.half_size()[1]
        placed = []
        for x, y in points:
            x, y = x * self.facing, y + self.height / 2
            placed.append((self.x + x * c - y * s, middle_y + x * s + y * c))
        return placed

    def middle(self):
        return self.x, self.y - self.half_size()[1]

    def mouth(self):
        """Where the hook comes out."""
        return self.place([(16, -66 * self.height / self.spec.height)])[0]

    def visor(self):
        """Where the flash comes out."""
        return self.place([(10, -73 * self.height / self.spec.height)])[0]

    def muzzle(self):
        """Where bullets leave the gun. It is lower while ducking."""
        x, y = self.spec.muzzle
        y += 48 * (1 - DUCK_HEIGHT) * self.duck
        if self.spec.aims:
            from_x, from_y = self.place([(ARM, y)])[0]
            return (from_x + (x - ARM) * math.cos(self.aim),
                    from_y + (x - ARM) * math.sin(self.aim))
        return self.place([(x, y)])[0]

    def shot_way(self):
        if self.spec.aims:
            return math.cos(self.aim), math.sin(self.aim)
        return math.cos(self.angle) * self.facing, math.sin(self.angle) * self.facing

    def aim_at(self, other):
        """Point the arm at the enemy. It stays put during an attack, the next one aims again."""
        y = self.spec.muzzle[1] + 48 * (1 - DUCK_HEIGHT) * self.duck
        x, y = self.place([(ARM, y)])[0]
        to_x, to_y = other.middle()
        self.next_aim = math.atan2(to_y - y, to_x - x)
        if self.attack_time is None:
            self.aim = self.next_aim

    def _box(self, x1, y1, x2, y2):
        return self.place([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])

    def hurtbox(self):
        """The four corners of where the robot can be hit."""
        w, h = self.spec.width / 2, self.height
        return self._box(-w, -h, w, 0)

    def hitbox(self):
        """The four corners of the area the attack covers."""
        w, h = self.spec.width / 2, self.spec.height
        if self.attack is self.spec.stab:          # a poke at head level, over ducking robots
            return self._box(0, -h * 0.95, w + self.attack.reach, -h * 0.63)
        return self._box(0, -h, w + self.attack.reach, -10)

    def slide_box(self):
        """The four corners of the area where a slide trips the enemy."""
        w, reach = self.spec.width / 2, self.spec.special.reach
        if self.on_ground:
            return self._box(0, -30, w + reach, 0)
        return self._box(-w - reach, -self.height - reach, w + reach, reach)


class Bullet:
    """Flies straight, in the direction the robot was tilted or aiming when it fired."""

    def __init__(self, owner, attack=None):
        self.owner = owner
        self.attack = attack or owner.attack
        self.charge = 0.0 if attack else owner.attack_charge
        self.way = owner.shot_way()
        self.x, self.y = owner.muzzle()
        self.left = self.attack.reach      # how far it can still fly

    @property
    def half(self):
        """Half its height, which can grow on the way."""
        s = self.attack
        return s.bullet_size + s.bullet_growth * min(1, 1 - self.left / s.reach)

    def box(self):
        """Its four corners. Longer than one step, so it never skips anybody."""
        (c, s), half = self.way, self.half
        return [(self.x + x * c - y * s, self.y + x * s + y * c)
                for x, y in ((-20, -half), (4, -half), (4, half), (-20, half))]


def boxes_touch(a, b):
    """Do two rotated boxes overlap? They do unless some side separates them."""
    for box in (a, b):
        for i in (0, 1):
            nx, ny = box[i + 1][1] - box[i][1], box[i][0] - box[i + 1][0]
            pa = [x * nx + y * ny for x, y in a]
            pb = [x * nx + y * ny for x, y in b]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def approach(value, target, amount):
    if value < target:
        return min(value + amount, target)
    return max(value - amount, target)


class Arena:
    def __init__(self, specs=(HAMMER, BLADE)):
        self.specs = specs
        self.reset()

    def reset(self):
        left, right = self.specs
        self.robots = [Robot(left, 400, 1), Robot(right, WIDTH - 400, -1)]
        self.bullets = []
        self.time_left = float(MATCH_TIME)
        self.winner = None         # 0, 1 or "draw" once the match is over
        # What happened in the latest step: (kind, x, y, robot, damage), where
        # robot is the number of the one it happened to.
        self.events = []

    def step(self, actions):
        """Advance the match by DT seconds. Takes one Action per robot."""
        self.events = []
        if self.winner is not None:
            return
        self.time_left = max(0.0, self.time_left - DT)
        a, b = self.robots
        for me, other in ((a, b), (b, a)):
            if me.spec.aims:
                me.aim_at(other)
        for robot, action in zip(self.robots, actions):
            self._control(robot, action)
        for me, other in ((a, b), (b, a)):
            if me.special in ("coil", "slide"):
                self._slide(me, other)
            elif me.special in ("glow", "flash"):
                self._flash(me, other)
            elif me.special in ("crouch", "rise"):
                self._updraft(me, other)
            elif me.special:
                self._hook(me, other)
            if me.roll and not me.has_lifted and me.spec.roll.low is False:
                self._float(me, other)
        for robot in self.robots:
            self._move(robot)
        self._separate()

        # Find both hits before applying them, so neither robot goes first.
        hits = [(me, other) for me, other in ((a, b), (b, a))
                if me.attack_phase == "active" and not me.attack_landed
                and not me.attack.bullet_speed and boxes_touch(me.hitbox(), other.hurtbox())]
        trips = [(me, other) for me, other in ((a, b), (b, a))
                 if me.special == "slide" and not me.passing
                 and boxes_touch(me.slide_box(), other.hurtbox())]
        for me, other in hits:
            self._hit(me, other)
        for me, other in trips:
            self._trip(me, other)
        self._shoot()
        for robot in self.robots:
            self._spikes(robot)
        self._check_winner()

    def _event(self, kind, x, y, robot, damage=0.0):
        self.events.append((kind, x, y, self.robots.index(robot), damage))

    def _control(self, me, action):
        s = me.spec
        me.stun = max(0.0, me.stun - DT)
        me.spike_timer = max(0.0, me.spike_timer - DT)
        me.drop_timer = max(0.0, me.drop_timer - DT)
        me.down_timer = max(0.0, me.down_timer - DT)
        me.special_wait = max(0.0, me.special_wait - DT)
        me.hit_lately = max(0.0, me.hit_lately - DT)
        me.special_time += DT
        me.roll_wait = max(0.0, me.roll_wait - DT)
        me.stone = max(0.0, me.stone - DT)
        me.fly_wait = max(0.0, me.fly_wait - DT)
        if me.fly:
            me.fly = max(0.0, me.fly - DT) if action.jump else 0.0
            me.fly_wait = s.fly.cooldown

        if me.attack_time is not None:
            me.attack_time += DT * me.attack_pace
            hit = me.attack
            if me.attack_time >= hit.windup_time + hit.hit_time + hit.recover_time:
                me.attack_time = None

        can_act = me.stun == 0 and me.down_timer == 0
        # Turn the way it moves, but not in the middle of an attack or a roll. The ring
        # bot can turn while she shoots, because her arm aims by itself.
        # Down with a direction is a roll, which can also go backwards.
        roll_way = action.move if action.down else 0
        if isinstance(s.roll, Rush):                 # only while the direction is held
            if action.dash == action.move:
                roll_way = action.move
            if me.roll_wait > 0:
                roll_way = 0
        if s.roll and not s.roll.low:
            roll_way = roll_way or action.dash
            if action.down and action.jump and not me.jump_held and not me.on_ground:
                roll_way = 2
            if (not roll_way and me.y < FLOOR and action.down and not me.down_held
                    and me.down_again > 0):
                roll_way = 3
        wants_roll = s.roll is not None and roll_way != 0
        if (can_act and action.move and (me.attack_time is None or s.aims)
                and me.special is None and not me.roll and not wants_roll):
            me.facing = action.move
        me.blocking = (action.block and can_act and me.on_ground
                       and me.attack_time is None and me.special is None
                       and not me.roll and not me.guard_broken)
        if me.blocking:
            me.guard = max(0.0, me.guard - 0.35 * DT)
            me.guard_broken = me.guard == 0
        else:
            me.guard = min(1.0, me.guard + 0.30 * DT)
            if me.guard >= 0.4:
                me.guard_broken = False

        spin = 0 if me.flip or me.on_ground or not can_act else action.spin * s.spin_speed
        me.spin = approach(me.spin, spin, SPIN_GRIP * DT)

        new_jump = action.jump and not me.jump_held
        me.jump_held = action.jump
        new_down = action.down and not me.down_held
        me.down_held = action.down
        down_twice = new_down and me.down_again > 0
        me.down_again = DOUBLE_PRESS if new_down else max(0.0, me.down_again - DT)
        if not can_act:
            me.charge = None
            me.duck = approach(me.duck, 0, DT / DUCK_TIME)
            me.vx = approach(me.vx, 0, 900 * DT)
            return

        if (wants_roll and me.roll_wait == 0 and not me.roll and not me.blocking
                and (me.attack_time is None or s.roll.attacks) and me.special is None
                and (me.charge is None or isinstance(s.roll, Rush) or s.roll.attacks)
                and (roll_way == 2 or not new_jump) and (me.on_ground or me.can_air_roll)):
            self._start_roll(me, 0 if roll_way > 1 else roll_way, roll_way == 3)
        dancing = me.roll > 0 and s.roll.attacks
        if me.rushing and action.move != me.roll_way:
            me.roll = 0.0                            # let go: he brakes hard
        rushing = me.rushing
        if rushing:
            ready = me.roll >= s.roll.windup_time
            me.roll = min(s.roll.windup_time, me.roll + DT)
            me.roll_wait = s.roll.cooldown
            me.duck = approach(me.duck, 0, DT / DUCK_TIME)
            me.vx = approach(me.vx, me.roll_way * s.roll.speed * ready,
                             (s.roll.speed_up if ready else 1200) * DT)
        elif me.roll:
            if s.roll.spray and action.stab:
                self._spray(me)
            me.roll = max(0.0, me.roll - DT)
            me.duck = approach(me.duck, s.roll.low, DT / DUCK_TIME)
            me.vx = me.roll_way * s.roll.speed * (1 if me.roll else 0.5)
            if me.roll_way == 0:
                me.vy = (1 if me.roll_down else -1) * s.roll.speed * (1 if me.roll else 0.4)
            if not dancing:
                return

        if (action.special and me.special is None and not dancing and me.special_wait == 0
                and me.attack_time is None and not me.blocking):
            self._start_special(me)
        if me.special:
            if not rushing:
                self._during_special(me, action)
            return

        if me.blocking:
            me.charge = None
        elif action.stab and me.attack_time is None and me.charge is None:
            self._attack(me, s.stab, 0.0, action.move)
        elif action.heavy and me.attack_time is None:
            if me.charge is None:
                me.charge = 0.0
            else:
                me.charge = min(1.0, me.charge + DT / s.heavy.charge_time)
        elif me.charge is not None:                  # let go: hit
            self._attack(me, s.heavy, me.charge, action.move)
        if dancing:
            return
        if rushing:                                  # he can leap once he is moving
            if (ready and new_jump and me.on_ground
                    and (me.attack_time is None or me.attack is s.stab)):
                if me.y < FLOOR and action.down:
                    me.drop_timer = 0.2
                else:
                    me.vy = -s.jump_power
                    me.jumping = True
                    me.on_ground = False
            elif (new_jump and not me.on_ground and s.fly and me.can_double_jump
                    and (me.attack_time is None or me.attack is s.stab)):
                self._take_off(me)
            return

        # Every other move beats ducking, so nobody can block down there, and only
        # the gun bot can attack.
        busy = me.attack_time is not None or me.charge is not None
        ducking = (action.down and me.on_ground and not me.blocking
                   and (s.ducks_and_attacks or not busy))
        me.duck = approach(me.duck, ducking, DT / DUCK_TIME)

        speed = s.walk_speed
        if me.blocking or ducking:
            speed = 0
        elif me.attack_time is not None and me.on_ground:
            speed *= 0.4
        elif me.charge is not None and me.on_ground:
            speed *= CHARGE_WALK
        grip = 2600 if me.on_ground else 1500
        me.vx = approach(me.vx, action.move * speed, grip * s.grip * DT)

        # Quick attacks do not stop a jump, so the button can stay down.
        can_jump = me.attack_time is None or me.attack is s.stab
        if me.on_ground and not me.blocking:
            if me.y < FLOOR and (down_twice or new_jump and action.down):
                me.drop_timer = 0.2
            elif new_jump and can_jump:
                me.vy = -s.jump_power
                me.jumping = True
                me.on_ground = False
        elif new_jump and me.can_double_jump and can_jump and s.fly:
            self._take_off(me)
        elif new_jump and me.can_double_jump and can_jump:
            me.vy = -s.double_jump
            me.jumping = False         # always full height, so the flip has time
            me.can_double_jump = False
            # One turn forward that ends upright, however tilted it was before.
            me.flip = (action.move or me.facing) * 2 * math.pi - me.angle
            me.flip_time = FLIP_TIME
            me.spin = 0.0
            self._event("jump", me.x, me.y, me)

    def _take_off(self, me):
        me.fly = me.spec.fly.fly_time
        me.can_double_jump = False
        me.jumping = False
        me.vy = min(me.vy, -60.0)                    # off the ground, even right above it
        self._event("jump", me.x, me.y, me)

    def _attack(self, me, attack, charge, move):
        me.attack = attack
        me.attack_charge = charge
        me.attack_time = attack.windup_time * CHARGE_WINDUP * charge
        me.attack_landed = False
        me.attack_pace = 1.0
        me.charge = None
        if me.spec.aims:
            me.aim = me.next_aim
        if me.spec.aims and not move:                # standing still, she looks at the enemy
            me.facing = 1 if math.cos(me.aim) >= 0 else -1

    # ---- roll, hook, slide and flash ----

    def _start_roll(self, me, way, down=False):
        me.roll = me.spec.roll.roll_time
        me.roll_wait = me.spec.roll.cooldown
        me.roll_way = way
        me.spin = 0.0
        if isinstance(me.spec.roll, Rush):
            me.roll = DT
            me.facing = way
            return
        if not me.on_ground:
            me.can_air_roll = False
            me.jumping = False
            me.vy = 0.0                              # and stays at this height, see _move
        if not me.spec.roll.low:                     # she always takes off
            me.roll_from = me.y if me.on_ground and not down else float(FLOOR)
            me.roll_down = down
            me.has_lifted = False
            me.on_ground = False
            me.jumping = False

    def _spray(self, me):
        """His gun turns with him, so the shots go out in a circle."""
        s = me.spec.roll
        done = 1 - me.roll / s.roll_time
        before = done - DT / s.roll_time
        if math.floor(done * s.spray_shots + 1e-6) == math.floor(before * s.spray_shots + 1e-6):
            return
        turn = done * 2 * math.pi * me.roll_way * me.facing
        c, sin = math.cos(turn), math.sin(turn)
        x, y = me.spec.muzzle
        y += 48 * (1 - DUCK_HEIGHT) * me.duck + me.height / 2
        ends = me.place([(px * c - y * sin, px * sin + y * c - me.height / 2) for px in (x, x + 1)])
        bullet = Bullet(me, s.spray)
        bullet.x, bullet.y = ends[0]
        bullet.way = ends[1][0] - ends[0][0], ends[1][1] - ends[0][1]
        self.bullets.append(bullet)

    def _float(self, me, other):
        """She pirouettes through the enemy, who floats up. It does not stop what he is doing."""
        if not overlap(me.body(), other.body()):
            return
        me.has_lifted = True
        if other.flip:                               # nothing gets through this shield
            self._event("block", *other.middle(), other)
        elif other.blocking and (me.x - other.x) * other.facing >= 0:
            # A block stops her. She bounces off, open for a counterattack.
            self._stop(me, me.spec.roll.blocked_time)
            me.vx = 160 * (1 if me.x >= other.x else -1)
            me.vy = -120.0
            self._event("bounce", (me.x + other.x) / 2, other.y - 50, me)
        elif not other.steaming:                     # too heavy in steam mode
            other.vy = min(other.vy, -me.spec.roll.lift)
            other.jumping = False                    # letting go of jump does not cut it short
            self._event("float", other.x, other.y, other)

    def _set_special(self, me, stage):
        me.special = stage
        me.special_time = 0.0

    def _start_special(self, me):
        stages = {Hook: "aim", Slide: "coil", Flash: "glow", Updraft: "crouch"}
        self._set_special(me, stages[type(me.spec.special)])
        me.special_wait = me.spec.special.cooldown
        me.charge = None                             # using it gives up a charge

    def _during_special(self, me, action):
        """Walking and ducking while the hook or slide is going on."""
        sliding = me.special == "slide"
        me.duck = approach(me.duck, sliding, DT / DUCK_TIME)
        if sliding:
            return
        speed = me.spec.walk_speed
        if me.on_ground:
            speed *= 0.4 if me.special in ("aim", "glow") else 0
        me.vx = approach(me.vx, action.move * speed, (2600 if me.on_ground else 1500) * DT)

    def _slide(self, me, other):
        s = me.spec.special
        x, y = me.middle()
        to_x, to_y = other.middle()
        if me.special == "coil":
            if me.special_time < s.ready_time:
                return
            self._set_special(me, "slide")
            me.special_way = (0.0, 0.0)
            me.passing = False
            me.jumping = False
            me.flip = 0.0
            me.spin = 0.0
        if me.on_ground:
            me.special_way = me.facing, 0.0
        elif me.special_way == (0.0, 0.0):           # a dash in the air aims once
            far = math.hypot(to_x - x, to_y - y) or 1.0
            me.special_way = (to_x - x) / far, (to_y - y) / far
            me.facing = 1 if to_x >= x else -1
        way_x, way_y = me.special_way

        over = me.special_time >= s.slide_time
        if me.passing and me.special_time < s.slide_time + 0.3:
            # After a trip he stops as soon as he is out on the other side.
            a, b = me.half_size(), other.half_size()
            gap = abs(way_x) * (a[0] + b[0]) + abs(way_y) * (a[1] + b[1])
            over = (x - to_x) * way_x + (y - to_y) * way_y >= gap
        if over:
            me.special = None
            if me.passing:                           # turn around to the enemy
                me.facing = 1 if to_x >= x else -1
                me.vx *= 0.3
            if not me.on_ground:
                me.vx *= 0.5
                me.vy *= 0.3
            return
        me.vx = way_x * s.speed
        if not me.on_ground:
            me.vy = way_y * s.speed - GRAVITY * DT   # a straight line, without falling
        me.hook_x, me.hook_y = x + way_x * 100, y + way_y * 100

    def _flash(self, me, other):
        s = me.spec.special
        if me.special == "glow":
            if me.special_time >= s.glow_time:
                self._set_special(me, "flash")
                me.passing = False                   # nobody stunned yet
            return
        if me.special_time >= s.flash_time:
            me.special = None
            return
        x, y = me.visor()
        to_x, to_y = other.middle()
        far = math.hypot(to_x - x, to_y - y) or 1.0
        way_x, way_y = math.cos(me.angle) * me.facing, math.sin(me.angle) * me.facing
        lit = (far <= s.reach
               and (to_x - x) * way_x + (to_y - y) * way_y >= far * math.cos(s.angle))
        looking = (x - to_x) * other.facing * math.cos(other.angle) > 0
        if lit and looking and not me.passing and not other.steaming:    # even stops a hook
            me.passing = True                        # only once per flash
            if other.flip:
                self._event("block", to_x, to_y, other)
                return
            self._stop(other, s.stun_time)
            other.stone = s.stun_time
            other.vx = math.copysign(s.knockback, to_x - x)
            other.vy = -s.knockback * 0.4
            self._event("flash", to_x, to_y - 20, other)

    def _updraft(self, me, other):
        s = me.spec.special
        if me.special == "crouch":
            # Where the tornado stands. In the air it hangs down below her.
            me.hook_x = me.x
            me.hook_y = me.y if me.on_ground else min(FLOOR, me.y + s.reach_below - s.reach)
            if me.special_time < s.ready_time:
                return
            self._set_special(me, "rise")
            x, y = me.middle()
            to_x, to_y = other.middle()
            blocked = other.blocking and (me.x - other.x) * other.facing >= 0
            down = to_y - y
            if down > 0:
                down *= s.reach / s.reach_below
            me.carrying = math.hypot(to_x - x, down) <= s.reach and not (
                blocked or other.hooking or other.steaming)
            self._event("jump", me.x, me.y, me)
            if me.carrying and other.flip:
                me.carrying = False
                self._event("block", to_x, to_y, other)
            if me.carrying:
                other.health -= s.damage
                self._event("lift", to_x, to_y, other, s.damage)
                self._stop(other, s.stun_time)
                me.hook_y = max(me.hook_y, other.y)
        if me.special_time >= s.rise_time:
            me.special = None
            return
        me.rising = s.speed * (1 - 0.7 * me.special_time / s.rise_time)
        me.vx = approach(me.vx, 0, 1500 * DT)
        me.hook_x = me.x
        if me.carrying:
            # Both circle around the middle, so the enemy stays right beside her.
            # Someone who was lower gets pulled up faster, until he is next to her.
            other.rising = max(1.0, me.rising + min(500.0, (other.y - me.y) * 6))
            other.stun = max(other.stun, s.stun_time)
            me.facing = side = 1 if other.x >= me.x else -1
            space = me.half_size()[0] + other.half_size()[0] + 10
            other.vx = max(-300.0, min(300.0, (me.x + side * space - other.x) * 10))
            other.vy = min(other.vy, 0.0)
            me.hook_x = (me.x + other.x) / 2

    def _hook(self, me, other):
        s = me.spec.special
        mouth_x, mouth_y = me.mouth()
        if me.special == "aim":
            me.facing = 1 if other.x >= me.x else -1
            mouth_x, mouth_y = me.mouth()
            x, y = other.middle()
            far = math.hypot(x - mouth_x, y - mouth_y) or 1.0
            me.special_way = (x - mouth_x) / far, (y - mouth_y) / far
            # Already peeks out of the mouth, pointing at the enemy.
            me.hook_x, me.hook_y = (mouth_x + me.special_way[0] * 16,
                                    mouth_y + me.special_way[1] * 16)
            if me.special_time >= s.aim_time:
                self._set_special(me, "out")
        elif me.special == "out":
            me.hook_x += me.special_way[0] * s.speed * DT
            me.hook_y += me.special_way[1] * s.speed * DT
            x, y, w = me.hook_x, me.hook_y, s.size
            hook = [(x - w, y - w), (x + w, y - w), (x + w, y + w), (x - w, y + w)]
            if boxes_touch(hook, other.hurtbox()):
                if other.flip:                       # bounces off
                    self._event("block", x, y, other)
                    self._set_special(me, "back")
                else:
                    self._catch(me, other)
            elif (math.hypot(x - mouth_x, y - mouth_y) >= s.reach
                  or not (0 < x < WIDTH and 0 < y < FLOOR)):
                self._set_special(me, "back")
        elif me.special == "pull":
            self._pull(me, other)
        else:                                        # roll the chain back in
            left = s.miss_time - me.special_time
            if left <= DT:
                me.special = None
                return
            me.hook_x += (mouth_x - me.hook_x) * DT / left
            me.hook_y += (mouth_y - me.hook_y) * DT / left

    def _catch(self, me, other):
        s = me.spec.special
        other.health -= s.damage
        self._event("hook", me.hook_x, me.hook_y, other, s.damage)
        self._stop(other, s.hold_time)
        self._set_special(me, "pull")
        me.roll = 0.0                                # and he stands still for the pull

    def _pull(self, me, other):
        """Drag the enemy in front of the robot, upright and helpless."""
        s = me.spec.special
        gap = me.half_size()[0] + other.half_size()[0] + 12
        way_x, way_y = me.x + me.facing * gap - other.x, me.y - other.y
        far = math.hypot(way_x, way_y)
        other.stun = max(other.stun, s.hold_time)
        other.spin = 0.0
        other.angle = approach(other.angle, 0, STAND_UP * DT)
        me.hook_x, me.hook_y = other.middle()
        if far < 20 or me.special_time > 0.6:        # there, or something is in the way
            other.vx = other.vy = 0.0
            me.special = None
            return
        speed = min(s.pull_speed, far / DT)
        other.vx, other.vy = way_x / far * speed, way_y / far * speed
        other.on_ground = False
        other.drop_timer = 2 * DT                    # platforms do not stop the pull

    def _trip(self, me, other):
        s = me.spec.special
        point = ((me.x + other.x) / 2, other.y - 15)
        if other.blocking and (me.x - other.x) * other.facing >= 0:
            # A block stops the slide. He bounces off, open for a counterattack.
            self._stop(me, s.blocked_time)
            me.vx = 160 * (1 if me.x >= other.x else -1)
            me.vy = -120.0
            other.health -= s.damage * BLOCKED_DAMAGE
            self._event("block", *point, other, s.damage * BLOCKED_DAMAGE)
            return
        me.passing = True
        damage = s.damage * other.hurt
        other.health -= damage
        self._event("trip", *point, other, damage)
        if other.hooking or other.steaming:
            return
        if not other.on_ground:
            self._stop(other, s.trip_time)
            return
        self._stop(other, 0.0)
        other.on_ground = True
        other.angle = -0.1 * me.facing               # the feet slip away, down it goes
        other.down_timer = s.trip_time

    def _stop(self, r, stun_time):
        """Interrupt whatever a robot is doing."""
        r.lifted = r.lifted or r.on_ground and r.angle != 0
        r.attack_time = None
        r.special = None
        r.roll = 0.0
        r.fly = 0.0
        r.charge = None
        r.blocking = False
        r.jumping = False
        r.flip = 0.0
        r.down_timer = 0.0
        r.stun = max(r.stun, stun_time)
        r.on_ground = False

    def _rotate(self, r):
        if r.on_ground:
            r.lifted = False
            # Lie on its side after a fall, otherwise straighten up.
            target = math.copysign(math.pi / 2, r.angle) if r.down_timer > 0 else 0
            r.angle = approach(r.angle, target, STAND_UP * DT)
            return
        # Spin around the middle of the body, so its lowest edge moves.
        before = r.half_size()[1]
        turn = r.spin * DT
        if r.roll and not r.spec.roll.low:           # tips over, and back up at the end
            target = r.roll_way * math.pi / 2 if r.roll > LEAN_TIME else 0
            turn = approach(r.angle, target, math.pi / 2 * DT / LEAN_TIME) - r.angle
        elif r.special == "slide" or r.lifted or r.roll or r.rising:    # these quickly get upright
            turn = approach(r.angle, 0, 3 * STAND_UP * DT) - r.angle
        elif r.flip:
            turn = r.flip * min(1, DT / r.flip_time)
            r.flip = r.flip - turn if r.flip_time > DT else 0.0
            r.flip_time = max(0.0, r.flip_time - DT)
        r.angle = math.remainder(r.angle + turn, 2 * math.pi)
        r.y += r.half_size()[1] - before

    def _move(self, r):
        old_y = r.y
        self._rotate(r)
        half, half_height = r.half_size()
        was_in_air = not r.on_ground
        r.jumping = r.jumping and r.vy < 0
        # Holding jump gives the full height, letting go early cuts it short.
        cut_short = r.jumping and not r.jump_held
        falling = r.vy
        # Nobody floats while stunned, or hits would keep her in the air for too long.
        weight = r.spec.weight if r.stun == 0 else 1
        r.vy += GRAVITY * weight * (SHORT_JUMP if cut_short else 1) * DT
        if r.roll and was_in_air and not r.rushing:                    # a roll in the air is level
            r.vy = 0.0 if r.roll_way else (1 if r.roll_down else -1) * r.spec.roll.speed
        if r.fly:
            r.vy = approach(falling, -r.spec.fly.speed, r.spec.fly.lift * DT)
        if r.rising:                                 # carried by a tornado
            r.vy, r.rising = -r.rising, 0.0
        # Jets swivel to point at the ground, so they also work during a flip.
        r.jets_on = (r.spec.jet_fall_speed > 0 and r.jump_held and was_in_air
                     and r.vy > 0 and r.stun == 0 and not r.rushing) or r.fly > 0
        if r.jets_on:
            r.vy = min(r.vy, max(r.spec.jet_fall_speed, falling - JET_BRAKE * DT))
        r.x = min(max(r.x + r.vx * DT, half), WIDTH - half)
        r.y += r.vy * DT
        r.on_ground = False
        if r.y < 2 * half_height:                    # ceiling
            r.y, r.vy = 2 * half_height, max(0.0, r.vy)
        if r.roll and not r.spec.roll.low:
            r.y = min(r.y, r.roll_from)
            if r.roll_down and not r.roll_way and r.y >= FLOOR:
                r.roll = 0.0                         # touches down, back on her feet
            return
        if r.vy < 0:
            r.y = min(r.y, FLOOR)
            return
        ground = FLOOR if r.y >= FLOOR else None
        if r.drop_timer == 0 and not (r.jets_on and r.spec.floats_through):
            for left, right, y in PLATFORMS:
                if old_y <= y <= r.y and left < r.x + half and r.x - half < right:
                    ground = y
        if ground is not None:
            r.y, r.vy, r.on_ground = float(ground), 0.0, True
            r.jets_on = False
            r.can_double_jump = r.spec.double_jump > 0 or (
                r.spec.fly is not None and r.fly_wait == 0)
            r.fly = 0.0
            r.can_air_roll = not isinstance(r.spec.roll, Rush)
            r.flip = 0.0
            if was_in_air:
                self._land(r)

    def _land(self, r):
        r.spin = 0.0
        if abs(r.angle) <= SAFE_ANGLE or r.special == "slide" or r.lifted or r.roll:
            return                                   # back on its feet
        r.down_timer = DOWN_TIME
        r.attack_time = None
        r.special = None
        r.charge = None
        r.vx *= 0.3
        self._event("fall", r.x, r.y - 10, r)

    def _separate(self):
        """Robots are solid: push them apart when their bodies overlap."""
        a, b = self.robots
        if any(r.special == "slide" and r.passing for r in self.robots):
            return                                   # sliding through the enemy
        if not overlap(a.body(), b.body()):
            a.inside = b.inside = False
            return
        for r in self.robots:
            if r.roll and not r.rushing and r.spec.roll.lift:
                r.inside = True                      # a pirouette goes through the enemy
                return
        left, right = (a, b) if a.x <= b.x else (b, a)
        left_half, right_half = left.half_size()[0], right.half_size()[0]
        gap = left_half + right_half
        if a.inside or b.inside:                     # slide apart gently after it
            gap = min(gap, right.x - left.x + 8)
        push = (gap - (right.x - left.x)) / 2
        left.x = max(left.x - push, left_half)
        right.x = min(right.x + push, WIDTH - right_half)
        # If a wall stopped one of them, the other takes the rest.
        if right.x - left.x < gap:
            if left.x == left_half:
                right.x = left.x + gap
            else:
                left.x = right.x - gap

    def _shoot(self):
        """Fire guns, move all bullets and see what they hit."""
        for me in self.robots:
            if (me.attack.bullet_speed and me.attack_phase == "active"
                    and not me.attack_landed):
                me.attack_landed = True              # one bullet per attack
                self.bullets.append(Bullet(me))
        flying = []
        for b in self.bullets:
            other = self.robots[1 - self.robots.index(b.owner)]
            if boxes_touch(b.box(), other.hurtbox()):
                self._hit(b.owner, other, b)
                continue
            step = b.attack.bullet_speed * DT
            b.x += b.way[0] * step
            b.y += b.way[1] * step
            b.left -= step
            in_platform = not b.owner.spec.shoots_through and any(
                left < b.x < right and y < b.y < y + 14 for left, right, y in PLATFORMS)
            if b.left > 0 and 0 < b.x < WIDTH and 0 < b.y < FLOOR and not in_platform:
                flying.append(b)
        self.bullets = flying

    def _hit(self, me, other, bullet=None):
        s, charge = (bullet.attack, bullet.charge) if bullet else (me.attack, me.attack_charge)
        damage = s.damage * (1 + (s.charge_damage - 1) * charge) * other.hurt
        knockback = s.knockback * (1 + (CHARGE_PUSH - 1) * charge)
        if bullet:                                   # push along with the bullet
            away = math.copysign(1, bullet.way[0])
            point = (bullet.x, bullet.y)
            in_front = away * other.facing <= 0
        else:
            me.attack_landed = True
            # Push away from the attacker, which may be hitting upside down.
            away = me.facing if me.x == other.x else math.copysign(1, other.x - me.x)
            point = ((me.x + other.x) / 2 + away * 10, other.y - 50)
            in_front = (me.x - other.x) * other.facing >= 0
        if other.flip:                               # nothing gets through this shield
            self._event("block", *point, other)
            return
        blocked = other.blocking and in_front      # a block does not protect the back
        if blocked and charge == 1:      # a full charge smashes through
            other.guard, other.guard_broken = 0.0, True
        elif blocked:
            damage_left = damage * BLOCKED_DAMAGE
            other.health -= damage_left
            other.vx = away * knockback * 0.35
            other.guard = max(0.0, other.guard - damage / 60)
            other.guard_broken = other.guard == 0
            self._event("block", *point, other, damage_left)
            return
        other.health -= damage
        self._event("break" if blocked else "hit", *point, other, damage)
        if other.steaming:
            other.vx += away * knockback * other.spec.roll.push
            return
        if other.hooking or other.attack.armor and other.attack_time is not None:
            other.vx = away * knockback              # pushed, but not interrupted
            return
        if other.charge is not None or (other.attack is other.spec.heavy
                                        and other.attack_phase in ("windup", "active")):
            self._event("cancel", *point, other)
        self._stop(other, s.stun_time)
        first, other.hit_lately = other.hit_lately == 0, COMBO_TIME
        close = not bullet or s.bullet_growth > 0    # ring beams are close hits, too
        if first and close and me.attack_time is not None and me.attack is s:
            # Finish the move sooner. After a miss or a block it takes the full time.
            left = s.windup_time + s.hit_time + s.recover_time - me.attack_time
            me.attack_pace = max(1.0, left / (s.stun_time - HIT_ADVANTAGE))
        other.vx = away * knockback
        other.vy = -knockback * 0.4

    def _spikes(self, r):
        half = r.half_size()[0]
        left = r.x - half < SPIKE_WIDTH
        right = r.x + half > WIDTH - SPIKE_WIDTH
        if r.y < FLOOR - 4 or r.spike_timer > 0 or not (left or right):
            return
        damage = SPIKE_DAMAGE * r.hurt
        r.health -= damage
        r.spike_timer = SPIKE_COOLDOWN
        self._stop(r, 0.2)
        for enemy in self.robots:                    # spikes tear it off the hook
            if enemy is not r and enemy.special == "pull":
                self._set_special(enemy, "back")
        r.vx = 380 if left else -380
        r.vy = -420
        self._event("spike", r.x, r.y - 15, r, damage)

    def _check_winner(self):
        a, b = self.robots
        for r in self.robots:
            r.health = max(0.0, r.health)
        if a.health > 0 and b.health > 0 and self.time_left > 0:
            return
        # Compare the share of health left, because the robots differ.
        share_a, share_b = a.health / a.spec.health, b.health / b.spec.health
        if share_a == share_b:
            self.winner = "draw"
        else:
            self.winner = 0 if share_a > share_b else 1
