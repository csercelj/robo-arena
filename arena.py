"""Robo Arena game rules.

No graphics or keyboard code in here, so matches can later run at full speed
for machine learning. Positions are in pixels, y points down, and a robot's
(x, y) is the middle of its lowest edge. Angles are in radians, clockwise.
"""
import math
from dataclasses import dataclass, replace
from types import SimpleNamespace

DT = 1 / 60            # one step of the game, in seconds
WIDTH = 1160
DIVE_LIMIT = 1.75     # the drill turns at most this far from straight down, in radians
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
BUTTONS = "block", "stab", "heavy", "special", "jump"
DOUBLE_PRESS = 0.3     # seconds in which pressing down twice drops through a platform
ARM = 3                # the shoulder of an aiming arm is this far in front of the middle
DUCK_TIME = 0.08       # seconds to get down or up again
HIT_ADVANTAGE = 0.05   # after landing a close hit, seconds the attacker is free before the enemy
COMBO_TIME = 0.6       # only for the first hit in this time, or stabbing would never stop
HURL_SPEED = 560       # of whoever gets thrown out of a shock wave
# What an attack does to somebody it hits, from weak to strong. Everybody it hits also gets the
# damage. Robot.firm says up to which of them he just goes on with what he is doing.
SNEAK = 1    # hurts or slows down, but interrupts nothing: poison, bleeding, ink, the first lashes
HIT = 2      # interrupts for a moment and pushes away
TRIP = 3     # knocks him over
HOLD = 4     # he cannot get away: tornado, lance, bubble, flurry, rammed into the ground
BREAK = 5    # stops everything but steam, vines and whirl: the hook and turning to stone

GUARD_USE = 0.35       # share of the shield that a second of blocking uses up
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
    homing: float = 0.0         # how fast it turns towards the enemy, in radians per second
    homing_full: float = 0.0    # it does so for this many seconds, then less and less
    homing_end: float = 0.0     # and from here on it flies straight
    loop: float = 0.0           # the same for one that he throws away from the enemy, until it has turned around
    shots: int = 1              # this many at once, they appear above him,
    hover_time: float = 0.0     # stay there for so long and then fly at the enemy,
    hover_gap: float = 0.0      # each one a bit after the one before
    whack: "Attack | None" = None   # and this hits whoever is close at the same moment

    # Only for heavy attacks
    charge_time: float = 0.0    # how long to hold the key for a full charge
    charge_damage: float = 1.0  # damage of a fully charged hit, compared to normal
    charge_wide: int = 0        # how much higher it hits with a full charge, and a bit lower
    charge_far: int = 0         # and how much farther it reaches or flies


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
    """A fast slide on the ground, below stabs, that trips the enemy, also right through his block, and
    ends behind him. In the air it is a dash in a straight line at the enemy, and
    after landing the rest of the way is a slide."""
    damage: int
    reach: int           # how far the feet go past the body
    speed: int
    ready_time: float    # crouches first, as a warning
    slide_time: float
    trip_time: float     # how long a tripped enemy lies on the ground, or is stunned in the air
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Flash:
    """A bright light out of the visor. It hurts everybody in it and stuns who looks at it.
    A block towards it, a flip and the knight's whirl keep it off."""
    damage: int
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
class Gust:
    """The special of the oven bot: he blows wind full of oil out of his oven while he holds it, but
    not for long. He can walk, jump and blow up his coal meanwhile. It pushes the enemy and coal away and covers them and the
    ground with oil. A shield keeps the oil off. When the wind meets fire,
    it burns as well until it ends. An enemy covered in oil catches fire from anything that
    burns."""
    ready_time: float    # breathes in first
    blow_time: float     # blows at most this long
    least_time: float    # and at least this long
    walk: float          # how fast he walks meanwhile
    cooldown: float      # seconds from the end of one to the next
    reach: int
    flame: float         # so much longer it is when it burns, or it would not get to those it has pushed away
    longest: int         # one blow leaves no more oil than this, like Slick.longest
    leap: int            # fire on the ground jumps so far onto somebody covered in oil
    wide: tuple          # half as high as the wind, close to him and at its end
    wind: int            # how hard it pushes, in speed per second
    fast: int            # up to this speed
    oily_time: float     # how long the oil sticks to the enemy
    burn_time: float     # how long he burns
    burn_damage: int     # every time
    burn_every: float    # seconds between two of these
    coal_more: float     # damage and reach of coal covered in oil, compared to a dry one


@dataclass(frozen=True)
class Slick:
    """The oil that the oven bot slides on. It stays on the ground behind him, and from the air it
    drips down. An explosion close
    to it sets it on fire, and the fire runs along it, also from one trail to the next."""
    longest: int         # one slide leaves no more than this, on the ground and platforms together
    stay_time: float     # how long the oil stays
    burn_time: float     # and how long it burns
    most: int            # trails at the same time, the oldest one goes first
    spread: int          # how fast the fire runs along it
    damage: int          # every time it burns the enemy
    every: float         # seconds between two of these
    high: int            # how high the flames hurt


@dataclass(frozen=True)
class Lob:
    """The heavy attack of the oven bot: he throws a lump of coal in an arc, the longer he charges
    the higher and farther. It flies through platforms and stays where it lands. Pressing heavy
    again blows it up, which hurts the enemy and throws him away. In the air he rides the explosion himself:
    it throws him even farther, and he can do everything on the way."""
    damage: int
    own_damage: int      # what it costs himself when he is that close to it
    wear: float          # a block that stops it loses so much of its shield
    reach: int           # how far the explosion goes from the coal
    push: int            # how fast the enemy is thrown away
    ride: int            # and how fast he is himself, in the air
    shove: int           # and on the ground
    rides: int           # so often in one flight, after that it hardly lifts him until he lands
    stun_time: float     # for the enemy
    near: tuple          # speed forward and up after just a tap: it drops in front of him
    far: tuple           # and with a full charge
    size: int            # half as wide as the coal
    cooldown: float      # seconds from the explosion to the next throw
    fuse: float          # when sparks or fire have hit it, it blows up so much later
    arm: float           # pressing heavy again works only this long after the throw, before that nothing happens


@dataclass(frozen=True)
class Cloud:
    """A cloud of poison that stays where he let it out. It slowly hurts an enemy inside,
    and a block does not help. It does not stop what the enemy is doing. He turns into poison
    himself when he lets it out: nothing can hurt him, and he drifts away."""
    damage: int          # per second
    reach: int           # how far it goes from its middle
    ready_time: float    # wait before it comes out
    stay_time: float     # how long it stays
    mist_time: float     # how long he is a cloud himself, always the same
    mist_speed: int      # how fast he drifts then, in every direction
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Throw:
    """The heavy attack throws a sai instead of hitting. It flies straight through the enemy,
    unless he blocks it. Then it bounces off. It sticks in whatever it meets and stays there. Down twice teleports him
    to the one he threw first."""
    count: int           # how many he has
    speed: int
    charge_speed: int    # how much faster a fully charged one flies
    charge_reach: int    # and how much farther, before it drops
    back_time: float     # a stuck one returns to his hand by itself after this long
    teleport_time: float # he dissolves in the first half of it and appears in the second
    teleport_lag: float  # then he hangs there, helpless, for this long
    teleport_wait: float # seconds from one teleport to the next
    bare_hands: float    # share of the damage of a quick attack without any sai
    mark_time: float     # whoever a sai hits is marked for this long
    cut: Attack          # then the next quick attack with a sai is this one and uses up the mark.
    bleed_damage: int    # It makes him bleed: he loses this much each time,
    bleed_times: int     # so many times
    bleed_every: float   # with so many seconds between


@dataclass(frozen=True)
class Climb:
    """He holds on to the side walls and climbs with up and down, always upright. Away from
    the wall lets go, together with up he jumps off."""
    speed: int
    slip: int            # how fast he slides down while he does nothing or attacks
    grip_time: float     # how long he can hold on, until he has been on the ground again
    jump_x: int
    jump_y: int


@dataclass(frozen=True)
class Ink:
    """Ink that splashes out like water out of a loose hose: it swings up and down, twitches,
    and falls to the ground. Whoever it hits is glued for a while: he walks
    slowly, jumps low, and can not roll, dash, race off, teleport or fly. It does not stop what
    he is doing, and a block keeps it off."""
    shot: Attack         # one drop of it
    ready_time: float    # wait before it comes out
    spray_time: float    # how long it lasts
    drops: int           # how many come out in that time
    swing: float         # it swings this far up and then down, in radians
    wild: float          # and twitches this far around that
    tilt: float          # the hose points this far up
    drop_fall: int       # how quickly the drops fall
    glue_time: float
    glue_walk: float     # speed of who is glued, compared to normal
    glue_jump: float     # and the takeoff speed of his jumps
    glue_attack: float   # and the speed of his attacks and of charging them
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Thorns:
    """Thick vines burst out of his back and lash at everybody around him. They pull the
    enemy closer, and only the last one stuns him and throws him away. He can walk and
    attack meanwhile, shots get stuck in the vines, and nothing can stop him."""
    damage: int          # per lash
    last_damage: int     # the last one hits harder
    reach: int           # from the middle of his body, all around
    guard_reach: int     # shots this close get stuck
    ready_time: float    # he shakes first, as a warning
    lashes: int
    lash_every: float    # seconds from one to the next
    last_stun: float
    pull: int            # how fast every lash pulls the enemy closer
    knockback: int       # and how hard the last one throws him
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Boulder:
    """He curls up and rolls until he presses down again. He can turn around and jump on
    the way. The faster he hits somebody, the more it hurts. He rolls right
    through the enemy, knocks him over and rolls on.
    Curling up sends out a shock wave that pushes away whoever is close, and shots."""
    damage: int          # at full speed
    speed_up: int        # how much faster he gets per second
    least_speed: int     # any slower and it does nothing
    trip_time: float     # how long the enemy lies on the ground
    hit_wait: float      # seconds until he can hurt somebody again
    bounce: float        # share of his speed that he bounces off a block with
    burst_reach: int     # the shock wave, from the middle of his body, all around
    burst_guard: float   # it hits and knocks shots away for this long, as long as the ring is seen
    burst_knockback: int
    burst_stun: float


@dataclass(frozen=True)
class Stomp:
    """The heavy attack in the air: he hangs there for a moment and then slams down on his
    iron foot. It rams whoever is below him into the ground, and he bounces off him. On the ground
    it makes a wave to both sides, a jump gets over it."""
    damage: int          # right on top of somebody
    bury_time: float     # so long he is stuck in the ground, or until something else hits him
    bury_wait: float     # and then nobody can ram him in again for so long
    trip_time: float     # he only falls over then
    wave_damage: int     # right next to his foot, after a low jump
    wave_high: int       # and after the highest one
    wave_high_at: int    # so far he falls then
    wave_edge: float     # this share of it is left at the end of the wave
    wave_reach: int      # from his foot to each side
    wave_grow: float     # and so much farther for every step that he came down from higher
    wave_knockback: int
    wave_stun: float
    ready_time: float    # hangs in the air first, as a warning
    speed: int
    stuck_time: float    # helpless after the landing, but not if he lands on somebody
    bounce: int          # how fast he jumps off somebody he has hit


@dataclass(frozen=True)
class Leap:
    """His only jump: down squeezes his spring, and letting go makes him jump. A tap is like a normal
    jump, and the longer he holds it, the higher he gets, and with a direction also the farther.
    He can do nothing else meanwhile. Up is his step on the spot, which also ends the squeezing."""
    power: int           # takeoff speed with a full charge, a tap is like jump_power
    charge_time: float
    far: int             # how much faster than walking he flies sideways with a full charge


@dataclass(frozen=True)
class Flurry:
    """He punches to the front with both balls, so fast that flames shoot far out of them.
    Whoever is hit is stunned until the last punch throws him away. In the air he hovers.
    The vines of the old bot go on, but he is stunned, too.
    Whoever is too strong to be stunned gets slower and slower in the flames, until he stands.
    They destroy shots, too. Attacks do not stop him, but he cannot turn around meanwhile, and
    he has to cool down afterwards."""
    damage: int          # per punch
    last_damage: int     # the last one hits harder
    reach: int           # of the balls, from the edge of his body
    flame_reach: int     # and of the flames
    flame_time: float    # until they are that long
    storm_gap: int       # nobody can storm closer to him than this against the flames
    storm_brake: float   # speed they have left per step of distance to there
    sink: int            # how fast he sinks in the air meanwhile
    ready_time: float    # his balls heat up first, as a warning
    punches: int
    punch_every: float   # seconds from one to the next
    stun_time: float
    last_stun: float
    push: int            # how fast a punch pushes the enemy away
    knockback: int       # and how hard the last one throws him
    cool_time: float     # helpless afterwards
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Water:
    """He stands on a jet of water. Holding jump pushes him up until the tank is empty. It
    fills up again on the ground. Down and a direction: he surfs on a wave, see Roll, and
    pushes the enemy along. Holding them makes the wave bigger, it starts when he lets go.
    The other direction: he gets off, and the wave rolls on alone. His heavy attack is a bubble
    that traps, longer with more charge."""
    lift_speed: int      # upwards
    lift: int            # how quickly he gets that fast, in speed per second
    tank_time: float     # how long a full tank lasts
    fill_time: float     # how long it takes to fill up again
    wave_damage: int
    wave_stun: float
    wave_push: int       # how fast it throws the enemy away, 30% faster with the biggest wave
    wave_shove: int      # the same for somebody who blocks
    wave_blocked: float  # how long he is stunned himself after surfing into a block
    surge_time: float    # how long to hold for the biggest wave
    surge_damage: float  # damage of that one, compared to a small wave
    surge_long: float    # how much longer it lasts
    surge_speed: float   # and how much faster it is
    surge_reach: int     # how much further it reaches ahead and up
    loose: Attack        # the wave without him, it flies like a shot
    trap_least: float    # how long somebody is stuck in a bubble without any charge,
    trap_time: float     # and with a full one. A hit bursts it
    trap_wait: float     # after he is free again he is safe from the next one for this long

    def throw(self, size):
        """Speed sideways and up of whoever a wave hits, with or without the squid on it."""
        return self.wave_push * (1 + 0.3 * size), 220.0 + 100 * size


@dataclass(frozen=True)
class Whirl:
    """He spins around on his wheel with the lance stretched out. It hits on both sides
    and knocks shots away, but afterwards he is dizzy."""
    damage: int          # per hit
    reach: int           # how far it goes past the body, on both sides
    knockback: int
    stun_time: float
    ready_time: float
    spin_time: float
    hit_every: float     # seconds between two hits
    dizzy_time: float    # helpless for this long afterwards
    cooldown: float      # seconds from one use to the next


@dataclass(frozen=True)
class Wheel:
    """Down: the wheel spins on the spot, by itself. Down again: he races off, faster the
    longer it was spinning. Fast enough he rides up the walls and along the ceiling, until he is out
    of breath. His lance runs through whoever is in the way and carries him into the next
    wall. If he is slower, it only knocks the enemy away."""
    rev_time: float      # until the wheel spins at full speed
    least: float         # share of that before which he can not race off
    slow_speed: int      # speed after hardly any spinning
    end_speed: int       # slower than this and the ride is over
    speed: int           # and at the full one
    stick_speed: int     # needed for walls and ceiling, any slower and he falls off
    pierce_speed: int    # needed to run through somebody
    floor_loss: int      # speed that he loses per second on the ground,
    up_loss: int         # up a wall
    top_loss: int        # along the ceiling
    down_gain: int       # and what he wins back on the way down
    bump_damage: int     # the lance at low speed
    pierce_damage: int   # running through somebody
    slam_damage: int     # and pushing him into a wall
    wedge_time: float    # after that his lance sticks in the wall for this long
    grind_loss: int      # speed he loses per second while he pushes against a block
    grind_push: float    # how fast he pushes it back, compared to his speed
    push: float          # share of a push from the front that slows his ride down
    grind_time: float    # how long he is stunned himself when that stops him
    blocked_time: float  # how long he is stunned himself after riding into a block
    dives: bool          # from a wall or the ceiling he can dive at the enemy like a drill
    leap_x: int          # his jump sideways off a wall
    leap_y: int
    leap_dive: float     # and there he aims this far below level, in radians
    aim_turn: float      # how fast he can turn the lance while he gets ready, in radians per second
    dive_turn: float     # and on his way
    aim_slow: float      # a short tap only turns it this fast, for a careful aim
    aim_time: float      # and after holding the arrow this long it turns at full speed
    aim_help: float      # without an arrow the lance turns towards the enemy, this fast
    dive_help: float     # and on his way
    dive_wide: int       # the drill hits this much further around the lance
    dive_blocked: float  # how long he is stunned himself after drilling into a block
    dive_time: float     # he flies at most this long
    twist_reach: int     # he spins like a drill, and that pulls in enemies this far away
    twist_pull: int      # how fast, right next to him
    plunge_ready: float  # he spins in the air and aims for this long
    plunge_speed: int    # then he flies where the lance points
    plunge_damage: int
    stuck_time: float    # his lance sticks in the ground for this long after a miss
    cooldown: float      # seconds from the end of one ride to the next
    brake_hold: float    # he only brakes if the other direction is held this long
    brake_loss: int      # and then loses this much speed per second


@dataclass(frozen=True)
class Roll:
    """Down and a direction: a quick low roll, once per jump also in the air.
    The ring bot does a pirouette instead: she flies head first and spins. She can
    also do it upwards, or press down twice to go down, through platforms too."""
    speed: int
    roll_time: float
    cooldown: float      # seconds from one roll to the next
    low: float = True    # how far he ducks, 1 is all the way. False: a pirouette
    attacks: bool = False    # can attack and charge during it
    tumbles: bool = False    # only for the picture: head over heels, with red wind lines in the air
    trip_time: float = 0.0        # goes through the enemy, who lies on the ground for this long, without any damage
    blocked_time: float = 0.0     # how long she is stunned herself after dashing into a block
    spray: Attack | None = None   # small shots all around, by themselves
    spray_shots: int = 0          # how many in one full turn
    boulder: Boulder | None = None    # rolls on and on like a rock, and falls in the air
    up_time: float = 0.0          # a pirouette upwards is over after this, so it does not go as far


@dataclass(frozen=True)
class Rush:
    """Left or right twice, and hold: he builds up steam, storms forward and gets faster
    until the key is let go or the steam is used up. Flying uses the same steam. Attacks hurt and slow him, but only spikes stop him, not
    even the flash. He can attack, charge, jump and throw his hook on the way."""
    windup_time: float   # stands and builds up steam first
    speed: int           # top speed
    speed_up: int        # how much faster he gets per second
    push: float          # share of the knockback that he still feels
    hurt: float          # share of all damage that he still takes
    steam_time: float    # how long the steam lasts, on the ground and in the air together
    cooldown: float      # seconds from the end of the steam mode to the next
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
    him. He can also take off during a Rush and keeps its speed. Once per jump. How long the
    steam lasts and the time until he has new steam are in his Rush."""
    speed: int           # upwards
    lift: int            # how quickly he gets that fast, in speed per second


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
    heavy: Attack | None # slow and strong, hold to charge; a full charge empties a shield
    special: Hook | Slide | Flash | Updraft | Cloud | Whirl | Ink | Thorns | Flurry | Gust | None
    roll: Roll | Rush | None = None
    fly: Fly | None = None
    throw: Throw | None = None
    climb: Climb | None = None
    wheel: Wheel | None = None
    water: Water | None = None
    stomp: Stomp | None = None
    lob: Lob | None = None             # what his heavy attack throws
    sparks: int = 0                    # how far around him the sparks of his stab fly. They light oil and coal
    sparks_cooldown: float = 0         # after lighting something, his stab has no sparks for so many seconds
    slick: Slick | None = None         # what he leaves behind when he slides
    air_stab: Attack | None = None     # instead of the stab while he is in the air, all around him
    leap: Leap | None = None
    ducks_and_attacks: bool = False    # can attack and charge while ducking
    muzzle: tuple = (36, -57)          # where bullets come out, for an upright robot
    weight: float = 1.0                # below 1 it floats: weaker gravity
    grip: float = 1.0                  # below 1 it glides: slower to start and stop
    attack_walk: float = 0.4           # speed while attacking, compared to normal
    charge_walk: float = CHARGE_WALK   # and while charging
    block_walk: float = 0.0            # and while blocking
    shield_heavy: bool = False   # can block while he charges the heavy attack, but not while he hits
    floats_through: bool = False       # platforms do not stop it while its jets are on
    shoots_through: bool = False       # platforms do not stop its shots
    turns: bool = False        # can turn around during a stab and during the special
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
        reach=460,
        speed=950,
        size=13,
        aim_time=0.50,
        pull_speed=900,
        hold_time=0.30,
        miss_time=0.22,
        cooldown=4.0,
    ),
    roll=Rush(
        windup_time=0.40,
        speed=480,
        speed_up=600,
        push=1.0,
        hurt=0.5,
        steam_time=2.5,
        cooldown=3.0,
    ),
    fly=Fly(
        speed=250,
        lift=1500,
    ),
)

BLADE = Spec(
    name="Blade bot",
    width=40,
    height=84,
    health=95,

    walk_speed=320,
    jump_power=800,
    spin_speed=11.0,
    double_jump=640,
    jet_fall_speed=0,

    stab=Attack(
        damage=10,
        reach=75,
        knockback=260,
        stun_time=0.12,
        windup_time=0.10,
        hit_time=0.06,
        recover_time=0.16,
    ),
    heavy=Attack(
        damage=12,
        reach=66,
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
        knockback=130,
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
        damage=6,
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
            knockback=130,
            stun_time=0.08,
            windup_time=0,
            hit_time=0,
            recover_time=0,
            bullet_speed=900,
            bullet_size=3,
        ),
        tumbles=True,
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
        up_time=0.32,
        cooldown=1.2,
        low=False,
        attacks=True,
        trip_time=0.45,
        blocked_time=0.30,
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
        recover_time=0.16,
        bullet_speed=620,
        bullet_size=6,
        bullet_growth=16,
    ),
    heavy=Attack(            # big beam
        damage=16,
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
        charge_damage=24 / 16,     # 24 with a full charge
    ),
    special=Updraft(
        damage=4,
        reach=185,
        reach_below=285,
        speed=520,
        ready_time=0.15,
        rise_time=0.75,
        stun_time=0.35,
        cooldown=5.0,
    ),
)

NINJA = Spec(
    name="Ninja bot",
    width=36,
    height=88,
    health=90,

    walk_speed=330,
    jump_power=840,
    spin_speed=10.0,
    double_jump=0,
    jet_fall_speed=0,
    muzzle=(26, -54),

    stab=Attack(             # the fastest attack of all, left and right in turns
        damage=5,
        reach=60,
        knockback=130,
        stun_time=0.08,
        windup_time=0.05,
        hit_time=0.05,
        recover_time=0.07,
    ),
    heavy=Attack(            # throws a sai
        damage=5,
        reach=190,
        knockback=200,
        stun_time=0.18,
        windup_time=0.16,
        hit_time=0.04,
        recover_time=0.20,
        bullet_speed=900,
        bullet_size=5,
        charge_time=0.5,
        charge_damage=2.0,
    ),
    special=Cloud(
        damage=6,
        reach=85,
        ready_time=0.12,
        stay_time=3.0,
        mist_time=0.80,
        mist_speed=420,
        cooldown=6.0,
    ),
    throw=Throw(
        count=2,
        speed=850,
        charge_speed=350,
        charge_reach=0,
        back_time=4.0,
        teleport_time=0.25,
        teleport_lag=0.05,
        teleport_wait=0.5,
        bare_hands=0.5,
        mark_time=2.0,
        cut=Attack(
            damage=10,
            reach=100,
            knockback=320,
            stun_time=0.22,
            windup_time=0.05,
            hit_time=0.05,
            recover_time=0.12,
        ),
        bleed_damage=4,
        bleed_times=4,
        bleed_every=0.5,
    ),
    climb=Climb(
        speed=230,
        slip=25,
        grip_time=2.5,
        jump_x=420,
        jump_y=620,
    ),
)

KNIGHT = Spec(
    name="Knight bot",
    width=38,
    height=92,
    health=100,

    walk_speed=330,
    jump_power=820,
    spin_speed=7.0,
    double_jump=0,
    jet_fall_speed=0,
    grip=0.55,
    attack_walk=0.8,
    charge_walk=0.8,
    block_walk=0.6,
    shield_heavy=True,

    stab=Attack(             # it reaches far and knocks away
        damage=11,
        reach=105,
        knockback=430,
        stun_time=0.22,
        windup_time=0.10,
        hit_time=0.07,
        recover_time=0.16,
    ),
    heavy=Attack(
        damage=12,
        reach=75,
        knockback=620,
        stun_time=0.30,
        windup_time=0.30,
        hit_time=0.08,
        recover_time=0.42,
        charge_time=0.8,
        charge_damage=2.0,
        charge_wide=45,
        charge_far=25,
    ),
    special=Whirl(
        damage=6,
        reach=58,
        knockback=300,
        stun_time=0.18,
        ready_time=0.14,
        spin_time=0.85,
        hit_every=0.28,
        dizzy_time=0.10,
        cooldown=5.0,
    ),
    wheel=Wheel(
        rev_time=0.9,
        least=0.4,
        slow_speed=330,
        end_speed=360,
        speed=760,
        stick_speed=430,
        pierce_speed=580,
        floor_loss=170,
        up_loss=380,
        top_loss=170,
        down_gain=180,
        bump_damage=8,
        pierce_damage=9,
        slam_damage=14,
        wedge_time=0.45,
        grind_loss=1100,
        grind_push=0.3,
        push=1.0,
        grind_time=0.25,
        blocked_time=0.40,
        dives=False,             # it made him too strong
        leap_x=520,
        leap_y=230,
        leap_dive=math.radians(20),
        aim_turn=5.0,
        dive_turn=2.8,
        aim_slow=1.0,
        aim_time=0.25,
        aim_help=0.8,
        dive_help=0.0,
        dive_wide=6,
        dive_blocked=0.20,
        dive_time=1.10,
        twist_reach=320,
        twist_pull=600,
        plunge_ready=0.32,
        plunge_speed=900,
        plunge_damage=28,
        stuck_time=0.0,
        cooldown=0.8,
        brake_hold=0.15,
        brake_loss=3000,
    ),
)

SQUID = Spec(
    name="Squid bot",
    width=44,
    height=92,
    health=100,

    walk_speed=300,
    jump_power=430,
    spin_speed=6.0,
    double_jump=0,
    jet_fall_speed=0,
    weight=0.8,
    grip=0.45,               # glides on the water
    attack_walk=0.7,
    charge_walk=0.7,
    muzzle=(44, -47),

    stab=Attack(             # shoots water out of one horn: weak, but it pushes
        damage=7,
        reach=360,
        knockback=240,
        stun_time=0.11,
        windup_time=0.12,
        hit_time=0.04,
        recover_time=0.20,
        bullet_speed=780,
        bullet_size=6,
    ),
    heavy=Attack(            # a slow bubble; attacks don't stop it
        damage=11,
        reach=480,
        knockback=260,
        stun_time=0.22,
        windup_time=0.26,
        hit_time=0.04,
        recover_time=0.36,
        bullet_speed=340,
        bullet_size=11,
        charge_time=0.6,
        charge_damage=18 / 11,     # 18 with a full charge
        charge_wide=11,            # and the bubble gets this much bigger
        charge_far=200,            # and flies this much farther
    ),
    special=Ink(
        shot=Attack(
            damage=0.6,
            reach=430,
            knockback=0,
            stun_time=0,
            windup_time=0,
            hit_time=0,
            recover_time=0,
            bullet_speed=720,
            bullet_size=6,
            bullet_growth=16,
        ),
        ready_time=0.25,
        spray_time=0.65,
        drops=20,
        swing=math.radians(15),
        wild=math.radians(9),
        tilt=math.radians(8),
        drop_fall=520,
        glue_time=2.5,
        glue_walk=0.35,
        glue_jump=0.6,
        glue_attack=0.8,
        cooldown=7.0,
    ),
    roll=Roll(               # surfs on a wave
        speed=520,
        roll_time=0.45,
        cooldown=2.2,
        low=0.15,
    ),
    water=Water(
        lift_speed=260,
        lift=2600,
        tank_time=0.9,
        fill_time=1.2,
        wave_damage=9,
        wave_stun=0.25,
        wave_push=572,
        wave_shove=495,
        wave_blocked=0.30,
        surge_time=0.7,
        surge_damage=2.0,
        surge_long=1.4,
        surge_speed=1.3,
        surge_reach=26,
        loose=Attack(
            damage=9,
            reach=300,           # after he got off, more with a big wave
            knockback=572,       # see throw
            stun_time=0.25,
            windup_time=0,
            hit_time=0,
            recover_time=0,
            bullet_speed=560,
            bullet_size=22,
            charge_damage=2.0,
            charge_wide=20,
            charge_far=160,
        ),
        trap_least=0.3,
        trap_time=1.5,
        trap_wait=0.8,
    ),
)

OLD = Spec(
    name="Old bot",
    width=50,
    height=94,
    health=120,

    walk_speed=190,
    jump_power=660,
    spin_speed=6.0,
    double_jump=0,
    jet_fall_speed=0,
    charge_walk=0.5,
    muzzle=(68, -66),

    shoots_through=True,     # his magic flies through platforms
    turns=True,

    stab=Attack(             # summons three small shots
        damage=3,
        reach=230,
        knockback=110,
        stun_time=0.10,
        windup_time=0.16,
        hit_time=0.04,
        recover_time=0.60,
        bullet_speed=480,
        bullet_size=6,
        shots=3,
        hover_time=0.35,
        hover_gap=0.12,
        whack=Attack(        # with his staff
            damage=6,
            reach=100,
            knockback=240,
            stun_time=0.15,
            windup_time=0.0,
            hit_time=0.0,
            recover_time=0.0,
        ),
    ),
    heavy=Attack(            # a magic ball that follows the enemy
        damage=10,
        reach=380,
        knockback=300,
        stun_time=0.24,
        windup_time=0.42,
        hit_time=0.04,
        recover_time=0.50,
        bullet_speed=380,
        bullet_size=9,
        homing=0.9,
        homing_full=0.3,
        homing_end=1.2,
        loop=4.0,
        charge_time=0.7,
        charge_damage=2.0,         # 20 with a full charge
        charge_wide=11,            # the ball gets this much bigger
        charge_far=1140,           # and lasts 4 seconds instead of 1
    ),
    special=Thorns(
        damage=3,
        last_damage=6,
        reach=165,
        guard_reach=95,
        ready_time=0.30,
        lashes=4,
        lash_every=0.36,
        last_stun=0.45,
        pull=170,
        knockback=720,
        cooldown=7.5,
    ),
    roll=Roll(               # curls up and rolls like a boulder until he presses down again
        speed=470,
        roll_time=1.0,
        cooldown=3.0,         # from the moment he stands up again
        boulder=Boulder(
            damage=15,
            speed_up=900,
            least_speed=200,
            trip_time=0.45,
            hit_wait=1.2,        # time to get up and jump or block
            bounce=0.7,
            burst_reach=140,
            burst_guard=0.25,
            burst_knockback=560,
            burst_stun=0.2,
        ),
    ),
)

SPRING = Spec(
    name="Boxer bot",
    width=42,
    height=100,
    health=110,

    walk_speed=240,          # slow, but nobody jumps as high as he does with a full charge
    jump_power=720,
    leap=Leap(
        power=1120,
        charge_time=0.75,
        far=260,
    ),
    spin_speed=7.0,
    double_jump=0,
    jet_fall_speed=0,
    charge_walk=0.5,

    stab=Attack(             # one steel ball after the other
        damage=7,
        reach=80,
        knockback=200,
        stun_time=0.14,
        windup_time=0.06,
        hit_time=0.05,
        recover_time=0.09,
    ),
    air_stab=Attack(         # spins around with both arms stretched out
        damage=12,
        reach=70,
        knockback=320,
        stun_time=0.20,
        windup_time=0.13,
        hit_time=0.26,
        recover_time=0.16,
    ),
    heavy=Attack(            # the ball shoots out on its spring, his hardest hit
        damage=18,
        reach=130,
        knockback=500,
        stun_time=0.30,
        windup_time=0.20,
        hit_time=0.08,
        recover_time=0.37,       # it takes a while to pull the ball back in
        charge_time=0.40,
        charge_damage=30 / 18,   # 30 with a full charge
        charge_far=60,
    ),
    stomp=Stomp(
        damage=16,
        bury_time=1.5,
        bury_wait=2.0,
        trip_time=0.45,
        wave_damage=10,
        wave_high=20,
        wave_high_at=320,
        wave_edge=0.5,
        wave_reach=110,
        wave_grow=0.55,          # 230 to each side after a jump with a full charge
        wave_knockback=380,
        wave_stun=0.22,
        ready_time=0.10,
        speed=1500,
        stuck_time=0.35,
        bounce=430,
    ),
    # A quick, ducked boxer's step, once per jump also in the air. Nothing can hit him meanwhile.
    # It also breaks off charging his heavy attack.
    roll=Roll(
        speed=720,
        roll_time=0.20,
        cooldown=0.9,
    ),
    special=Flurry(
        damage=2,
        last_damage=8,
        reach=100,
        flame_reach=320,
        flame_time=0.25,
        storm_gap=125,           # the lance is not that long
        storm_brake=4.0,
        sink=12,
        ready_time=0.35,
        punches=12,
        punch_every=0.075,
        stun_time=0.16,
        last_stun=0.30,
        push=50,
        knockback=620,
        cool_time=0.35,
        cooldown=8.0,
    ),
)

OVEN = Spec(                 # new: he has no brain yet
    name="Oven bot",
    width=44,
    height=98,
    health=110,

    walk_speed=215,
    jump_power=680,
    spin_speed=7.0,
    double_jump=0,
    jet_fall_speed=0,

    stab=Attack(             # a quick hit with his bowl, sparks fly out of it to all sides
        damage=10,
        reach=60,
        knockback=260,
        stun_time=0.15,
        windup_time=0.13,
        hit_time=0.07,
        recover_time=0.18,
    ),
    heavy=Attack(            # throws a lump of coal, see lob
        damage=0,
        reach=0,
        knockback=0,
        stun_time=0,
        windup_time=0.05,
        hit_time=0.05,
        recover_time=0.10,
        charge_time=0.45,
    ),
    sparks=125,
    sparks_cooldown=3.0,
    lob=Lob(
        damage=16,
        own_damage=4,
        reach=105,
        wear=0.5,
        push=720,
        ride=880,
        shove=480,
        rides=2,
        stun_time=0.25,
        near=(30, 0),
        far=(570, 1010),
        size=8,
        cooldown=0.8,
        fuse=0.35,
        arm=0.5,
    ),
    roll=Roll(               # slides on oil, and can hit, charge and throw on the way
        speed=560,
        roll_time=0.42,
        cooldown=2.0,
        low=0.2,
        attacks=True,
    ),
    slick=Slick(
        longest=300,
        stay_time=3.0,
        burn_time=1.6,
        most=3,
        spread=700,
        damage=3,
        every=0.3,
        high=30,
    ),
    special=Gust(
        ready_time=0.20,
        blow_time=1.3,
        least_time=0.35,
        walk=0.5,
        cooldown=5.0,
        reach=250,
        flame=1.1,
        longest=275,
        leap=60,
        wide=(16, 46),
        wind=3200,
        fast=330,
        oily_time=4.0,
        burn_time=2.4,
        burn_damage=2,
        burn_every=0.4,
        coal_more=1.35,
    ),
)

ROBOTS = (HAMMER, BLADE, GUNNER, RINGER, NINJA, KNIGHT, SQUID, OLD, SPRING, OVEN)
# Who can fight whom, as numbers in ROBOTS.
PAIRS = ((0, 1), (0, 2), (1, 2), (0, 3), (1, 3), (2, 3),
         (0, 4), (1, 4), (2, 4), (3, 4),
         (0, 5), (1, 5), (2, 5), (3, 5), (4, 5),
         (0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (5, 6),
         (0, 7), (1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (6, 7),
         (0, 8), (1, 8), (2, 8), (3, 8), (4, 8), (5, 8), (6, 8), (7, 8),
         (0, 9), (1, 9), (2, 9), (3, 9), (4, 9), (5, 9), (6, 9), (7, 9), (8, 9))
LEARNING = 1 + max(max(pair) for pair in PAIRS)    # a robot after these does not train yet


@dataclass
class Action:
    """What a robot wants to do in one step."""
    move: int = 0      # -1 left, 0 stay, 1 right
    jump: bool = False
    down: bool = False # duck; twice, or with jump: drop through a platform; ninja: teleport;
                       # knight: hold to spin the wheel
    stab: bool = False
    heavy: bool = False    # hold to charge, let go to hit
    block: bool = False
    spin: int = 0      # -1 counterclockwise, 0 none, 1 clockwise; only in the air
    special: bool = False  # hook, slide, flash, updraft, cloud, whirl, ink, thorns, flurry or gust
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
        self.attack = spec.heavy or spec.stab   # the current or latest attack
        self.attack_time = None    # seconds since the attack began
        self.attack_landed = False
        self.whacked = False       # the whack of this attack has already hit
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
        self.heavy_held = False
        self.buried = 0.0          # seconds he is still stuck in the ground
        self.bury_wait = 0.0       # seconds until that can happen to him again
        self.can_stomp = True      # once per jump, or he could stomp on somebody forever
        self.stomp_asked = 0.0     # he stomps as soon as he can, if that is within this time
        self.down_again = 0.0      # time left to press down a second time
        self.jumping = False       # rising from its own jump, not from a hit
        self.jets_on = False
        self.can_double_jump = spec.double_jump > 0 or spec.fly is not None    # or fly
        self.fly = 0.0             # seconds of steam left while flying
        self.steam = 0.0           # seconds of steam used up in this steam mode
        self.flip = 0.0            # how far a double jump flip still has to turn
        self.flip_time = 0.0       # and how many seconds it still takes
        # hook: "aim", "out", "pull", "back"; or "coil", "slide"; flash: "glow", "flash"
        # updraft: "crouch", "rise"; cloud: "brew", "mist"
        # whirl: "wind", "whirl"; and the wheel's fall from the ceiling: "tip", "plunge", "stuck"
        # ink: "gulp", "spray"; thorns: "sprout", "thorns"
        # stomp: "hang", "drop", "squash"; flurry: "heat", "beat", "cool"
        # "wedge": the lance sticks in the wall that he pushed somebody into
        self.special = None
        self.carrying = False      # the enemy is in her tornado
        self.rising = 0.0          # speed at which a tornado carries it right now
        self.special_time = 0.0    # seconds since this stage began
        self.special_wait = 0.0    # seconds until it can be used again
        self.hook_x = self.hook_y = 0.0    # the hook, or a point a slide is heading to
        self.special_way = (0.0, 0.0)      # direction of the hook or slide
        self.burned = False        # the flash has hurt somebody
        self.passing = False       # sliding through a tripped enemy, or the flash has worked
        self.stone = 0.0           # seconds it still stays stunned by a flash
        self.dive_hold = 0.0       # how long he has been turning the lance
        self.dive = math.pi / 2    # where the knight drills: 0 is right, pi / 2 down, pi left
        self.roll = 0.0            # seconds left of a roll; for a rush see there
        self.roll_way = 1          # 1 right, -1 left, 0 up or down
        self.roll_down = False
        self.has_lifted = False    # the enemy, during this pirouette
        self.inside = False        # went into the enemy with it and is not out yet
        self.roll_from = 0.0       # she never gets lower than this during a pirouette
        self.roll_wait = 0.0       # seconds until the next roll
        self.can_air_roll = not isinstance(spec.roll, Rush)
        self.sais = []             # the ones he has thrown, the newest one last
        self.pressed = ()          # the buttons that are down right now
        self.asked = None          # the last one he pressed during a teleport or a boxer's step
        self.marked = 0.0          # seconds that a sai's mark stays on him
        self.bleeding = 0.0        # seconds until a cut stops bleeding
        self.tank = 1.0            # water left to rise with
        self.surge = None          # 0 to 1 while he gathers water for a wave, or squeezes his spring
        self.turned = 0.0          # above 0 shortly after he turned around behind his shield
        self.back_step = False     # stepped back out of a block, and still holds that arrow
        self.spin_held = 0         # on the ground a new press makes him step, brains use that
        self.stand = False         # up has ended the squeezing, until both keys are let go
        self.leap = 0.0            # how fast he flies sideways during a charged jump
        self.wave = 0.0            # how big the wave is that he surfs on, 0 to 1
        self.glue = 0.0            # seconds that ink still sticks to him
        self.bubble = 0.0          # seconds that he is still stuck in a bubble
        self.roll_done = False     # stopped rolling with down, and has not let go of it yet
        self.bowl_wait = 0.0       # seconds until his boulder can hurt somebody again
        self.burst = 0.0           # seconds his shock wave still goes on
        self.burst_at = None       # its middle, until it has hit the enemy
        self.hurl = 0.0            # seconds he is still being thrown out of a shock wave
        self.hurl_to = 0.0         # and to where
        self.bubble_wait = 0.0     # seconds until a bubble can trap him again
        self.hand = 0              # which hand stabs, 0 is the front one
        self.teleport_wait = 0.0   # seconds until the next teleport
        self.teleport = 0.0        # seconds left of the one he is in
        self.climb = 0             # the wall he holds on to: -1 left, 1 right, 0 none
        self.grip_left = spec.climb.grip_time if spec.climb else 0.0
        self.cloud = None          # his cloud of poison, while there is one
        self.coal = None           # the lump of coal he has thrown, until it blows up
        self.oil = []              # his trails of oil on the ground
        self.drips = []            # drops that still fall: x, y, speed down, from which slide, speed sideways, burning
        self.slides = 0            # how often he has slid or blown
        self.blow = 0              # which of these was his latest blow
        self.knocked = False       # this attack has already hit the coal
        self.oily = 0.0            # seconds until the oil on him is gone
        self.burning = 0.0         # seconds that he still burns
        self.burn_wait = 0.0       # until it hurts again
        self.blowing = False       # special is still down
        self.torch = False         # the wind he blows burns
        self.scorch = 0.0          # seconds until his fire can burn the enemy again
        self.blown = 0             # explosions he has ridden on since he left the ground
        self.leak = 0.0            # seconds that oil still drips off him after that jump
        self.swift = False         # has jumped out of a slide and keeps its speed
        self.spark_wait = 0.0      # seconds until his stab has sparks again
        self.sparking = False      # this stab has them
        self.coal_wait = 0.0       # seconds until he can throw again
        self.coal_held = False     # heavy is still down from that, so it does not charge yet
        self.rev = 0.0             # how fast the wheel spins on the spot, 0 to 1
        self.ride = 0.0            # speed of a ride on the wheel, which is also his breath
        # Where he rides: 0 ground, 1 the wall ahead, 2 ceiling, 3 the other wall. Numbers in
        # between are the corners, where he turns.
        self.track = 0.0
        self.ride_wait = 0.0       # seconds until the wheel can spin again
        self.grinds = False        # pushing against a block
        self.ride_hit = False      # the lance has met the enemy on this ride
        self.braking = 0.0         # how long the other direction is held during a ride
        self.skewer = False        # and carries him now
        self.whirl_hits = 0        # parts of the whirl that are over for hitting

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
    def bowling(self):
        """Rolling like a boulder."""
        return self.roll > 0 and isinstance(self.spec.roll, Roll) and self.spec.roll.boulder is not None

    @property
    def unstoppable(self):
        """The ninja bot turns into a cloud, a whirl, thorns, the slam from above or the
        flurry: only the hook and turning to stone stop them, and nothing at all stops a whirl or thorns."""
        return self.special in ("brew", "wind", "whirl", "sprout", "thorns", "hang", "drop", "beat")

    @property
    def roll_length(self):
        """How long this roll takes. A pirouette upwards is shorter than the others."""
        s = self.spec.roll
        up = isinstance(s, Roll) and s.up_time and self.roll_way == 0 and not self.roll_down
        return s.up_time if up else s.roll_time

    @property
    def untouchable(self):
        """Nothing hits a cloud, or the boxer bot during his boxer's step."""
        return self.special == "mist" or self.roll > 0 and self.spec.leap is not None

    @property
    def drilling(self):
        """Hits only hurt the knight here, too. Only a block, the shield of a flip, the
        hook or the flash of the gun bot stop him."""
        return self.special in ("tip", "plunge")

    @property
    def hooking(self):
        """From the aiming to the end of the pull."""
        return self.special in ("aim", "out", "pull")

    @property
    def lasting(self):
        """A hook, spraying ink or the wind full of oil goes on even while he is knocked over or held. Only what
        stops everything ends it."""
        return self.hooking or self.gusting or self.special in ("gulp", "spray")

    @property
    def unbreakable(self):
        """Not even the hook or turning to stone stops a whirl or the vines."""
        return self.special in ("wind", "whirl", "sprout", "thorns")

    @property
    def firm(self):
        """The strongest kind of attack that does not stop him right now, it only hurts."""
        if self.steaming or self.unbreakable:
            return BREAK
        if self.unstoppable or self.ride or self.drilling:
            return HOLD
        if self.lasting or self.attack.armor and self.attack_time is not None:
            return HIT
        return SNEAK

    @property
    def heavy(self):
        """Pushes do not throw him away, they only slow him down."""
        return self.steaming or self.ride > 0 or self.drilling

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
    def weaving(self):
        """The vines grow or lash: he can attack meanwhile."""
        return self.special in ("sprout", "thorns")

    @property
    def armed(self):
        """How many sais he still holds."""
        return self.spec.throw.count - len(self.sais) if self.spec.throw else 0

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
        if self.untouchable:                   # nowhere, he is a cloud or steps aside
            return [(-9999.0, -9999.0)] * 4
        w, h = self.spec.width / 2, self.height
        return self._box(-w, -h, w, 0)

    @property
    def lobbing(self):
        """Throwing a lump of coal, which only hits once it blows up."""
        return self.spec.lob is not None and self.attack_time is not None and self.attack is self.spec.heavy

    @property
    def gusting(self):
        """The oven bot blows, or takes a breath for it."""
        return self.special in ("inhale", "blow")

    @property
    def cutting(self):
        """The ninja bot's attack on a marked enemy."""
        return self.spec.throw is not None and self.attack is self.spec.throw.cut

    def whack_box(self):
        return self._box(0, -88, self.spec.width / 2 + self.attack.whack.reach, -30)

    def hitbox(self):
        """The four corners of the area the attack covers."""
        w, h = self.spec.width / 2, self.spec.height
        if self.attack is self.spec.air_stab:      # to both sides
            return self._box(-w - self.attack.reach, -88, w + self.attack.reach, -36)
        if self.attack is self.spec.stab or self.cutting:          # a poke at head level, over ducking robots
            reach = self.attack.reach
            if self.spec.wheel:                    # as low as he holds the lance
                return self._box(0, -58, w + reach, -22)
            if self.spec.stomp:                    # as high as the ball flies
                return self._box(0, -78, w + reach, -54)
            if self.spec.throw:                    # lower, he bends forward; and only fists are left
                reach -= 0 if self.armed else 26
                return self._box(0, -h * 0.80, w + reach, -h * 0.45)
            return self._box(0, -h * 0.95, w + reach, -h * 0.63)
        if self.spec.stomp:                        # the ball, and it gets bigger
            wide, far = 15 + 9 * self.attack_charge, self.attack.charge_far * self.attack_charge
            return self._box(0, -62 - wide, w + self.attack.reach + far, -62 + wide)
        wide = self.attack.charge_wide * self.attack_charge
        return self._box(0, -h - wide, w + self.attack.reach + self.attack.charge_far * self.attack_charge,
                         -10 + 0.6 * wide)

    def lance_box(self):
        """The four corners of the lance while he rides or plunges."""
        wide = self.spec.wheel.dive_wide if self.special == "plunge" else 0
        return self._box(8, -56 - wide, 74 + wide / 2, -22 + wide)

    def ride_way(self):
        """The direction he rides in, along the ground, a wall or the ceiling."""
        return math.cos(self.angle) * self.facing, math.sin(self.angle) * self.facing

    @property
    def flame_far(self):
        """How far his flames reach right now, from the edge of his body."""
        s = self.spec.special
        return s.reach + (s.flame_reach - s.reach) * min(1, self.special_time / s.flame_time)

    def flame_box(self, reach):
        """The four corners of where the punches or their flames hit. Ducking does not help."""
        return self._box(0, -84, self.spec.width / 2 + reach, -34)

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
        self.left = self.attack.reach + self.attack.charge_far * self.charge    # how far it can still fly
        self.wait = 0.0            # seconds it still hovers
        self.over = 0              # turning around over the top: 1 or -1, which way
        self.followed = 0.0        # seconds that it has followed the enemy, without that curve
        self.loop = None           # the same for the tight curve after a throw away from the enemy
        self.pace = 1.0            # speed compared to normal, only drops of ink change it

    @property
    def half(self):
        """Half its height, which can grow on the way."""
        s = self.attack
        return (s.bullet_size + s.bullet_growth * min(1, 1 - self.left / s.reach)
                + s.charge_wide * self.charge)

    @property
    def bubble(self):
        """Is it a bubble of the squid bot? They are slow and round, and attacks don't stop them."""
        return self.owner.spec.water is not None and self.attack is self.owner.spec.heavy

    def box(self):
        """Its four corners. Longer than one step, so it never skips anybody."""
        (c, s), half = self.way, self.half
        back, front = (-half, half) if self.bubble else (-20, 4)
        return [(self.x + x * c - y * s, self.y + x * s + y * c)
                for x, y in ((back, -half), (front, -half), (front, half), (back, half))]


class Sai:
    """A thrown sai. It goes through the enemy and sticks in walls, platforms and the ground."""

    def __init__(self, owner):
        s, self.charge = owner.spec.throw, owner.attack_charge
        self.attack = owner.spec.heavy
        self.way = owner.shot_way()
        self.x, self.y = owner.muzzle()
        speed = s.speed + s.charge_speed * self.charge
        self.vx, self.vy = self.way[0] * speed, self.way[1] * speed
        self.left = self.attack.reach + s.charge_reach * self.charge     # until it drops
        self.has_hit = False       # every throw hits only once
        self.bounced = False       # off a block
        self.stuck = None          # "wall", "ground" or "ceiling" once it sticks somewhere
        self.age = 0.0             # seconds since then

    def box(self):
        """Its four corners. Longer than one step, so it never skips anybody."""
        c, s = self.way
        return [(self.x + x * c - y * s, self.y + x * s + y * c)
                for x, y in ((-24, -5), (8, -5), (8, 5), (-24, 5))]

    def bounce(self):
        """Off a block or the knight's whirl. It drops in front of him."""
        self.has_hit = self.bounced = True
        self.vx, self.vy, self.left = -self.vx * 0.35, -300.0, 0.0

    def move(self):
        if self.stuck:
            self.age += DT
            return
        if self.left <= 0:                           # out of power: it drops
            self.vx = approach(self.vx, 0, (900 if self.bounced else 5000) * DT)
            self.vy += GRAVITY * DT
        speed = math.hypot(self.vx, self.vy) or 1.0
        self.way = self.vx / speed, self.vy / speed
        self.left -= speed * DT
        old_y = self.y
        self.x += self.vx * DT
        self.y += self.vy * DT
        if not 0 < self.x < WIDTH:
            self.x, self.stuck = min(max(self.x, 0.0), float(WIDTH)), "wall"
        elif self.y >= FLOOR:
            self.y, self.stuck = float(FLOOR), "ground"
        elif self.y <= 0:
            self.y, self.stuck = 0.0, "ceiling"
        else:
            for left, right, y in PLATFORMS:
                if left < self.x < right and min(old_y, self.y) < y + 14 and max(old_y, self.y) > y:
                    above = old_y <= y
                    self.y, self.stuck = float(y if above else y + 14), "ground" if above else "ceiling"


class Coal:
    """A lump of coal that the oven bot has thrown."""

    def __init__(self, owner):
        s, full = owner.spec.lob, owner.attack_charge
        self.x, self.y = owner.place([(34, -58)])[0]
        self.x = min(max(self.x, s.size), WIDTH - s.size)          # not behind the wall
        self.vx = owner.facing * (s.near[0] + (s.far[0] - s.near[0]) * full)
        self.vy = -float(s.near[1] + (s.far[1] - s.near[1]) * full)
        self.size, self.lies, self.lit = s.size, False, False      # lit: it blows up now
        self.age = 0.0             # seconds since the throw
        self.arm = s.arm
        self.oily = False          # covered in oil it blows up bigger
        self.fuse = None           # seconds until it blows up, after sparks have hit it

    def move(self):
        self.age += DT
        if self.fuse is not None:
            self.fuse -= DT
            self.lit = self.lit or self.fuse <= 0
        if self.lies:                                # rolls until it stops
            self.vx = approach(self.vx, 0, 700 * DT)
        else:
            self.vy += GRAVITY * DT
            self.y += self.vy * DT
        self.x += self.vx * DT
        if not self.size <= self.x <= WIDTH - self.size:           # bounces off the wall
            self.x, self.vx = min(max(self.x, self.size), WIDTH - self.size), -0.65 * self.vx
        if self.y < self.size:                       # and off the ceiling
            self.y, self.vy = float(self.size), 0.65 * abs(self.vy)
        if self.y >= FLOOR - self.size and not self.lies:
            self.y, self.vx, self.vy, self.lies = float(FLOOR - self.size), 0.2 * self.vx, 0.0, True

    @property
    def ready(self):
        return self.age > self.arm - DT / 2

    def box(self):
        return self.x - self.size, self.y - self.size, self.x + self.size, self.y + self.size

    def fly(self, vx, vy):
        """Something has hit it."""
        self.vx, self.vy, self.lies = float(vx), float(vy), False

    def bounce(self, r):
        """It does not go through this robot. Whoever walks into it pushes it along."""
        x1, y1, x2, y2 = r.body()
        x1, y1, x2, y2 = x1 - self.size, y1 - self.size, x2 + self.size, y2
        if not (x1 < self.x < x2 and y1 < self.y < y2):
            return
        way = 1 if self.x > (x1 + x2) / 2 else -1
        side = x2 - self.x if way > 0 else self.x - x1
        if self.y - y1 < side and self.vy >= 0 and not self.lies:  # it falls on his head and off again
            self.y, self.vy = y1, -0.35 * self.vy - 60
            self.vx = 0.4 * self.vx + 90 * way
            return
        self.x = x2 if way > 0 else x1
        away = (self.vx - r.vx) * way                # how fast it gets away from him, below 0 it comes closer
        if away < 0:
            self.vx = r.vx - 0.35 * away * way


class Oil:
    """One trail of oil on the ground."""

    def __init__(self, x, y, spec, slide=0):
        self.x1 = self.x2 = x
        self.y, self.left = y, spec.stay_time
        self.fire = None           # from where to where it burns
        self.slide = slide         # from which slide it is, more oil from that one makes it longer

    def light(self, x, spec):
        if self.fire is None:
            x = min(max(x, self.x1), self.x2)
            self.fire, self.left = (x, x), spec.burn_time


class Poison:
    """The cloud itself."""

    def __init__(self, x, y, spec):
        self.x, self.y, self.spec = x, y, spec
        self.left = spec.stay_time
        self.hurting = 0.0         # damage since the last number on the screen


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
            elif me.special in ("brew", "mist"):
                self._brew(me)
            elif me.special in ("gulp", "spray"):
                self._spit(me)
            elif me.special in ("sprout", "thorns"):
                self._grow(me, other)
            elif me.special in ("wind", "whirl"):
                self._whirl(me, other)
            elif me.special in ("tip", "plunge", "stuck", "wedge"):
                self._plunge(me, other)
            elif me.special in ("hang", "drop", "squash"):
                self._stomp(me, other)
            elif me.special in ("heat", "beat", "cool"):
                self._flurry(me, other)
            elif me.special in ("inhale", "blow"):
                self._gust(me, other)
            elif me.special:
                self._hook(me, other)
            if me.roll and not me.has_lifted and me.spec.roll.low is False:
                self._float(me, other)
            if me.roll and me.spec.water and not me.has_lifted:
                self._wave(me, other)
            if me.burst and me.burst_at:
                self._wave_off(me, other)
            if me.bowling:
                self._bowl(me, other)
        for robot in self.robots:
            self._move(robot)
        for me, other in ((a, b), (b, a)):
            if me.ride or me.skewer or me.special == "plunge":
                self._joust(me, other)
        self._separate()

        # Find both hits before applying them, so neither robot goes first.
        hits = [(me, other) for me, other in ((a, b), (b, a))
                if me.attack_phase == "active" and not me.attack_landed and not me.lobbing
                and not me.attack.bullet_speed and boxes_touch(me.hitbox(), other.hurtbox())]
        whacks = [(me, other) for me, other in ((a, b), (b, a))
                  if me.attack_phase == "active" and me.attack.whack and not me.whacked
                  and boxes_touch(me.whack_box(), other.hurtbox())]
        trips = [(me, other) for me, other in ((a, b), (b, a))
                 if me.special == "slide" and not me.passing
                 and boxes_touch(me.slide_box(), other.hurtbox())]
        for me, other in hits:
            self._hit(me, other)
        for me, other in whacks:
            me.whacked = True
            self._hit(me, other, whack=me.attack.whack)
        for me, other in trips:
            self._trip(me, other)
        self._shoot()
        for me, other in ((a, b), (b, a)):
            if me.sais:
                self._fly_sais(me, other)
            if me.cloud:
                self._poison(me, other)
            if me.spec.lob:
                self._lob(me, other)
            if me.spec.slick:
                self._slick(me, other)
        for robot in self.robots:
            self._spikes(robot)
        for me, other in ((a, b), (b, a)):
            if me.bleeding:
                self._bleed(me, other.spec.throw)
        self._check_winner()

    def _event(self, kind, x, y, robot, damage=0.0):
        self.events.append((kind, x, y, self.robots.index(robot), damage))

    def _control(self, me, action):
        s = me.spec
        if s.throw or s.leap:
            action = self._remember(me, action)
        me.glue = max(0.0, me.glue - DT)
        me.bubble = max(0.0, me.bubble - DT)
        me.bury_wait = max(0.0, me.bury_wait - DT)
        if me.buried:
            self._stuck(me)
        me.bowl_wait = max(0.0, me.bowl_wait - DT)
        me.burst = max(0.0, me.burst - DT)
        if not me.bubble:                            # it counts from when he is free again
            me.bubble_wait = max(0.0, me.bubble_wait - DT)
        if me.glue:                                  # his feet stick to the ground
            action = replace(action, dash=0, down=action.down and not s.wheel,
                             special=action.special and not isinstance(s.special, Slide))
        if s.leap:
            heavy = action.heavy                     # the real key, also while the spring is squeezed
            jump = action.jump
            slip = jump and not me.jump_held         # up is no jump, but a step on the spot
            action = replace(self._only_squeeze(me, action), jump=False)
        if me.rev:                                   # nothing he presses wastes the spinning
            action = Action(move=action.move, down=action.down, jump=action.jump, block=action.block)
        elif (s.wheel and action.down and not me.down_held and me.on_ground and me.y == FLOOR
                and me.ride_wait == 0 and not me.ride and me.special is None
                and me.attack_time is None and me.charge is None):
            action = Action(move=action.move, down=True, block=action.block)    # this comes first
        me.stun = max(0.0, me.stun - DT)
        me.spike_timer = max(0.0, me.spike_timer - DT)
        me.drop_timer = max(0.0, me.drop_timer - DT)
        me.down_timer = max(0.0, me.down_timer - DT)
        if not (me.special and isinstance(s.special, Gust)):         # the wind's only counts once it is over
            me.special_wait = max(0.0, me.special_wait - DT)
        me.coal_wait = max(0.0, me.coal_wait - DT)
        me.spark_wait = max(0.0, me.spark_wait - DT)
        me.blowing = action.special
        me.hit_lately = max(0.0, me.hit_lately - DT)
        me.special_time += DT
        me.roll_wait = max(0.0, me.roll_wait - DT)
        me.stone = max(0.0, me.stone - DT)
        me.marked = max(0.0, me.marked - DT)
        me.teleport_wait = max(0.0, me.teleport_wait - DT)
        me.ride_wait = max(0.0, me.ride_wait - DT)
        if me.bowling:
            me.roll_wait = s.roll.cooldown           # counts from the end
        if me.steaming:                              # on the ground and in the air it is the same steam
            me.roll_wait = s.roll.cooldown           # counts from the end
            if me.fly or me.roll >= s.roll.windup_time:
                me.steam += DT
            left = s.roll.steam_time - me.steam
            if left < DT / 2:
                me.roll = me.fly = 0.0
            elif me.fly:
                me.fly = left if action.jump else 0.0
        elif isinstance(s.roll, Rush):
            me.steam = 0.0
            if me.roll_wait:
                me.can_double_jump = False

        if me.attack_time is not None:
            me.attack_time += DT * me.attack_pace * self._glue_attack(me)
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
        if s.slick and abs(action.dash) == 1:        # twice left or right works, too
            roll_way = action.dash
        if s.leap:       # twice left or right, or up. Or a new turn: on the ground, or with down in the air
            turn = action.spin if action.spin != me.spin_held and (me.on_ground or action.down) else 0
            roll_way = action.dash if abs(action.dash) == 1 else turn or 2 * slip
            me.spin_held = action.spin
        wants_roll = s.roll is not None and roll_way != 0 and not me.glue
        busy = (me.attack_time is not None and not s.aims
                and not (s.turns and me.attack is s.stab)
                or me.special is not None and not s.turns)
        me.turned = max(0.0, me.turned - DT)
        me.back_step = me.back_step and action.block and action.move == me.roll_way
        blocked = me.blocking
        if (can_act and action.move and not busy and not me.roll and not me.ride and not me.teleport
                and not me.back_step
                and not wants_roll and not (me.blocking and s.block_walk and not me.rev)):   # shield stays in front
            if blocked and me.facing != action.move:
                me.turned = DOUBLE_PRESS + 2 * DT
            me.facing = action.move
        me.blocking = (action.block and can_act and me.on_ground
                       and me.attack_time is None
                       and me.special is None and not me.roll and (not me.ride or s.wheel) and not me.teleport
                       and not me.guard_broken
                       and not (s.leap and wants_roll and me.roll_wait == 0 and me.charge is None))   # steps out of it
        if me.blocking:
            me.guard = max(0.0, me.guard - GUARD_USE * DT)
            me.guard_broken = me.guard == 0
        else:
            me.guard = min(1.0, me.guard + 0.30 * DT)
            if me.guard >= 0.4:
                me.guard_broken = False

        spin = 0 if me.flip or me.on_ground or not can_act else action.spin * s.spin_speed
        me.spin = approach(me.spin, spin, SPIN_GRIP * DT)

        new_jump = action.jump and not me.jump_held
        me.jump_held = jump if s.leap else action.jump
        new_down = action.down and not me.down_held
        me.down_held = action.down
        me.stomp_asked = max(0.0, me.stomp_asked - DT)
        me.can_stomp = me.can_stomp or me.on_ground
        if action.heavy and not me.heavy_held and not me.on_ground:
            me.stomp_asked = DOUBLE_PRESS
        new_heavy = action.heavy and not me.heavy_held
        me.coal_held = me.coal_held and action.heavy
        me.heavy_held = heavy if s.leap else action.heavy      # holding it from before is no new press
        down_twice = new_down and me.down_again > 0
        me.down_again = DOUBLE_PRESS if new_down else max(0.0, me.down_again - DT)
        if not can_act:
            me.charge = me.surge = None
            me.duck = approach(me.duck, 0, DT / DUCK_TIME)
            me.vx = approach(me.vx, 0, 900 * DT)
            me.climb = 0
            me.rev = 0.0
            return

        if me.coal and me.coal.ready and new_heavy:                 # also while he blocks
            me.coal.lit = me.coal_held = True
        if me.teleport:
            self._teleport(me)
            return
        if s.wheel and self._wheel(me, action, new_jump, new_down, down_twice):
            return
        if (down_twice and me.sais and me.teleport_wait == 0 and not me.glue and me.special is None
                and not me.blocking and (me.attack_time is None or me.attack is s.stab or me.cutting
                                         or me.attack_phase == "recover")):      # right after a throw
            me.teleport = s.throw.teleport_time + s.throw.teleport_lag    # a hit stops him
            me.attack_time = me.charge = None
            me.jumping = False
            self._teleport(me)
            return
        if s.climb and me.special != "mist":
            self._climb(me, action)
        if s.water and self._gather(me, roll_way if wants_roll else 0):
            return
        me.roll_done = me.roll_done and action.down
        if me.bowling:
            self._tumble(me, action, new_jump, new_down)
            return
        if (wants_roll and not s.water and not me.roll_done and me.roll_wait == 0 and not me.roll and not me.blocking
                and (me.attack_time is None or s.roll.attacks) and me.special is None
                and (me.charge is None or isinstance(s.roll, Rush) or s.roll.attacks or s.leap)
                and (roll_way == 2 or not new_jump) and (me.on_ground or me.can_air_roll)):
            if s.leap:
                me.charge = me.surge = None          # what he has charged is gone
            if s.leap and blocked and roll_way != 2:                   # he steps back, his shield still points at the enemy
                if me.turned and me.facing == roll_way:
                    me.facing = -roll_way            # the first press of the two had turned him around
                me.back_step = me.facing != roll_way
            self._start_roll(me, 0 if roll_way > 1 else roll_way, roll_way == 3)
            if me.bowling:
                me.passing = False
                self._burst(me, self._other(me))
                return
        if (s.slick and me.roll and new_jump and me.on_ground and not me.glue
                and (me.attack_time is None or me.attack is s.stab or me.lobbing)):
            me.vy, me.vx = -float(s.jump_power), float(me.roll_way * s.roll.speed)     # out of the slide, just as fast
            me.roll, me.leak = 0.0, me.roll
            me.jumping, me.swift, me.on_ground = True, True, False
            new_jump = False
        dancing = me.roll > 0 and s.roll.attacks
        if me.rushing and action.move != me.roll_way:
            me.roll = 0.0                            # let go: he brakes hard
        rushing = me.rushing
        if rushing:
            ready = me.roll >= s.roll.windup_time
            me.roll = min(s.roll.windup_time, me.roll + DT)
            me.duck = approach(me.duck, 0, DT / DUCK_TIME)
            stuck = self._glue_walk(me)
            me.vx = approach(me.vx, me.roll_way * s.roll.speed * ready * stuck,
                             (s.roll.speed_up if ready else 1200) * DT)
        elif me.roll and s.water and action.move == -me.roll_way:
            self._get_off(me)
        elif me.roll:
            if s.roll.spray:
                self._spray(me)
            me.roll = max(0.0, me.roll - DT)
            me.duck = approach(me.duck, s.roll.low, DT / DUCK_TIME)
            me.vx = me.roll_way * s.roll.speed * (1 if me.roll else 0.5)
            if s.leap and not me.roll:               # after the step the shield is up again at once
                me.blocking = action.block and me.on_ground and not me.guard_broken
            if s.water:
                me.vx *= 1 + (s.water.surge_speed - 1) * me.wave
                if action.jump and me.on_ground and me.tank > 0:     # rides the wave up into the air
                    me.vy = -s.jump_power
                    me.jumping = True
                    me.on_ground = False
            if me.roll_way == 0 and not s.leap:
                me.vy = (1 if me.roll_down else -1) * s.roll.speed * (1 if me.roll else 0.4)
            if not dancing:
                return

        if (action.special and s.special and me.special is None and me.special_wait == 0 and not me.blocking
                and not dancing and me.attack_time is None):
            self._start_special(me)
        if me.special and not me.gusting:            # he can walk and jump while he blows
            if not rushing:
                self._during_special(me, action)
            if not me.weaving:
                return

        if (s.stomp and me.stomp_asked > 0 and me.can_stomp and not me.on_ground and me.attack_time is None
                and me.charge is None):
            self._set_special(me, "hang")
            me.hook_y = me.y                         # how high he started
            me.surge = None
            me.stomp_asked, me.can_stomp = 0.0, False
            me.jumping = False
            me.lifted = True                         # gets upright on the way
            return
        if me.gusting or me.blocking and not s.shield_heavy:    # he can only blow up his coal meanwhile
            me.charge = None
        elif action.stab and not me.blocking and me.attack_time is None and me.charge is None:
            self._attack(me, s.stab if me.on_ground or not s.air_stab else s.air_stab, 0.0, action.move)
        elif action.heavy and s.heavy and me.attack_time is None and (not s.throw or me.armed) and not me.coal and not me.coal_held and not me.coal_wait:
            if me.charge is None:
                me.charge = 0.0
            else:
                me.charge = min(1.0, me.charge + DT * self._glue_attack(me) / s.heavy.charge_time)
        elif me.charge is not None:                  # let go: hit
            self._attack(me, s.heavy, me.charge, action.move)
        if dancing or me.weaving:
            return
        if me.climb:                                 # he turns away from the wall to attack
            busy = me.attack_time is not None or me.charge is not None
            me.facing = -me.climb if busy else me.climb
            me.duck = approach(me.duck, 0, DT / DUCK_TIME)
            return
        if rushing:                                  # he can leap once he is moving
            if (ready and new_jump and me.on_ground
                    and (me.attack_time is None or me.attack is s.stab or me.cutting)):
                if me.y < FLOOR and action.down:
                    me.drop_timer = 0.2
                else:
                    me.vy = -s.jump_power
                    me.jumping = True
                    me.on_ground = False
            elif (new_jump and not me.on_ground and s.fly and me.can_double_jump and not me.glue
                    and (me.attack_time is None or me.attack is s.stab or me.cutting)):
                self._take_off(me)
            return

        # Every other move beats ducking, so nobody can block down there, and only
        # the gun bot can attack.
        busy = me.attack_time is not None or me.charge is not None
        ducking = (action.down and me.on_ground and not me.blocking and not s.wheel and not me.gusting
                   and (s.ducks_and_attacks or not busy))
        me.duck = approach(me.duck, ducking, DT / DUCK_TIME)
        if s.leap and self._squeeze(me, action, ducking, down_twice):
            return

        speed = s.walk_speed
        if ducking or me.blocking and not s.block_walk:
            speed = 0
        elif me.blocking:
            speed *= s.block_walk
        elif me.attack_time is not None and me.on_ground:
            speed *= s.attack_walk
        elif me.charge is not None and me.on_ground:
            speed *= s.charge_walk
        if me.gusting and me.on_ground:
            speed *= s.special.walk
        speed = max(speed, me.leap)
        speed *= self._glue_walk(me)
        grip = 2600 if me.on_ground else 1500
        if (me.blown or me.swift) and abs(me.vx) > speed and action.move * me.vx >= 0:
            grip = 250                               # keeps flying, unless he steers against it
        me.vx = approach(me.vx, action.move * speed, grip * s.grip * DT)

        # Quick attacks do not stop a jump, so the button can stay down.
        can_jump = me.attack_time is None or me.attack is s.stab or me.cutting or me.lobbing
        if me.on_ground and not me.blocking:
            if me.y < FLOOR and (down_twice or new_jump and action.down):
                me.drop_timer = 0.2
            elif new_jump and can_jump:
                me.vy = -s.jump_power * (self._other(me).spec.special.glue_jump if me.glue else 1)
                me.jumping = True
                me.on_ground = False
        elif me.glue:
            pass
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

    def _other(self, me):
        return self.robots[1 - self.robots.index(me)]

    def _glue_walk(self, me):
        return self._other(me).spec.special.glue_walk if me.glue else 1

    def _glue_attack(self, me):
        return self._other(me).spec.special.glue_attack if me.glue else 1

    # ---- water and ink ----

    def _spit(self, me):
        s = me.spec.special
        if me.special == "gulp":
            if me.special_time >= s.ready_time:
                self._set_special(me, "spray")
            return
        done = me.special_time / s.spray_time
        before = done - DT / s.spray_time
        if math.floor(done * s.drops + 1e-6) != math.floor(before * s.drops + 1e-6):
            drop = Bullet(me, s.shot)
            # Up first, then down, but never the same way twice.
            t = self.time_left
            twitch = 0.6 * math.sin(t * 29) + 0.4 * math.sin(t * 47)
            turn = -(s.tilt + s.swing * math.sin(2 * math.pi * done) + s.wild * twitch) * me.facing
            drop.pace = 1 + 0.08 * math.sin(t * 37)
            (x, y), c, sin = drop.way, math.cos(turn), math.sin(turn)
            drop.way = x * c - y * sin, x * sin + y * c
            self.bullets.append(drop)
        if done >= 1:
            me.special = None

    def _gather(self, me, way):
        """Hold down and a direction: the wave grows. He surfs off when he lets go of one."""
        s = me.spec
        ready = (me.roll_wait == 0 and not me.roll and not me.blocking and me.attack_time is None
                 and me.special is None and me.charge is None and (me.on_ground or me.can_air_roll))
        if way and ready:
            me.surge = min(1.0, (me.surge or 0.0) + DT / s.water.surge_time)
            me.facing = way
            me.duck = approach(me.duck, 0.25, DT / DUCK_TIME)
            me.vx = approach(me.vx, 0, (2600 if me.on_ground else 1500) * s.grip * DT)
            return True
        if me.surge is not None and ready:
            me.wave = me.surge
            self._start_roll(me, me.facing)
            me.roll *= 1 + (s.water.surge_long - 1) * me.wave
        me.surge = None
        return False

    def _get_off(self, me):
        """He hops back, and the wave goes on without him, unless it has hit already."""
        way = me.roll_way
        if not me.has_lifted:
            wave = Bullet(me, me.spec.water.loose)
            wave.charge = min(me.wave, 0.99)         # only a full heavy attack empties a shield
            wave.way = float(way), 0.0
            wave.x, wave.y = me.x + 24 * way, me.y - wave.half
            wave.left += wave.attack.charge_far * me.wave
            self.bullets.append(wave)
        me.roll = 0.0
        me.vx = -230.0 * way
        if me.on_ground:
            me.vy, me.on_ground = -230.0, False

    def _wave(self, me, other):
        """He surfs into the enemy and pushes him along."""
        s, (x1, y1, x2, y2) = me.spec.water, me.body()
        more = s.surge_reach * me.wave
        if other.untouchable or not overlap((x1 - 10 - more, y1 - more, x2 + 10 + more, y2), other.body()):
            return
        if (other.x - me.x) * me.roll_way < 0:       # surfs away from him
            return
        me.has_lifted = True
        point = (me.x + other.x) / 2, other.y - 40
        if other.flip:                               # nothing gets through this shield
            self._event("block", *point, other)
        elif other.blocking and (me.x - other.x) * other.facing >= 0:
            self._stop(me, s.wave_blocked)
            me.vx, me.vy = -200.0 * me.roll_way, -120.0
            self._shove(other, me.roll_way, s.wave_shove * (1 + 0.3 * me.wave))
            self._event("bounce", *point, me)
        else:
            damage = s.wave_damage * (1 + (s.surge_damage - 1) * me.wave) * other.hurt
            other.health -= damage
            self._event("hit", *point, other, damage)
            push, up = s.throw(me.wave)
            push *= me.roll_way
            if other.firm >= HIT:
                self._push(other, push)
                return
            self._stop(other, s.wave_stun)
            other.vx, other.vy = push, -up
            me.roll = min(me.roll, 0.06)             # the wave is spent, he does not follow
            me.vx *= 0.5

    def _shove(self, r, way, speed):
        """A wave carries him along although he blocks: his feet leave the ground for a moment."""
        r.vx, r.vy, r.on_ground = way * float(speed), -170.0, False

    # ---- thorns and the boulder ----

    def _grow(self, me, other):
        s = me.spec.special
        if me.special == "sprout":
            if me.special_time >= s.ready_time:
                self._set_special(me, "thorns")
            return
        # A lash comes in the middle of its time.
        done = me.special_time / s.lash_every + 0.5
        k = math.floor(done + 1e-6)
        if k != math.floor(done - DT / s.lash_every + 1e-6) and 1 <= k <= s.lashes:
            self._lash(me, other, k == s.lashes)
        if me.special_time >= s.lashes * s.lash_every:
            me.special = None

    def _lash(self, me, other, last):
        s, (x, y), (x1, y1, x2, y2) = me.spec.special, me.middle(), other.body()
        near = min(max(x, x1), x2), min(max(y, y1), y2)
        if other.untouchable or math.dist((x, y), near) > s.reach:
            return
        away = math.copysign(1, other.x - me.x)
        point = (near[0] + 8 * away, near[1])
        if other.flip:                               # nothing gets through this shield
            self._event("block", *point, other)
            return
        damage = (s.last_damage if last else s.damage) * other.hurt
        if other.blocking and (me.x - other.x) * other.facing >= 0:
            other.health -= damage * BLOCKED_DAMAGE
            other.vx = away * (320.0 if last else 90.0)
            other.guard = max(0.0, other.guard - damage / 60)
            other.guard_broken = other.guard == 0
            self._event("block", *point, other, damage * BLOCKED_DAMAGE)
            return
        other.health -= damage
        self._event("hit", *point, other, damage)
        if other.firm >= HIT:
            if last:
                self._push(other, away * s.knockback)
            return
        if last:
            self._stop(other, s.last_stun)
            other.vx, other.vy = away * float(s.knockback), -0.5 * s.knockback
        else:
            other.vx, other.vy = -away * s.pull * min(1, max(0, (abs(other.x - me.x) - 60) / 60)), -70.0

    def _hurl(self, other, x, reach):
        """Throws the enemy out of this reach around x, also if he blocks. It does not stop
        what he is doing, and somebody heavy only gets slower."""
        if other.heavy:
            self._push(other, math.copysign(self._other(other).spec.roll.boulder.burst_knockback, other.x - x))
            return
        away = math.copysign(1, other.x - x)
        other.hurl = 0.5                             # at most, he is there sooner
        other.hurl_to = x + away * (reach + other.half_size()[0] + 8)

    def _nudge(self, r, push):
        """A push against the glowing hammer bot or a ride of the knight bot. It is taken off
        their speed and does not throw them back."""
        if r.steaming:
            r.vx += push * r.spec.roll.push
        elif r.ride and not r.track and not r.skewer and push * r.facing < 0:
            r.ride = max(0.0, r.ride - r.spec.wheel.push * abs(push))
            if r.ride < r.spec.wheel.end_speed:
                left = r.ride * r.facing             # rolls out
                self._end_ride(r)
                r.vx = left

    def _push(self, r, push):
        """A push that does not interrupt him."""
        if r.heavy:
            self._nudge(r, push)
        else:
            r.vx = float(push)

    def _tumble(self, me, action, new_jump, new_down):
        """Rolling goes on until he presses down again."""
        s = me.spec.roll
        if new_down:
            me.roll = 0.0
            me.roll_done = True
            return
        if action.move:
            me.roll_way = action.move
        elif me.x <= me.half_size()[0] + 1 or me.x >= WIDTH - me.half_size()[0] - 1:
            me.roll_way = 1 if me.x < WIDTH / 2 else -1      # bounces off a wall
        me.facing = me.roll_way
        me.duck = approach(me.duck, 1, DT / DUCK_TIME)
        me.vx = approach(me.vx, me.roll_way * s.speed * self._glue_walk(me), s.boulder.speed_up * DT)
        if new_jump and me.on_ground:
            me.vy = -me.spec.jump_power * (self._other(me).spec.special.glue_jump if me.glue else 1)
            me.jumping = True
            me.on_ground = False

    def _burst(self, me, other):
        """Curling up pushes away whoever is close, or comes close while the ring is seen."""
        me.burst, me.burst_at = me.spec.roll.boulder.burst_guard, me.middle()
        self._event("burst", *me.burst_at, me)

    def _knock(self, me, other):
        """Both robots can hit the coal away, and it bounces off them."""
        coal = me.coal
        x1, y1, x2, y2 = coal.box()
        for r in (me, other):
            if r is me and coal.age < 0.15:          # it has just left his bowl
                continue
            if r.attack_phase != "active" or r.knocked or r.lobbing or r.attack.bullet_speed:
                continue
            # Also what lies at his feet, although a stab goes over it.
            low = r._box(0, -r.height, r.spec.width / 2 + r.attack.reach + r.attack.charge_far * r.attack_charge, 4)
            spot = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
            if boxes_touch(r.hitbox(), spot) or boxes_touch(low, spot):
                r.knocked = True
                strong = r.attack is r.spec.heavy
                coal.fly(r.facing * ((620 + 380 * r.attack_charge) if strong else 480), -430 if strong else -300)
                self._event("hit", coal.x, coal.y, r)
        for b in self.bullets:                       # so do shots
            if abs(b.x - coal.x) < 14 + coal.size and abs(b.y - coal.y) < b.half + coal.size:
                coal.fly(b.way[0] * 480, b.way[1] * 300 - 160)
        near = [r for r in (me, other) if not r.untouchable and (r is other or coal.age >= 0.15)
                and overlap(coal.box(), r.body())]
        if len(near) == 1:                           # between two of them it is stuck
            coal.bounce(near[0])
            coal.x = min(max(coal.x, coal.size), WIDTH - coal.size)

    def _lob(self, me, other):
        """The coal leaves his bowl, flies, and blows up when he wants it to."""
        if me.lobbing and me.attack_phase == "active" and not me.attack_landed:
            me.attack_landed = True                  # one lump per throw
            me.coal = Coal(me)
        elif me.coal:
            me.coal.move()
            self._knock(me, other)
            if me.coal.fuse is None and self._in_fire(me, other):
                me.coal.fuse = me.spec.lob.fuse
        if me.sparking and me.attack is me.spec.stab and me.attack_phase == "active" and self._spark(me, other):
            me.spark_wait = me.spec.sparks_cooldown  # the rest of this stab still has them
        if not me.coal or not me.coal.lit:
            return
        coal, me.coal, s = me.coal, None, me.spec.lob
        me.coal_wait = s.cooldown
        more = me.spec.special.coal_more if coal.oily else 1
        reach = s.reach * more
        self._event("boom" if coal.oily else "blast", coal.x, coal.y, me)
        for oil in me.oil:
            if math.dist((coal.x, coal.y), (min(max(coal.x, oil.x1), oil.x2), oil.y)) <= reach:
                oil.light(coal.x, me.spec.slick)
        for r in (other, me):
            x1, y1, x2, y2 = r.body()
            near = min(max(coal.x, x1), x2), min(max(coal.y, y1), y2)
            if r.untouchable or math.dist((coal.x, coal.y), near) > reach:
                continue
            x, y = r.middle()
            far = math.dist((x, y), (coal.x, coal.y)) or 1.0
            if r is me:
                if not self._shielded(coal, me, s.own_damage, near, wear=s.wear):       # he can block it, too
                    me.health -= s.own_damage
                    self._event("spike", *near, me, s.own_damage)
                self._blast_off(me, (x - coal.x) / far, (y - coal.y) / far, more)
                continue
            push = (x - coal.x) / far * s.push, (y - coal.y) / far * s.push
            damage = round(s.damage * more) * r.hurt
            if self._shielded(coal, r, damage, near, wear=s.wear):         # his shield has to point at the coal
                if not r.flip:
                    self._push(r, push[0])           # he holds his shield, but slides away
                continue
            r.health -= damage
            self._event("hit", *near, r, damage)
            self._ignite(me, r)
            if r.firm >= HIT:
                self._push(r, push[0])
                continue
            self._stop(r, s.stun_time)
            r.vx, r.vy = push

    def _blast_off(self, me, x, y, more):
        """In the air he rides on his own explosion, away from the coal. On the ground it only shoves him."""
        if me.buried or me.bubble or me.glue or me.down_timer or me.climb:
            return
        s = me.spec.lob
        if me.on_ground:
            me.vx = x * s.shove
            return
        speed = s.ride * math.sqrt(more) * (1 if me.blown < s.rides else 0.15)
        if -0.55 < y < 0.3:  # always a bit upwards, unless it is above him
            y = -0.55
        keeps = me.vx if abs(x) < 0.3 or x * me.vx > 0 else 0.0      # on top of how fast he already is
        me.vx, me.vy = min(max(keeps + x * speed, -s.ride), s.ride), y * speed
        me.roll, me.jumping = 0.0, False
        me.blown += 1
        if me.blown <= s.rides:                      # he can slide in the air again, if he has waited long enough
            me.can_air_roll = True

    def _in_fire(self, me, other):
        """Does his coal touch burning oil, a burning drop, a burning enemy or the boxer bot's flames?"""
        coal, box = me.coal, me.coal.box()
        x1, y1, x2, y2 = box
        return (any(oil.fire and x1 < oil.fire[1] and x2 > oil.fire[0] and y1 < oil.y and y2 > oil.y - me.spec.slick.high
                    for oil in me.oil)
                or any(drop[5] and math.dist(drop[:2], (coal.x, coal.y)) < coal.size + 8 for drop in me.drips)
                or other.burning > 0 and overlap((x1 - 4, y1 - 4, x2 + 4, y2 + 4), other.body())
                or other.special == "beat" and boxes_touch([(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
                                                           other.flame_box(other.flame_far)))

    def _spark(self, me, other):
        """The sparks of his quick hit set fire to everything around him: oil on the ground and in the
        air, his coal, and an enemy covered in oil. Returns whether anything caught fire."""
        x, y = me.middle()
        lit = False

        def close(x1, y1, x2, y2):
            return math.dist((x, y), (min(max(x, x1), x2), min(max(y, y1), y2))) <= me.spec.sparks
        if me.coal and me.coal.fuse is None and me.coal.age > 0.15 and close(*me.coal.box()):
            me.coal.fuse, lit = me.spec.lob.fuse, True
        if close(*other.body()) and other.oily and not other.untouchable and not (other.blocking or other.flip):
            self._ignite(me, other)
            lit = True
        for oil in me.oil:
            if oil.fire is None and close(oil.x1, oil.y, oil.x2, oil.y):
                oil.light(x, me.spec.slick)
                lit = True
        for drop in me.drips:
            if not drop[5] and close(drop[0], drop[1], drop[0], drop[1]):
                drop[5] = lit = True
        return lit

    def _spill(self, me, x, y, half, slide):
        """Oil gets onto the ground here and makes the trail of the same slide longer."""
        s = me.spec.slick
        left, right = next(((p[0], p[1]) for p in PLATFORMS if p[2] == y and p[0] < x + half and x - half < p[1]),
                           (0, WIDTH))
        oil = next((oil for oil in me.oil if oil.slide == slide and oil.y == y and left <= oil.x1 <= right), None)
        longest = me.spec.special.longest if slide == me.blow else s.longest
        longest -= sum(p.x2 - p.x1 for p in me.oil if p.slide == slide and p is not oil)       # on the platforms
        if max(oil.x2 if oil else x, x + half) - min(oil.x1 if oil else x, x - half) > longest:
            return None                              # that would be too much, this drop is lost
        if not oil:
            oil = Oil(min(max(x, left), right), y, s, slide)
            me.oil = me.oil[-(s.most - 1):] + [oil]
        elif oil.fire is None:
            oil.left = s.stay_time                   # fresh oil on top
        oil.x1 = max(left, min(oil.x1, x - half))
        oil.x2 = min(right, max(oil.x2, x + half))
        return oil

    def _slick(self, me, other):
        """Sliding leaves oil on the ground. Burning oil hurts the enemy, and a block lets a bit of it through."""
        s = me.spec.slick
        for oil in me.oil:
            oil.left -= DT
        me.oil = [oil for oil in me.oil if oil.left > 0]
        if me.roll and me.on_ground:
            self._spill(me, me.x, me.y, me.spec.width / 2, me.slides)
        elif round((me.roll or me.leak) / DT) % 2:   # in the air it drips down
            me.drips.append([me.x, me.y - 6, 0.0, me.slides, 0.0, False])
        me.leak = max(0.0, me.leak - DT)
        for drop in me.drips[:]:
            x, before = min(max(drop[0] + drop[4] * DT, 0.0), float(WIDTH)), drop[1]
            drop[0] = x
            drop[2] += GRAVITY * DT
            drop[1] += drop[2] * DT
            y = min((p[2] for p in PLATFORMS if before <= p[2] <= drop[1] and p[0] < x < p[1]), default=FLOOR)
            if drop[1] >= y:
                me.drips.remove(drop)
                oil = self._spill(me, x, float(y), 14, drop[3])
                if drop[5] and oil:
                    oil.light(x, s)
        for oil in me.oil:
            if oil.fire:
                oil.fire = max(oil.x1, oil.fire[0] - s.spread * DT), min(oil.x2, oil.fire[1] + s.spread * DT)
                for more in me.oil:                  # runs over to the next one
                    if more.y == oil.y and more.x1 <= oil.fire[1] and more.x2 >= oil.fire[0]:
                        more.light(oil.fire[0] if more.x1 < oil.fire[0] else oil.fire[1], s)
        x1, y1, x2, y2 = other.body()
        jump, safe = me.spec.special.leap, other.blocking or other.flip       # a block helps from every side
        if not safe and any(oil.fire and x1 < oil.fire[1] + jump and x2 > oil.fire[0] - jump and y1 < oil.y and y2 > oil.y - s.high
               for oil in me.oil):
            self._ignite(me, other)                  # only if he is covered in oil
        self._burning(me, other)
        me.scorch = max(0.0, me.scorch - DT)
        if me.scorch or other.untouchable or other.flip:
            return
        x1, y1, x2, y2 = other.body()
        for oil in me.oil:
            if oil.fire and x1 < oil.fire[1] and x2 > oil.fire[0] and y1 < oil.y and y2 > oil.y - s.high:
                self._scorch(me, other, min(max(other.x, oil.fire[0]), oil.fire[1]), oil.y - 20)
                self._ignite(me, other)
                return

    def _gust(self, me, other):
        s = me.spec.special
        if me.special == "inhale":
            if me.special_time >= s.ready_time:
                self._set_special(me, "blow")
                me.slides += 1                       # this oil is a trail of its own
                me.blow = me.slides
                me.torch = False
            return
        if me.special_time >= s.blow_time or not me.blowing and me.special_time >= s.least_time:
            me.special = None
            return
        (x, y), = me.place([(20, -48)])              # out of his oven door, and where that points
        way, down = math.cos(me.angle) * me.facing, math.sin(me.angle) * me.facing
        reach = s.reach * min(1, me.special_time / 0.15)

        def blown(x1, y1, x2, y2):
            """Is this box in the wind? It also sweeps over the ground at his feet."""
            half = s.wide[0] + (s.wide[1] - s.wide[0]) * min(1, reach / s.reach)
            wind = me.place([(20, -48 - s.wide[0]), (20 + reach, -48 - half), (20 + reach, 2), (20, 2)])
            box = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
            return boxes_touch(wind, box) and boxes_touch(wind[2:] + wind[:2], box)      # all four sides of the wind
        if not me.on_ground:                         # it pushes him back in the air
            me.vx -= way * 900 * DT
        hit = blown(*other.body()) and not other.untouchable
        for oil in me.oil:
            if oil.fire and blown(oil.fire[0], oil.y - 60, oil.fire[1], oil.y):
                me.torch = True
        me.torch = me.torch or hit and other.burning > 0
        k = round(me.special_time / DT)
        if k % 2:                                    # the oil falls down on the way
            fast = 330 + 620 * (k * 0.618 % 1)
            me.drips.append([x + 14 * way, y + 14 * down, -90.0 + 130 * (k * 0.37 % 1) + down * fast, me.slides, way * fast, me.torch])
        for oil in me.oil if me.torch else ():
            if oil.slide == me.slides or blown(oil.x1, oil.y - 60, oil.x2, oil.y):
                oil.light(x, me.spec.slick)
        coal = me.coal
        if coal and blown(coal.x - 8, coal.y - 8, coal.x + 8, coal.y + 8):
            coal.oily = True
            coal.vx = approach(coal.vx, way * 620, abs(way) * 2600 * DT)
            coal.vy += down * 2600 * DT
            if coal.lies:                            # it hops along
                coal.lies, coal.vy = False, -170.0
            if me.torch and coal.fuse is None:
                coal.fuse = me.spec.lob.fuse         # flies away from him first
        if me.torch and not hit and not other.untouchable:           # the flame gets a bit farther than the wind
            reach *= s.flame
            if blown(*other.body()) and not (other.flip or other.blocking and (me.x - other.x) * other.facing >= 0):
                self._ignite(me, other)
                if not me.scorch:
                    self._scorch(me, other, other.x, other.middle()[1])
        if not hit:
            return
        shut = other.flip or other.blocking and (me.x - other.x) * other.facing >= 0
        if not other.heavy:
            other.vx = approach(other.vx, way * s.fast * (0.4 if shut else 1), abs(way) * s.wind * DT)
        if shut:
            return
        if not other.burning:
            other.oily = s.oily_time
        if me.torch:
            self._ignite(me, other)
            if not me.scorch:
                self._scorch(me, other, other.x, other.middle()[1])

    def _ignite(self, me, other):
        """Somebody covered in oil catches fire."""
        if other.oily and not other.untouchable:
            other.oily, other.burning, other.burn_wait = 0.0, me.spec.special.burn_time, 0.0

    def _scorch(self, me, other, x, y):
        damage = me.spec.slick.damage * other.hurt * (BLOCKED_DAMAGE if other.blocking else 1)
        other.health -= damage
        me.scorch = me.spec.slick.every
        self._event("burn", x, y, other, damage)

    def _burning(self, me, other):
        """The oil on the enemy, and the fire on him."""
        s = me.spec.special
        other.oily, other.burning = max(0.0, other.oily - DT), max(0.0, other.burning - DT)
        if not other.burning or other.untouchable:
            return
        for oil in me.oil:                           # he carries the fire around
            if other.on_ground and oil.y == other.y and oil.x1 < other.x < oil.x2:
                oil.light(other.x, me.spec.slick)
        other.burn_wait = max(0.0, other.burn_wait - DT)
        if not other.burn_wait and not other.flip:   # it goes on burning during a block
            other.burn_wait = s.burn_every
            damage = s.burn_damage * other.hurt * (BLOCKED_DAMAGE if other.blocking else 1)
            other.health -= damage
            self._event("burn", *other.middle(), other, damage)

    def _wave_off(self, me, other):
        s, (x, y), (x1, y1, x2, y2) = me.spec.roll.boulder, me.burst_at, other.body()
        near = min(max(x, x1), x2), min(max(y, y1), y2)
        if other.untouchable or math.dist((x, y), near) > s.burst_reach:
            return
        me.burst_at = None                           # only once
        firm = other.firm >= HIT                     # before it takes off his speed
        self._hurl(other, x, s.burst_reach)
        if other.flip:                               # nothing gets through this shield
            self._event("block", *near, other)
            return
        away = math.copysign(1, other.x - x)
        if firm or other.blocking and (me.x - other.x) * other.facing >= 0:
            return
        self._event("hit", *near, other)             # it only throws him back, without any damage
        self._stop(other, s.burst_stun)
        other.vx, other.vy = away * float(s.burst_knockback), -0.4 * s.burst_knockback

    def _bowl(self, me, other):
        """He rolls right through the enemy and knocks him over. Off a block he bounces."""
        s, (x1, y1, x2, y2) = me.spec.roll.boulder, me.body()
        way, fast = math.copysign(1, me.vx), abs(me.vx)
        if (me.bowl_wait > 0 or fast < s.least_speed or other.untouchable
                or (other.x - me.x) * way < 0
                or not overlap((x1 - 6, y1, x2 + 6, y2), other.body())):
            return
        me.bowl_wait = s.hit_wait
        point = (me.x + other.x) / 2, me.y - 30
        if other.flip or other.blocking and (me.x - other.x) * other.facing >= 0:
            me.roll_way = -way                       # bounces off and rolls on, the other way
            me.vx, me.vy, me.on_ground = -s.bounce * fast * way, -160.0, False
            self._event("bounce", *point, me)
            return
        me.passing = True                            # until he is out on the other side
        damage = round(s.damage * min(1, fast / me.spec.roll.speed)) * other.hurt
        other.health -= damage
        if other.firm >= TRIP:
            self._event("hit", *point, other, damage)
            return
        self._event("trip", *point, other, damage)
        if not other.on_ground:
            self._stop(other, s.trip_time, TRIP)
            return
        self._stop(other, 0.0, TRIP)
        other.on_ground = True
        other.angle = 0.1 * way                      # falls over the boulder
        other.down_timer = s.trip_time

    # ---- the charged jump, the stomp and the flurry ----

    def _only_squeeze(self, me, action):
        """Down comes before all other keys on the ground: he can do nothing else meanwhile.
        Letting go makes him jump, and up lets him stand up without a jump."""
        if not action.down and not action.jump:
            me.stand = False
        if (not me.on_ground or me.stun or me.down_timer or me.special or me.attack_time is not None
                or me.charge is not None):
            return action
        if action.down and action.jump and not me.jump_held and me.surge is not None:
            me.stand, me.surge = True, None
        if me.stand:
            return replace(action, down=False, jump=False)
        if action.down or me.surge is not None:
            return Action(move=action.move, down=action.down)
        return action

    def _squeeze(self, me, action, ducking, down_twice):
        """Holding down squeezes the spring. Returns True if he jumps now."""
        s = me.spec.leap
        if me.on_ground:
            me.leap = 0.0
        dropping = me.y < FLOOR and down_twice
        if ducking and not dropping:
            me.surge = min(1.0, (me.surge or 0.0) + DT / s.charge_time)
            return False
        charge, me.surge = me.surge, None
        if (charge is None or dropping or not me.on_ground
                or me.blocking or me.attack_time is not None or me.charge is not None):
            return False
        weak = self._other(me).spec.special.glue_jump if me.glue else 1
        me.vy = -weak * (me.spec.jump_power + (s.power - me.spec.jump_power) * charge)
        if action.move:
            me.leap = me.spec.walk_speed + s.far * charge
            me.vx = action.move * me.leap * self._glue_walk(me)
        me.jumping = me.on_ground = False            # always the full height
        self._event("boing", me.x, me.y, me)
        return True

    def _stomp(self, me, other):
        s = me.spec.stomp
        if me.special == "hang":
            me.vy = approach(me.vy, 0, 6000 * DT) - GRAVITY * DT
            if me.special_time >= s.ready_time:
                self._set_special(me, "drop")
        elif me.special == "drop":
            (x1, y1, x2, y2), (a1, b1, a2, b2) = me.body(), other.body()
            if (not other.untouchable and me.y < other.y
                    and overlap((x1, y1, x2, y2 + s.speed * DT), (a1, b1, a2, b2))):
                self._crush(me, other)
                me.special = None
                me.vy, me.on_ground = -float(s.bounce), False
                return
            if me.on_ground:
                self._set_special(me, "squash")
                me.vx = 0.0                          # the iron foot holds him right there
                self._event("stomp", me.x, me.y, me)
                high = max(0.0, me.y - me.hook_y - 100)
                reach = s.wave_reach + s.wave_grow * high
                me.hook_x = me.x + reach             # the picture needs it
                gap = max(a1 - me.x, me.x - a2, 0)
                if not other.untouchable and abs(other.y - me.y) < 30 and gap <= reach:
                    damage = s.wave_damage + ((s.wave_high - s.wave_damage)
                                              * min(1.0, high / (s.wave_high_at - 100)))
                    self._quake(me, other, round(damage * (1 - (1 - s.wave_edge) * gap / reach)))
                return
            me.vy = s.speed - GRAVITY * DT
        elif me.special_time >= s.stuck_time:
            me.special = None

    def _shielded(self, me, other, damage, point, unblockable=False, wear=None):
        """Does a flip or a block keep this off? A block lets a bit of the damage through,
        and it does not help at all against the unblockable ones: whoever lands right on top
        of him, and the hook. The ninja bot's hit on a marked enemy is one, too, see _hit."""
        if other.flip:                               # nothing gets through this shield
            self._event("block", *point, other)
            return True
        if unblockable or not other.blocking or (me.x - other.x) * other.facing < 0:
            return False
        other.health -= damage * BLOCKED_DAMAGE
        other.guard = max(0.0, other.guard - (wear or damage / 60))
        other.guard_broken = other.guard == 0
        self._event("block", *point, other, damage * BLOCKED_DAMAGE)
        return True

    def _knock_over(self, me, other, damage, trip_time, way, above=False):
        """Hurts the enemy, and he falls down if nothing keeps him on his feet."""
        point = (me.x + other.x) / 2, (me.middle()[1] + other.middle()[1]) / 2
        damage *= other.hurt
        if self._shielded(me, other, damage, point, above):
            return
        other.health -= damage
        if other.firm >= TRIP:
            self._event("hit", *point, other, damage)
            return
        self._event("trip", *point, other, damage)
        if not other.on_ground:
            self._stop(other, trip_time, TRIP)
            other.vx = way * 160.0
            return
        self._stop(other, 0.0, TRIP)
        other.on_ground = True
        other.angle = 0.1 * way
        other.down_timer = trip_time

    def _crush(self, me, other):
        s, point = me.spec.stomp, (other.x, me.y)
        if other.bury_wait > 0 or other.firm >= HOLD:
            self._knock_over(me, other, s.damage, s.trip_time, math.copysign(1, other.x - me.x), True)
            return
        damage = s.damage * other.hurt
        if self._shielded(me, other, damage, point, True):
            return
        other.health -= damage
        if other.buried:                             # deeper is not possible
            self._event("hit", *point, other, damage)
            return
        self._event("bury", *point, other, damage)
        self._stop(other, s.bury_time, HOLD)
        other.buried, other.angle, other.spin = s.bury_time, 0.0, 0.0
        other.vx, other.vy = 0.0, float(s.speed)     # in the air he is rammed down first

    def _stuck(self, me):
        """Rammed into the ground: the time runs from when he is down there."""
        me.vx = 0.0
        if not me.on_ground:
            me.vy = max(me.vy, 600.0)
            me.stun = me.buried + DT
            return
        me.buried = max(0.0, me.buried - DT)
        me.stun = me.buried + DT if me.buried else 0.0
        if not me.buried:                            # hops out
            me.bury_wait = self._other(me).spec.stomp.bury_wait
            me.vy, me.on_ground = -260.0, False

    def _quake(self, me, other, damage):
        s, away = me.spec.stomp, math.copysign(1, other.x - me.x)
        damage, point = damage * other.hurt, (other.x, other.y - 20)
        if self._shielded(me, other, damage, point):
            return
        other.health -= damage
        self._event("hit", *point, other, damage)
        if other.firm >= HIT:
            self._push(other, away * s.wave_knockback)
            return
        self._stop(other, s.wave_stun)
        other.vx, other.vy = away * float(s.wave_knockback), -0.6 * s.wave_knockback

    def _flurry(self, me, other):
        s = me.spec.special
        if me.special == "heat":
            if me.special_time >= s.ready_time:
                self._set_special(me, "beat")
            return
        if me.special == "cool":
            if me.special_time >= s.cool_time:
                me.special = None
            return
        # A punch lands in the middle of its time.
        done = me.special_time / s.punch_every + 0.5
        k = math.floor(done + 1e-6)
        if k != math.floor(done - DT / s.punch_every + 1e-6) and 1 <= k <= s.punches:
            self._punch(me, other, k == s.punches)
        self._hold_off(me, other)
        if me.special_time >= s.punches * s.punch_every:
            self._set_special(me, "cool")

    def _hold_off(self, me, other):
        """The flames are like a storm: a steaming hammer bot or a riding knight bot, even behind
        his shield, slows down to a standstill before he gets to him."""
        s = me.spec.special
        if (other.untouchable or other.flip or other.track or other.skewer
                or not (other.steaming or other.ride)
                or not boxes_touch(me.flame_box(me.flame_far), other.hurtbox())):
            return
        gap = (other.x - me.x) * me.facing - (me.spec.width + other.spec.width) / 2
        most, fast = s.storm_brake * max(0.0, gap - s.storm_gap), -other.vx * me.facing
        if fast <= most:
            return
        fast = max(most, fast - 6000 * DT)
        other.vx = -me.facing * fast
        if other.ride:
            other.ride = fast
            if fast < other.spec.wheel.end_speed:         # his wheel stops
                self._end_ride(other)

    def _punch(self, me, other, last):
        s = me.spec.special
        if other.untouchable or not boxes_touch(me.flame_box(me.flame_far), other.hurtbox()):
            return
        close = boxes_touch(me.flame_box(s.reach), other.hurtbox())
        away = me.facing
        point = (other.x - away * other.half_size()[0], me.middle()[1] - 10)
        damage = (s.last_damage if last else s.damage) * other.hurt
        if self._shielded(me, other, damage, point):
            if not other.flip:
                other.vx = away * (320.0 if last else 90.0)
            return
        other.health -= damage
        self._event("burn", *point, other, damage)
        if other.firm >= HOLD:
            if last:
                self._push(other, away * s.knockback)
            return
        self._stop(other, s.last_stun if last else s.stun_time, HOLD)
        if last:
            other.vx, other.vy = away * float(s.knockback), -0.45 * s.knockback
        else:
            other.vx, other.vy = away * float(s.push if close else 0), -40.0

    def _trap(self, me, other, charge):
        """The bubble closes around him. He floats up, until somebody hits him."""
        s = me.spec.water
        other.bubble = other.stun = s.trap_least + (s.trap_time - s.trap_least) * charge
        other.bubble_wait = s.trap_wait
        other.vx *= 0.25
        self._event("trap", *other.middle(), other)

    def _take_off(self, me):
        me.fly = me.spec.roll.steam_time - me.steam
        me.can_double_jump = False
        me.jumping = False
        me.vy = min(me.vy, -60.0)                    # off the ground, even right above it
        self._event("jump", me.x, me.y, me)

    def _attack(self, me, attack, charge, move):
        me.attack = attack
        me.attack_charge = charge
        me.attack_time = attack.windup_time * CHARGE_WINDUP * charge
        me.attack_landed = me.whacked = me.knocked = False
        me.sparking = me.spec.sparks > 0 and attack is me.spec.stab and me.spark_wait == 0
        me.attack_pace = 1.0
        me.charge = None
        me.hand = 1 - me.hand if (me.armed == 2 or me.spec.water or me.spec.stomp) and attack is me.spec.stab else 0
        if me.spec.throw and attack is me.spec.stab and me.armed and self._other(me).marked:
            me.attack = me.spec.throw.cut
        if me.spec.aims:
            me.aim = me.next_aim
        if me.spec.aims and not move:                # standing still, she looks at the enemy
            me.facing = 1 if math.cos(me.aim) >= 0 else -1

    # ---- sais, climbing and poison ----

    def _remember(self, me, action):
        """What he presses during a teleport or a boxer's step happens right after it, only the last one."""
        buttons = tuple("down" if me.spec.leap and name == "jump" else name for name in BUTTONS)
        busy = me.teleport > 0 or me.spec.leap is not None and me.roll > 0
        down = tuple(name for name in buttons if getattr(action, name))
        new = [name for name in down if name not in me.pressed]
        me.pressed = down
        if me.stun > 0 or me.down_timer > 0 or new and not busy:      # too late, or something newer
            me.asked = None
        if new and busy:
            me.asked = new[-1]
        if me.asked is None or busy:
            return action
        if me.asked == "jump":
            me.jump_held = False
        if me.spec.leap:                             # it counts as pressed just now, and only once
            me.heavy_held = me.down_held = False
            me.stomp_asked = me.down_again = 0.0
        action = replace(action, **{name: name == me.asked for name in buttons})
        me.asked = None
        return action

    def _teleport(self, me):
        """To the sai he threw first, wherever it is, even while it flies. He takes it back. He hangs
        still while he dissolves, appears again and gets his bearings, and cannot do anything else."""
        before = me.teleport
        half_time = me.spec.throw.teleport_time / 2 + me.spec.throw.teleport_lag
        me.teleport = max(0.0, before - DT)
        me.duck = approach(me.duck, 0, DT / DUCK_TIME)
        me.spin = me.vx = 0.0
        me.vy = 0.0 if me.on_ground or me.climb else -GRAVITY * me.spec.weight * DT
        if not before > half_time >= me.teleport:
            return
        if not me.sais:                              # it came back to his hand meanwhile
            me.teleport = 0.0
            return
        sai = me.sais.pop(0)
        half, tall = me.spec.width / 2, me.height
        me.angle = me.spin = 0.0
        me.x = min(max(sai.x, half), WIDTH - half)
        me.y = min(max(sai.y if sai.stuck == "ground" else sai.y + tall / 2, tall), float(FLOOR))
        if sai.stuck == "ceiling":
            me.y = sai.y + tall
        me.on_ground = sai.stuck == "ground"
        me.climb = 0
        me.vx = me.vy = 0.0
        if sai.stuck == "wall":                      # holds on right there, above the spikes
            me.climb = -1 if sai.x <= 0 else 1
            me.y = min(me.y, FLOOR - 30.0)
            me.grip_left = max(me.grip_left, 1.0)
        me.jumping = False
        me.attack_time = me.charge = None
        me.teleport_wait = me.spec.throw.teleport_wait
        other = self.robots[1 - self.robots.index(me)]
        me.facing = 1 if other.x >= me.x else -1

    def _climb(self, me, action):
        s, half = me.spec.climb, me.spec.width / 2
        side = -1 if me.x <= half + 3 else 1 if me.x >= WIDTH - half - 3 else 0
        if me.climb and action.move == -me.climb:    # lets go
            me.vx = -me.climb * s.jump_x
            me.vy = -s.jump_y if action.jump else -100.0
            me.facing, me.climb = -me.climb, 0
            me.jumping = False
            return
        holds = side and (action.move == side or me.climb)
        # The spikes below are too sharp to hold on there.
        if not holds or me.on_ground or me.grip_left <= 0 or me.y > FLOOR - 30:
            me.climb = 0
            return
        if not me.climb:
            me.angle = math.remainder(me.angle, 2 * math.pi)
            me.jumping = False
        me.climb = side
        me.spin = me.vx = 0.0
        me.grip_left -= DT
        busy = me.attack_time is not None or me.charge is not None or me.special is not None
        way = 0 if busy else action.down - action.jump
        me.vy = float(way * s.speed) if way else float(s.slip)

    def _brew(self, me):
        s = me.spec.special
        if me.special == "mist":
            if me.special_time >= s.mist_time:       # himself again
                me.special = None
                me.vx, me.vy = me.vx * 0.5, 0.0
                self._event("poof", *me.middle(), me)
        elif me.special_time >= s.ready_time:
            self._set_special(me, "mist")
            me.cloud = Poison(*me.middle(), s)
            self._event("poof", *me.middle(), me)
            me.angle, me.climb, me.duck, me.jumping = 0.0, 0, 0.0, False

    def _bleed(self, me, s):
        before = math.ceil(me.bleeding / s.bleed_every)
        me.bleeding = max(0.0, me.bleeding - DT)
        if math.ceil(me.bleeding / s.bleed_every) < before:
            damage = s.bleed_damage * me.hurt
            me.health -= damage
            self._event("bleed", *me.middle(), me, damage)

    def _poison(self, me, other):
        cloud, s = me.cloud, me.cloud.spec
        cloud.left -= DT
        x, y = other.middle()
        if math.hypot(x - cloud.x, y - cloud.y) <= s.reach + 20 and not (other.roll and other.untouchable):
            damage = s.damage * DT * other.hurt
            other.health -= damage
            cloud.hurting += damage
        if cloud.hurting >= 2 or cloud.left <= 0 and cloud.hurting > 0:
            self._event("poison", x, y, other, cloud.hurting)
            cloud.hurting = 0.0
        if cloud.left <= 0:
            me.cloud = None

    def _fly_sais(self, me, other):
        for sai in list(me.sais):
            if not sai.stuck and not sai.has_hit and self._knocked_away(other, sai):
                sai.bounce()
            elif not sai.stuck and not sai.has_hit and boxes_touch(sai.box(), other.hurtbox()):
                away = math.copysign(1, sai.way[0])
                stopped = other.flip or other.blocking and away * other.facing <= 0
                sai.has_hit = True                   # and it flies on, right through him
                self._hit(me, other, sai)
                if stopped:                          # not through a block, not even fully charged
                    sai.bounce()
            sai.move()
            x1, y1, x2, y2 = me.body()
            close = x1 - 8 < sai.x < x2 + 8 and y1 - 8 < sai.y < y2 + 8
            if sai.stuck and not me.teleport and (close and sai.age > 0.1 or sai.age > me.spec.throw.back_time):
                me.sais.remove(sai)                  # back in his hand

    # ---- wheel and whirl ----

    def _wheel(self, me, action, new_jump, new_down, down_twice):
        """Spinning it up, and what he can do during a ride. False: he does something else."""
        w = me.spec.wheel
        if me.ride:
            me.ride_wait = w.cooldown
            me.spin = 0.0
            if me.track:                             # on a wall or the ceiling
                high = me.middle()[1] < FLOOR - 90          # enough room below him
                if w.dives and high and (new_jump or action.heavy or action.stab) and not me.skewer:
                    self._start_plunge(me)
                elif new_down or new_jump:
                    self._let_go(me, 260)
                return True
            if action.special and me.special_wait == 0 and not me.skewer:
                me.ride = 0.0                        # keeps its speed and slides on, spinning
                self._start_special(me)
                return True
            me.braking = me.braking + DT if action.move == -me.facing else 0.0
            if me.braking > w.brake_hold:                    # a tap is not enough
                me.ride = max(0.0, me.ride - w.brake_loss * DT)
                if me.ride < w.end_speed:
                    self._end_ride(me)
            if new_jump and me.on_ground:
                me.vy = -me.spec.jump_power
                me.jumping = True
                me.on_ground = False
            return True
        ready = (me.on_ground and me.special is None and me.ride_wait == 0
                 and me.attack_time is None and me.charge is None)
        drops = me.y < FLOOR and (down_twice or new_jump and action.down)     # off a platform
        if not ready or drops or not me.rev and (not new_down or action.special or new_jump):
            me.rev = 0.0
            return False
        if me.rev >= w.least and (new_down or new_jump):
            me.ride = w.slow_speed + (w.speed - w.slow_speed) * me.rev
            me.track = 0.0
            me.ride_hit = me.skewer = me.grinds = False
            me.rev = me.braking = 0.0
            if action.jump:                          # he races off through the air
                me.vy = -me.spec.jump_power
                me.jumping = True
                me.on_ground = False
            return True
        me.rev = min(1.0, me.rev + DT / w.rev_time)  # goes on by itself
        me.vx = approach(me.vx, 0, 2600 * DT)
        return True

    def _end_ride(self, me):
        me.ride = me.track = 0.0
        me.skewer = False

    def _let_go(self, me, push):
        """Off the wall or the ceiling. He turns upright while he falls."""
        way_x, way_y = me.ride_way()
        away_x, away_y = way_y * me.facing, -way_x * me.facing    # from the surface
        fast = me.ride * 0.45
        self._end_ride(me)
        me.vx, me.vy = way_x * fast + away_x * push, min(way_y * fast, 0) + max(0, away_y) * 100
        me.on_ground = False
        me.lifted = True
        me.jumping = False

    def _ride(self, me):
        """One step of a ride. False: it is a plain one on the ground or through the air, and
        _move does the rest."""
        w, half = me.spec.wheel, me.spec.height / 2
        x, y = me.middle()
        if not me.track:
            if me.on_ground:
                me.ride -= w.floor_loss * (0.2 if me.skewer else 1) * DT    # all the way to the wall
                if me.ride < w.end_speed:
                    self._end_ride(me)
                    return False
            me.vx = me.facing * me.ride
            wall = WIDTH - half if me.facing > 0 else half
            if (me.x + me.vx * DT - wall) * me.facing < 0:
                return False
            if me.skewer:
                self._slam(me)
                return False
            if me.ride < w.stick_speed:              # too slow, he bounces off
                self._end_ride(me)
                me.vx = -me.facing * 220
                return False
            x, me.track, me.on_ground = wall, 1e-6, False
        step, side = me.ride * DT, int(me.track)
        if me.track > side:                          # in a corner he turns on the spot
            me.track = min(side + 1.0, me.track + step / half / (math.pi / 2))
            if me.track == 4:
                me.track = 0.0
        else:
            way_x, way_y = ((0, -1), (-me.facing, 0), (0, 1))[side - 1]
            x, y = x + way_x * step, y + way_y * step
            me.ride += (-w.up_loss, -w.top_loss, w.down_gain)[side - 1] * DT
            end_x, end_y = (WIDTH - half if way_x > 0 else half), (FLOOR - half if way_y > 0 else half)
            if (x - end_x) * way_x + (y - end_y) * way_y >= 0:
                x, y = (end_x, y) if way_x else (x, end_y)
                me.track += 1e-6
        me.angle = math.remainder(-me.facing * me.track * math.pi / 2, 2 * math.pi)
        me.x, me.y = x, y + me.half_size()[1]
        way_x, way_y = me.ride_way()
        me.vx, me.vy = way_x * me.ride, way_y * me.ride
        if me.track == 0:                            # once around, back on the ground
            me.y, me.vy, me.on_ground = float(FLOOR), 0.0, True
        elif me.skewer and me.track > int(me.track):
            self._slam(me)
        elif me.ride < w.stick_speed:
            self._let_go(me, 60)                     # out of breath
        return True

    def _joust(self, me, other):
        """What the lance does to an enemy in its way."""
        w = me.spec.wheel
        if me.skewer:
            if me.ride:                              # he hangs on the lance
                x, y = me.place([(50, -42)])[0]
                half, tall = other.half_size()
                other.angle = approach(other.angle, 0, STAND_UP * DT)
                other.x = min(max(x, half), WIDTH - half)
                other.y = min(max(y + tall, 2 * tall), FLOOR - 8.0)
                other.vx, other.vy, other.on_ground = me.vx, 0.0, False
                other.stun = max(other.stun, 0.15)
            else:                                    # slides off
                me.skewer = False
                other.vx, other.vy = me.facing * 380.0, -240.0
            return
        if (me.special != "plunge" and me.ride_hit) or not boxes_touch(me.lance_box(), other.hurtbox()):
            return
        way_x = me.ride_way()[0]
        away = math.copysign(1, way_x if abs(way_x) > 0.1 else other.x - me.x)
        point = ((me.x + other.x) / 2 + away * 10, other.middle()[1])
        plunge, fast = me.special == "plunge", me.ride >= w.pierce_speed
        damage = w.plunge_damage if plunge else w.pierce_damage if fast else w.bump_damage
        me.ride_hit = True
        if other.flip:                               # nothing gets through this shield
            self._event("block", *point, other)
            if plunge:
                self._bounce(me, 0.0)
            return
        if (other.blocking and (me.x - other.x) * other.facing >= 0
                and me.ride and me.on_ground and other.on_ground and not me.track):
            self._grind(me, other, damage, point)
            return
        if other.blocking and (plunge or (me.x - other.x) * other.facing >= 0):
            other.health -= damage * BLOCKED_DAMAGE
            other.guard = max(0.0, other.guard - (0.5 if fast or plunge else 0.2))
            other.guard_broken = other.guard == 0
            other.vx = away * 260
            self._event("block", *point, other, damage * BLOCKED_DAMAGE)
            self._bounce(me, w.dive_blocked if plunge else w.blocked_time)
            return
        damage *= other.hurt
        other.health -= damage
        carried = fast and other.firm < HOLD
        self._event("pierce" if carried else "hit", *point, other, damage)
        if other.steaming:
            self._bounce(me, 0.25)
            return
        if other.firm >= (TRIP if plunge else HOLD if fast else HIT):    # the lance goes past him
            return
        if plunge:
            standing = other.on_ground
            self._stop(other, 0.0 if standing else 0.35, TRIP)
            if standing:                             # knocks him over
                other.on_ground, other.angle, other.down_timer = True, -0.1 * me.facing, 0.55
            self._bounce(me, 0.0)
            return
        self._stop(other, 0.25, HOLD if fast else HIT)
        if fast:
            me.skewer = True
        else:
            other.vx, other.vy = away * 560.0, -230.0

    def _grind(self, me, other, damage, point):
        """The lance pushes against a block, which slows him down until he stops. If the block
        ends before that, the lance goes through."""
        w, way = me.spec.wheel, me.facing
        if not me.grinds:
            me.grinds = True
            other.health -= damage * BLOCKED_DAMAGE
            other.guard = max(0.0, other.guard - 0.2)
            self._event("block", *point, other, damage * BLOCKED_DAMAGE)
        elif me.ride % 55 < w.grind_loss * DT:       # sparks fly at the tip
            self._event("grind", me.x + way * 78, me.y - 38, other)
        me.ride_hit = False
        me.ride -= w.grind_loss * DT
        other.guard = max(0.0, other.guard - 0.3 * DT)
        other.guard_broken = other.guard == 0
        # Both slide on slowly, but nobody gets pushed into the spikes.
        half, push = other.half_size()[0], me.ride * w.grind_push
        x, edge = other.x + way * push * DT, SPIKE_WIDTH + half
        if edge <= other.x <= WIDTH - edge:
            other.x = min(max(x, edge), WIDTH - edge)
        other.vx = 0.0
        me.x = other.x - way * (72 + half)
        if me.ride < w.end_speed + w.floor_loss * DT:
            self._bounce(me, w.grind_time)

    def _bounce(self, me, stun_time):
        """The lance hit something that does not give way."""
        way_x = me.ride_way()[0]
        back = -math.copysign(1, way_x if abs(way_x) > 0.1 else me.facing)
        self._stop(me, stun_time)
        me.lifted = True
        me.vx, me.vy = back * 200.0, -260.0

    def _slam(self, me):
        """The end of the way for whoever hangs on the lance."""
        other = self.robots[1 - self.robots.index(me)]
        way_x, way_y = me.ride_way()
        damage = me.spec.wheel.slam_damage * other.hurt
        other.health -= damage
        x, y = me.place([(74, -40)])[0]
        self._event("slam", min(max(x, 6), WIDTH - 6), min(max(y, 6), FLOOR - 6), other, damage)
        self._stop(other, 0.40, HOLD)
        other.vx, other.vy = -way_x * 40.0, -120.0
        self._stop(me, 0.0)
        self._set_special(me, "wedge")
        me.vx = me.vy = 0.0
        me.y = min(me.y, FLOOR - 6.0)                # above the spikes

    def _start_plunge(self, me):
        """Off the ceiling or sideways off a wall, and he starts to spin around his lance. From
        the ceiling he aims down, from a wall sideways."""
        w = me.spec.wheel
        way_x, way_y = me.ride_way()
        from_wall = way_y * me.facing                # 1 or -1: away from it, 0 on the ceiling
        me.vx = way_x * me.ride * 0.35 + from_wall * w.leap_x
        me.vy = -abs(from_wall) * w.leap_y
        me.dive = math.pi / 2
        if abs(from_wall) > 0.5:
            me.facing = 1 if from_wall > 0 else -1   # turns his back to the wall
            me.angle = 0.0
            me.dive = w.leap_dive if from_wall > 0 else math.pi - w.leap_dive
        self._end_ride(me)
        me.dive_hold = 0.0
        me.special = "tip"
        me.special_time = 0.0
        me.ride_hit = False
        me.on_ground = me.jumping = False

    def _aim_dive(self, me, turn, help_turn, action):
        """The arrows turn the lance: left and right to that side, down points it to the ground.
        A tap turns it a little, holding the arrow turns it faster and faster. Without an arrow
        it slowly follows the enemy. It hardly ever points up."""
        w = me.spec.wheel
        if action.move or action.down:
            me.dive_hold += DT
            turn *= min(1.0, w.aim_slow / w.aim_turn + me.dive_hold / w.aim_time)
            way = math.pi / 2 - action.move * (math.pi / 4 if action.down else DIVE_LIMIT)
        else:
            me.dive_hold = 0.0
            other = self.robots[1 - self.robots.index(me)]
            if other.special == "mist":              # nobody to see there
                return
            x, y = me.middle()
            to_x, to_y = other.middle()
            turn = help_turn
            way = math.atan2(to_y - y, to_x - x)
            if way < -math.pi / 2:                   # up on the left side
                way += 2 * math.pi
            way = min(max(way, math.pi / 2 - DIVE_LIMIT), math.pi / 2 + DIVE_LIMIT)
        me.dive = approach(me.dive, way, turn * DT)

    def _pull_in(self, me, other):
        """The wind of the drill pulls the enemy towards him."""
        w = me.spec.wheel
        gap = me.x - other.x
        if (abs(gap) >= w.twist_reach or other.unstoppable or other.flip or other.ride
                or other.climb or other.untouchable):
            return
        pull = w.twist_pull * (1 - 0.6 * abs(gap) / w.twist_reach) * DT
        if other.steaming or other.blocking:         # too heavy, or stands firm
            pull *= 0.4
        half = other.half_size()[0]
        x = other.x + math.copysign(min(pull, abs(gap)), gap)
        other.x = min(max(x, half), WIDTH - half)

    def _plunge(self, me, other):
        w = me.spec.wheel
        if me.special in ("tip", "plunge"):
            self._pull_in(me, other)
        if me.special == "wedge":                    # pulls it out and jumps back
            me.vx, me.vy, me.spin = 0.0, -GRAVITY * DT, 0.0
            if me.special_time >= w.wedge_time:
                way_x = me.ride_way()[0]
                me.special = None
                me.lifted = True
                me.vx, me.vy = -way_x * 240.0, -200.0
                me.spike_timer = max(me.spike_timer, 0.8)    # the spikes let him out
            return
        if me.special == "tip":                      # whirls in the air, the lance comes down
            me.vy = approach(me.vy, 40, 1000 * DT) - GRAVITY * DT
            if me.special_time >= w.plunge_ready:
                self._set_special(me, "plunge")
        if me.special == "plunge":                   # faster and faster
            fast = min(w.plunge_speed, 250 + 7000 * me.special_time)
            me.vx, me.vy = math.cos(me.dive) * fast, math.sin(me.dive) * fast - GRAVITY * DT
            me.drop_timer = 2 * DT                   # through the platforms
            half = me.half_size()[0] + 2
            if (me.special_time >= w.dive_time
                    or me.x < half and me.vx < 0 or me.x > WIDTH - half and me.vx > 0):
                self._set_special(me, None)          # out of breath, or at the other wall
                me.lifted = True
                me.vx, me.vy = me.vx * 0.25, -160.0
                return
            if me.middle()[1] > FLOOR - 62:          # nobody there: the lance sticks in the ground
                self._set_special(me, "stuck")
                self._event("fall", me.x, FLOOR - 6, me)
        if me.special == "stuck":
            me.vx, me.vy = 0.0, -GRAVITY * DT
            if me.special_time >= w.stuck_time:
                me.special = None
                me.lifted = True
                me.vy = -260.0

    def _whirl(self, me, other):
        s = me.spec.special
        if me.special == "wind":
            if me.special_time < s.ready_time:
                return
            self._set_special(me, "whirl")
            me.whirl_hits = 0
        if me.special_time >= s.spin_time:
            me.special = None
            me.stun = s.dizzy_time
            return
        # One chance to hit in every part of the spin.
        part = int(me.special_time / s.hit_every)
        if part < me.whirl_hits:
            return
        wide = me.spec.width / 2 + s.reach
        if not boxes_touch(me._box(-wide, -64, wide, -18), other.hurtbox()):
            return
        me.whirl_hits = part + 1
        away = 1 if other.x >= me.x else -1
        point = (me.x + other.x) / 2 + away * 10, other.middle()[1]
        if other.flip:
            self._event("block", *point, other)
            return
        if other.blocking and -away * other.facing >= 0:
            other.health -= s.damage * BLOCKED_DAMAGE
            other.guard = max(0.0, other.guard - s.damage / 60)
            other.guard_broken = other.guard == 0
            other.vx = away * 120
            self._event("block", *point, other, s.damage * BLOCKED_DAMAGE)
            return
        damage = s.damage * other.hurt
        other.health -= damage
        self._event("hit", *point, other, damage)
        if other.firm >= HIT:
            self._push(other, away * s.knockback)
            return
        self._stop(other, s.stun_time)
        other.vx, other.vy = away * float(s.knockback), -s.knockback * 0.4

    # ---- roll, hook, slide and flash ----

    def _start_roll(self, me, way, down=False):
        me.slides += 1
        me.roll_down = down
        me.roll_way = way
        me.roll = me.roll_length
        me.roll_wait = me.spec.roll.cooldown
        me.spin = 0.0
        if me.spec.water or me.bowling:
            me.facing = way
            me.has_lifted = False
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
        """She pirouettes through the enemy and knocks him over."""
        if other.untouchable or not overlap(me.body(), other.body()):
            return
        me.has_lifted = True
        if other.flip:                               # nothing gets through this shield
            self._event("block", *other.middle(), other)
        elif other.blocking and (me.x - other.x) * other.facing >= 0:
            # A block stops her. She bounces off, open for a counterattack.
            self._stop(me, me.spec.roll.blocked_time)
            me.lifted = True                         # lands on her feet, from near and from far
            me.vx = 160 * (1 if me.x >= other.x else -1)
            me.vy = -120.0
            self._event("bounce", (me.x + other.x) / 2, other.y - 50, me)
        elif other.firm < TRIP:
            s, way = me.spec.roll, me.roll_way if me.roll_way in (-1, 1) else math.copysign(1, other.x - me.x)
            self._event("trip", (me.x + other.x) / 2, other.y - 30, other)
            standing = other.on_ground
            self._stop(other, 0.0 if standing else s.trip_time, TRIP)
            if standing:
                other.angle = 0.1 * way
                other.down_timer = s.trip_time

    def _set_special(self, me, stage):
        me.special = stage
        me.special_time = 0.0

    def _start_special(self, me):
        stages = {Hook: "aim", Slide: "coil", Flash: "glow", Updraft: "crouch", Cloud: "brew",
                  Whirl: "wind", Ink: "gulp", Thorns: "sprout", Flurry: "heat", Gust: "inhale"}
        self._set_special(me, stages[type(me.spec.special)])
        me.special_wait = me.spec.special.cooldown
        me.charge = me.surge = None                  # using it gives up a charge

    def _during_special(self, me, action):
        """Walking and ducking while the hook or slide is going on."""
        if me.special == "mist":                     # floats, up and down as well
            s = me.spec.special
            me.spin = 0.0
            me.vx = approach(me.vx, action.move * s.mist_speed, 5000 * DT)
            me.vy = (action.down - action.jump) * 0.7 * s.mist_speed - GRAVITY * me.spec.weight * DT
            if action.down:
                me.drop_timer = 2 * DT               # through the platforms
            return
        if (me.special in ("gulp", "spray") and action.jump and me.on_ground and not me.glue
                and not me.blocking):                # he can jump or take off meanwhile
            me.vy = -me.spec.jump_power
            me.jumping = True
            me.on_ground = False
        if me.special in ("hang", "drop"):           # he steers towards the enemy
            speed = max(me.spec.walk_speed, me.leap) * self._glue_walk(me)     # no faster than before it
            me.vx = approach(me.vx, action.move * speed, 1500 * me.spec.grip * DT)
            me.duck = approach(me.duck, 0, DT / DUCK_TIME)
            if action.down:
                me.drop_timer = 2 * DT               # through the platforms
            return
        if me.special == "heat":                     # the last moment to turn around
            me.facing = action.move or me.facing
        if me.special in ("heat", "beat") and not me.on_ground:      # hovers
            me.jumping = False
            me.duck = approach(me.duck, 0, DT / DUCK_TIME)
            me.vx = approach(me.vx, action.move * 50, 1500 * DT)
            me.vy = approach(me.vy, me.spec.special.sink, 5000 * DT) - GRAVITY * DT
            return
        sliding = me.special == "slide"
        me.duck = approach(me.duck, sliding, DT / DUCK_TIME)
        if sliding:
            return
        if me.special == "tip":                      # he can steer a little
            me.vx = approach(me.vx, action.move * 260, 650 * DT)
            self._aim_dive(me, me.spec.wheel.aim_turn, me.spec.wheel.aim_help, action)
            return
        if me.special == "plunge":
            self._aim_dive(me, me.spec.wheel.dive_turn, me.spec.wheel.dive_help, action)
            return
        speed = me.spec.walk_speed
        if me.on_ground:
            speed *= (0.5 if me.special in ("gulp", "spray", "beat") else 0.4 if me.special in ("aim", "glow", "brew", "wind")
                      else 0.8 if me.special in ("whirl", "thorns") else 0)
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
                me.passing = me.burned = False       # nobody stunned or hurt yet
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
        if not lit or me.passing or other.untouchable:
            return
        shielded = (other.flip or other.blocking and (other.ride or (x - to_x) * other.facing >= 0))
        if shielded:
            me.passing = me.burned = True
            self._event("block", to_x, to_y, other)
            return
        # It hurts everybody, once per flash.
        damage, me.burned = 0 if me.burned else s.damage, True
        other.health -= damage
        # Who looks at it turns to stone. It stops everything but steam, vines and whirl.
        if looking and other.firm < BREAK:
            me.passing = True
            self._stop(other, s.stun_time, BREAK)
            other.stone = s.stun_time
            other.vx = math.copysign(s.knockback, to_x - x)
            other.vy = -s.knockback * 0.4
            self._event("flash", to_x, to_y - 20, other, damage)
        elif damage:
            self._event("hit", to_x, to_y - 20, other, damage)
            if other.steaming:
                self._push(other, math.copysign(s.knockback, to_x - x))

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
            me.carrying = math.hypot(to_x - x, down) <= s.reach and not (blocked or other.untouchable)
            self._event("jump", me.x, me.y, me)
            if me.carrying and other.flip:
                me.carrying = False
                self._event("block", to_x, to_y, other)
            if me.carrying:
                damage = s.damage * other.hurt
                other.health -= damage
                me.carrying = other.firm < HOLD
                self._event("lift" if me.carrying else "hit", to_x, to_y, other, damage)
            if me.carrying:
                self._stop(other, s.stun_time, HOLD)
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
            shot = SimpleNamespace(x=x, y=y, box=lambda: hook)
            if self._knocked_away(other, shot):      # it is a shot like any other
                self._set_special(me, "back")
            elif boxes_touch(hook, other.hurtbox()):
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
        """It stops nearly everything, and no block keeps it off. Only a flip does."""
        s = me.spec.special
        damage = s.damage * other.hurt
        if self._shielded(me, other, damage, (me.hook_x, me.hook_y), True):
            self._set_special(me, "back")
            return
        other.health -= damage
        self._event("hook", me.hook_x, me.hook_y, other, damage)
        if other.firm >= BREAK:                      # tears himself off the hook
            self._set_special(me, "back")
            return
        self._stop(other, s.hold_time, BREAK)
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
        me.passing = True
        damage = s.damage * other.hurt
        other.health -= damage
        self._event("trip", *point, other, damage)   # no block stops the slide, but the shield stays full
        if other.firm >= TRIP:
            return
        if not other.on_ground:
            self._stop(other, s.trip_time, TRIP)
            return
        self._stop(other, 0.0, TRIP)
        other.on_ground = True
        other.angle = -0.1 * me.facing               # the feet slip away, down it goes
        other.down_timer = s.trip_time

    def _stop(self, r, stun_time, kind=HIT):
        """Interrupt whatever a robot is doing. What lasts goes on if he is knocked over or held."""
        if r.unbreakable or r.unstoppable and kind < BREAK:
            return
        goes_on = r.special if r.lasting and TRIP <= kind <= HOLD else None
        r.lifted = r.lifted or r.on_ground and r.angle != 0
        r.attack_time = None
        r.special = goes_on
        r.roll = 0.0
        r.fly = 0.0
        r.charge = r.surge = None
        r.blocking = False
        r.jumping = r.swift = False
        r.leak = 0.0
        r.flip = 0.0
        r.down_timer = 0.0
        r.climb = 0
        r.teleport = 0.0
        r.rev = r.ride = r.track = 0.0
        r.skewer = False
        if r.buried:                                 # the hit gets him out
            r.buried = r.stun = 0.0
            r.bury_wait = self._other(r).spec.stomp.bury_wait
        if r.bubble:                                 # it bursts, and he is free again
            r.bubble = r.stun = 0.0
            self._event("splash", *r.middle(), r)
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
        elif r.special == "wedge":
            turn = 0.0
        elif r.special in ("tip", "plunge", "stuck"):       # the lance points down
            away = math.remainder(r.dive - (math.pi if r.facing < 0 else 0) - r.angle, 2 * math.pi)
            if abs(away) > 3:                        # it points up: the lance swings outwards
                away = -r.facing * abs(away)
            turn = approach(0, away, (9 if r.special == "tip" else 20) * DT)
        elif r.special == "slide" or r.lifted or r.roll or r.rising or r.climb or r.bubble:    # these quickly get upright
            turn = approach(r.angle, 0, 3 * STAND_UP * DT) - r.angle
        elif r.flip:
            turn = r.flip * min(1, DT / r.flip_time)
            r.flip = r.flip - turn if r.flip_time > DT else 0.0
            r.flip_time = max(0.0, r.flip_time - DT)
        r.angle = math.remainder(r.angle + turn, 2 * math.pi)
        r.y += r.half_size()[1] - before

    def _move(self, r):
        if r.ride and self._ride(r):
            return
        old_y = r.y
        self._rotate(r)
        if r.climb:
            half, tall = r.half_size()[0], 2 * r.half_size()[1]
            r.x = half if r.climb < 0 else WIDTH - half
            r.y = min(max(r.y + r.vy * DT, tall), FLOOR - 30.0)
            return
        half, half_height = r.half_size()
        was_in_air = not r.on_ground
        r.jumping = r.jumping and r.vy < 0
        # Holding jump gives the full height, letting go early cuts it short.
        cut_short = r.jumping and not r.jump_held
        falling = r.vy
        # Nobody floats while stunned, or hits would keep her in the air for too long.
        weight = r.spec.weight if r.stun == 0 else 1
        r.vy += GRAVITY * weight * (SHORT_JUMP if cut_short else 1) * DT
        lifts = (r.spec.water is not None and r.jump_held and was_in_air and r.tank > 0
                 and r.stun == 0 and r.down_timer == 0 and not r.glue)     # also on a wave
        if r.roll and was_in_air and not r.rushing and not lifts and not r.bowling:    # level in the air
            r.vy = 0.0 if r.roll_way or r.spec.leap else (1 if r.roll_down else -1) * r.spec.roll.speed
        if r.fly:
            r.vy = approach(falling, -r.spec.fly.speed, r.spec.fly.lift * DT)
        if lifts:
            r.tank = max(0.0, r.tank - DT / r.spec.water.tank_time)
            if falling > -r.spec.water.lift_speed:
                r.vy = approach(falling, -r.spec.water.lift_speed, r.spec.water.lift * DT)
        elif r.spec.water and r.on_ground:
            r.tank = min(1.0, r.tank + DT / r.spec.water.fill_time)
        if r.bubble:
            r.vy = approach(falling, -75, 1600 * DT)
            r.vx = approach(r.vx, 0, 200 * DT)
        if r.rising:                                 # carried by a tornado
            r.vy, r.rising = -r.rising, 0.0
        # Jets swivel to point at the ground, so they also work during a flip.
        r.jets_on = (r.spec.jet_fall_speed > 0 and r.jump_held and was_in_air
                     and r.vy > 0 and r.stun == 0 and not r.rushing) or r.fly > 0 or lifts
        if r.jets_on and not lifts:
            r.vy = min(r.vy, max(r.spec.jet_fall_speed, falling - JET_BRAKE * DT))
        if r.hurl:
            r.hurl = max(0.0, r.hurl - DT)
            way = math.copysign(1, r.hurl_to - r.x)
            if abs(r.hurl_to - r.x) > HURL_SPEED * DT and r.hurl:
                r.vx = way * max(HURL_SPEED, r.vx * way)
            else:                                    # out of reach
                r.hurl = 0.0
                if r.on_ground:
                    r.vx *= 0.3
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
        # Holding down in the air: he does not land on a platform, but falls through.
        through = was_in_air and r.down_held and r.stun == 0 and r.down_timer == 0
        if r.drop_timer == 0 and not through and not (r.jets_on and r.spec.floats_through):
            for left, right, y in PLATFORMS:
                if old_y <= y <= r.y and left < r.x + half and r.x - half < right:
                    ground = y
        if ground is not None:
            r.y, r.vy, r.on_ground = float(ground), 0.0, True
            r.jets_on, r.blown, r.swift, r.leak = False, 0, False, 0.0
            r.can_double_jump = r.spec.double_jump > 0 or (
                r.spec.fly is not None and (r.roll_wait == 0 or r.rushing))
            r.fly = 0.0
            r.grip_left = r.spec.climb.grip_time if r.spec.climb else 0.0
            r.can_air_roll = not isinstance(r.spec.roll, Rush)
            r.flip = 0.0
            if was_in_air:
                self._land(r)

    def _land(self, r):
        r.spin = 0.0
        if abs(r.angle) <= SAFE_ANGLE or r.special == "slide" or r.unstoppable or r.lasting or r.lifted or r.roll:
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
        if any(r.special == "slide" and r.passing or r.special == "wedge" or r.track or r.skewer
               for r in self.robots):
            return                                   # sliding through the enemy, or see _joust
        if not overlap(a.body(), b.body()):
            a.inside = b.inside = False
            for r in self.robots:
                r.passing = r.passing and not r.bowling
            return
        for r in self.robots:
            if r.bowling and r.passing:              # the boulder rolls over him
                r.inside = True
                return
            if r.special == "mist":                  # so does a cloud
                r.inside = True
                return
            if r.roll and not r.rushing and r.spec.roll.trip_time:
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
                if me.spec.throw:
                    if me.armed:
                        me.sais.append(Sai(me))
                    continue
                if me.attack.shots > 1:
                    self._summon(me)
                else:
                    self.bullets.append(Bullet(me))
        flying = []
        for b in self.bullets:
            other = self.robots[1 - self.robots.index(b.owner)]
            if self._knocked_away(other, b):
                continue
            if boxes_touch(b.box(), other.hurtbox()):
                self._hit(b.owner, other, b)
                continue
            if b.wait > 0:
                b.wait -= DT
                if b.wait <= 0:                      # now it flies, straight at him
                    self._turn(b, other, math.pi)
                flying.append(b)
                continue
            if b.attack.homing:
                self._follow(b, other)
            step = b.attack.bullet_speed * b.pace * DT
            if b.owner.spec.water and b.attack is b.owner.spec.special.shot:
                fall = b.owner.spec.special.drop_fall * DT * DT      # ink falls
                far = math.hypot(b.way[0] * step, b.way[1] * step + fall)
                b.way = b.way[0] * step / far, (b.way[1] * step + fall) / far
                b.pace, step = b.pace * far / step, far
            b.x += b.way[0] * step
            b.y += b.way[1] * step
            b.left -= step
            low = FLOOR - b.half - 3.0
            if b.attack.homing and b.y > low:        # glides along the ground, not into it
                b.y = low
                if b.way[1] > 0:
                    ahead = b.way[0] if abs(b.way[0]) > 0.2 else other.x - b.x
                    b.way = math.copysign(1.0, ahead), 0.0
            if b.loop:                               # nor does the tight curve leave the arena
                b.x = min(max(b.x, b.half + 3.0), WIDTH - b.half - 3.0)
                b.y = max(b.y, b.half + 3.0)
            in_platform = not b.owner.spec.shoots_through and any(
                left < b.x < right and y < b.y < y + 14 for left, right, y in PLATFORMS)
            if b.left > 0 and 0 < b.x < WIDTH and 0 < b.y < FLOOR and not in_platform:
                flying.append(b)
        self.bullets = flying

    def _summon(self, me):
        """Small shots appear above him in a row and hover for a moment. The one farthest from the
        enemy leaves first, so they arrive together, no matter which way he looks."""
        s, enemy, row = me.attack, self._other(me).x, []
        for k in range(s.shots):
            shot = Bullet(me)
            side = k - (s.shots - 1) / 2
            (shot.x, shot.y), = me.place([(12 + 34 * side, -122 + 9 * abs(side))])
            shot.y = max(shot.y, 12.0)
            row.append(shot)
        for k, shot in enumerate(sorted(row, key=lambda shot: -abs(shot.x - enemy))):
            shot.wait = s.hover_time + s.hover_gap * k
        self.bullets += row

    def _follow(self, shot, other):
        """The magic ball flies a curve towards the enemy. If he is behind it and there is
        no room for the curve below, it turns around over the top. Thrown away from him, it
        first comes back in a tight curve. The longer it follows him, the less it turns."""
        s = shot.attack
        left = (s.homing_end - shot.followed) / (s.homing_end - s.homing_full)
        most = s.homing * min(1.0, max(0.0, left)) * DT
        x, y = other.middle()
        now = math.atan2(shot.way[1], shot.way[0])
        turn = math.remainder(math.atan2(y - shot.y, x - shot.x) - now, 2 * math.pi)
        if shot.loop is None:
            shot.loop = (-1 if shot.way[0] >= 0 else 1) if abs(turn) > math.pi / 2 else 0
        if abs(turn) < 0.12:
            shot.loop = 0
        if shot.loop:
            now += shot.loop * shot.attack.loop * DT
            shot.way = math.cos(now), math.sin(now)
            return
        shot.followed += DT
        room = 2 * shot.attack.bullet_speed / shot.attack.homing
        if abs(turn) <= math.pi / 2 or other.special == "mist":
            shot.over = 0
        elif not shot.over and shot.y + room > FLOOR:
            shot.over = -1 if shot.way[0] >= 0 else 1
        if shot.over:
            now += shot.over * most
            shot.way = math.cos(now), math.sin(now)
        else:
            self._turn(shot, other, most)

    def _turn(self, shot, other, most):
        """Turn a shot towards the enemy, but not further than this."""
        if other.special == "mist":                  # nobody to see there
            return
        x, y = other.middle()
        now = math.atan2(shot.way[1], shot.way[0])
        turn = math.remainder(math.atan2(y - shot.y, x - shot.x) - now, 2 * math.pi)
        now += min(max(turn, -most), most)
        shot.way = math.cos(now), math.sin(now)

    def _knocked_away(self, r, shot):
        """Do his whirl, vines, shock wave or flames keep this shot away from him?"""
        if r.burst and math.dist(r.middle(), (shot.x, shot.y)) < r.spec.roll.boulder.burst_reach:
            self._event("block", shot.x, shot.y, r)
            return True
        if r.special == "beat" and boxes_touch(shot.box(), r.flame_box(r.flame_far)):
            self._event("block", shot.x, shot.y, r)          # his fists and flames, only in front
            return True
        if r.special == "thorns" and math.dist(r.middle(), (shot.x, shot.y)) < r.spec.special.guard_reach:
            self._event("block", shot.x, shot.y, r)
            return True
        if r.special != "whirl":
            return False
        wide = r.spec.width / 2 + r.spec.special.reach
        if not boxes_touch(shot.box(), r._box(-wide, -r.spec.height, wide, 0)):
            return False
        self._event("block", shot.x, shot.y, r)
        return True

    def _hit(self, me, other, bullet=None, whack=None):
        s, charge = ((bullet.attack, bullet.charge) if bullet else
                     (whack, 0.0) if whack else (me.attack, me.attack_charge))
        damage = s.damage * (1 + (s.charge_damage - 1) * charge) * other.hurt
        if me.spec.throw and not bullet and not me.armed:
            damage *= me.spec.throw.bare_hands
        cut = me.cutting and not bullet
        if cut:                                      # a flip uses up the mark as well
            other.marked = 0.0
        knockback = s.knockback * (1 + (CHARGE_PUSH - 1) * charge)
        up = 0.4 * knockback
        if bullet and me.spec.water and s is me.spec.water.loose:
            knockback, up = me.spec.water.throw(charge)      # the same as when he rides on it
        if bullet:                                   # push along with the bullet
            away = math.copysign(1, bullet.way[0])
            point = (bullet.x, bullet.y)
            in_front = away * other.facing <= 0
        else:
            me.attack_landed = me.attack_landed or not whack
            # Push away from the attacker, which may be hitting upside down.
            away = me.facing if me.x == other.x else math.copysign(1, other.x - me.x)
            point = ((me.x + other.x) / 2 + away * 10, other.y - 50)
            in_front = (me.x - other.x) * other.facing >= 0
        if other.flip:                               # nothing gets through this shield
            self._event("block", *point, other)
            return
        # A block does not protect the back, and not against the ninja bot's hit on a marked enemy.
        blocked = other.blocking and in_front and not cut
        if blocked:
            damage_left = damage * BLOCKED_DAMAGE
            other.health -= damage_left
            other.vx = away * knockback * 0.35
            if bullet and me.spec.water and s is me.spec.water.loose:
                self._shove(other, away, me.spec.water.wave_shove * (1 + 0.3 * bullet.charge))
            # A full charge does not get through either, but the shield is empty after it.
            other.guard = 0.0 if charge == 1 else max(0.0, other.guard - damage / 60)
            other.guard_broken = other.guard == 0
            self._event("break" if charge == 1 else "block", *point, other, damage_left)
            return
        other.health -= damage
        if me.spec.water and bullet and s is me.spec.special.shot:
            other.glue = me.spec.special.glue_time
            self._event("glue", *point, other, damage)
            return
        self._event("hit", *point, other, damage)
        if cut:
            other.bleeding = me.spec.throw.bleed_times * me.spec.throw.bleed_every
        if me.spec.throw and bullet:
            other.marked = me.spec.throw.mark_time
        trap = bool(me.spec.water and bullet and bullet.bubble and other.bubble_wait == 0)
        kind = HOLD if trap else HIT
        if other.firm >= kind:
            self._push(other, away * knockback)
            return
        if other.charge is not None or (other.attack is other.spec.heavy
                                        and other.attack_phase in ("windup", "active")):
            self._event("cancel", *point, other)
        self._stop(other, s.stun_time, kind)
        first, other.hit_lately = other.hit_lately == 0, COMBO_TIME
        close = not bullet or s.bullet_growth > 0    # ring beams are close hits, too
        if first and close and me.attack_time is not None and me.attack is s:
            # Finish the move sooner. After a miss or a block it takes the full time.
            left = s.windup_time + s.hit_time + s.recover_time - me.attack_time
            me.attack_pace = max(1.0, left / (s.stun_time - HIT_ADVANTAGE))
        other.vx = away * knockback
        other.vy = -up
        if trap:
            self._trap(me, other, charge)

    def _spikes(self, r):
        half = r.half_size()[0]
        left = r.x - half < SPIKE_WIDTH
        right = r.x + half > WIDTH - SPIKE_WIDTH
        if r.y < FLOOR - 4 or r.spike_timer > 0 or r.untouchable or not (left or right):
            return
        if r.skewer or r.ride and r.ride >= r.spec.wheel.stick_speed:
            return                                   # rolls right over them
        if r.stun > 0 and self._other(r).special == "beat":
            return                                   # the punches hurt enough, spikes only after them
        damage = SPIKE_DAMAGE * r.hurt
        r.health -= damage
        r.spike_timer = SPIKE_COOLDOWN
        self._event("spike", r.x, r.y - 15, r, damage)
        if r.firm >= HIT:                            # it is a hit like any other
            self._push(r, 380.0 if left else -380.0)
            return
        self._stop(r, 0.2)
        for enemy in self.robots:                    # spikes tear it off the hook
            if enemy is not r and enemy.special == "pull":
                self._set_special(enemy, "back")
        r.vx = 380 if left else -380
        r.vy = -420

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
