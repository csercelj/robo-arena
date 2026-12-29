"""Play Robo Arena. Start it with: python play.py
Press 1 to 9 to fight the hammer, blade, gun, ring, ninja, knight, squid, old or boxer bot, 0 for the oven bot, and C to
change your own robot. To practice, press the same number again: the enemy stands still, then he
blocks all the time, then he fights again.
Press B to let both robots fight by themselves, and B again to take over.
Run watch.bat to see both trained robots fight.
"""
import math
import sys
import time
import tkinter as tk

from arena import (Action, Arena, CHARGE_WINDUP, DT, DUCK_HEIGHT, FLOOR, GRAVITY, GUARD_USE, KNIGHT, NINJA, PLATFORMS, ROBOTS, SPIKE_WIDTH, SQUID,
                   Thorns, Updraft, WIDTH)

# Change the keys here. Names are tkinter key names in lower case.
# The right hand moves on the arrows, the left hand fights.
KEYS = dict(left="left", right="right", jump="up", down="down", stab="d", heavy="s",
            block="a", special="space", spin_left="q", spin_right="e")
FULL_HELP = "F11 full screen, V win rates"
DOUBLE_TAP = 0.3       # seconds between two presses that count as a double press
DASH_WAIT = 0.45       # seconds a double press waits until the robot is free
HELP = ["Arrows move   D stab/shoot   S heavy (hold)   A block   Space special   Q/E spin",
        "0-9 choose enemy (again: stands still, blocks)   C your robot   B bots only   Enter restart   Esc quit",
        "Down (twice, or in the air): through platforms   Hammer: left/right twice charges, up twice flies   "
        "Gun: down + left/right rolls   Ring: arrow twice dashes   Old: down + left/right rolls, down stops   Boxer: in the air S stomps, D spins",
        "Ninja: down twice teleports, up/down climbs   Knight: down spins up, down again races   "
        "Squid: hold up rises, hold down + left/right, let go: surfs   "
        "Boxer: down jumps, up dodges, left/right twice steps   Oven: left/right twice slides on oil, S throws, S again: explosion that carries him, D lights everything, hold Space: oil wind, through fire a flamethrower"]
# One entry per robot, in the order of ROBOTS.
COLORS = ["#4A86BF", "#27A35A", "#CF4540", "#FFC2E2", "#6BEF1F", "#FACC15", "#8E5BE8", "#B9CC8A", "#B8683A", "#FF8A1E"]
COAL, COAL_MID, COAL_DARK, LID, LID_DARK = "#33363E", "#24262C", "#0C0D10", "#A8432B", "#74291A"
COPPER_DARK, COPPER_MID, COPPER_LIGHT = "#2E1408", "#7A3F20", "#F0B48C"
IRON, IRON_MID, IRON_LIGHT, IRON_DARK = "#8B95A3", "#58616E", "#E8EDF3", "#15181E"
BLUE_DARK, BLUE_MID, BLUE_LIGHT = "#14293F", "#315F8C", "#9CC3E6"
GREEN_DARK, GREEN_MID, GREEN_LIGHT = "#0B3D24", "#1B7A43", "#7FD8A0"
RED_DARK, RED_MID, RED_LIGHT = "#451010", "#96302C", "#F5A199"
PINK_DARK, PINK_MID, PINK_LIGHT = "#4A1238", "#E07DB4", "#FFF0F8"
NINJA_DARK, NINJA_MID, NINJA_LIGHT = "#123F05", "#3FA80F", "#D2FFB0"
NINJA_STEEL, NINJA_SHADE, NINJA_BRIGHT, NINJA_DEEP, NINJA_EDGE = "#46524E", "#2C3633", "#6C7B75", "#2F7D14", "#0C1210"
PIT, INFRARED, GRIP = "#170507", "#FF2A1F", "#6B4FA0"     # his face, his eyes and his belt
METAL, METAL_DARK = "#E3E7ED", "#A9B3C2"
GOLD_DARK, GOLD_MID, GOLD_LIGHT, GLOW = "#4D3903", "#C08F08", "#FFF1A8", "#FFF6D0"
VIO_DARK, VIO_MID, VIO_LIGHT, SKIN = "#2A1454", "#6439B0", "#DCCBFF", "#CDB8F5"
TANK, TANK_LOW, INK = "#35306E", "#29235A", "#1B1233"
INK_SIGN = "#B892FF"
CUT, CUT_LIGHT = "#FF3B2E", "#FFD9CF"      # the mark of the ninja bot, and his blade for a marked enemy
BLOOD = "#D8342B"
FLAME_SIGN = "#FF9A4A"
OLD_BODY, OLD_MID, OLD_LIGHT, OLD_DARK = "#B7B8AD", "#7E8078", "#F1F1E8", "#262A28"
MOSS, MOSS_MID, MOSS_DARK, MAGIC = "#72C93C", "#4A9428", "#1B3D10", "#7DF0B0"
# The old bot's cracks: how broken he is when one starts, how thick it is, and its lines.
CRACKS_FROM = 0.5                                      # share of his health
OLD_FACE_CRACK = 3.0, [(27, -101), (31, -94), (26, -88), (31, -80), (28, -75)], [(26, -88), (21, -86)]
OLD_CRACKS = (
    (0.00, 3.0, [(17, -50), (10, -47), (12, -42), (4, -39), (6, -36)], [(12, -42), (15, -38)]),
    (0.25, *OLD_FACE_CRACK),
    (0.45, 3.0, [(-23, -46), (-16, -49), (-14, -42), (-6, -45), (-3, -38)], [(-14, -42), (-18, -37)]),
    (0.60, 3.0, [(6, -36), (9, -31), (2, -28), (3, -24)], [(-3, -38), (-7, -31), (-3, -25)]),
    (0.70, 2.8, [(37, -64), (34, -69), (40, -72)], [(21, -70), (14, -66), (8, -70), (2, -64)]),
)
OLD_ARM_CRACKS = (                                     # along his arm, from the shoulder
    (0.12, 2.6, [(15, -7), (18, -2), (13, 1), (17, 6)]),
    (0.50, 2.6, [(18, -2), (25, 0), (29, -5)], [(6, 6), (3, 1), (7, -3)]),
)
# The gun bot's glass: below which share of his health each crack and each hole is there.
GLASS_CRACKS = (
    (0.85, [(14.6, -76), (11, -75), (9.5, -78), (6, -77)]),
    (0.85, [(11, -75), (10.5, -71.5), (12.5, -69)]),
    (0.70, [(9.5, -78), (10.5, -81), (9, -84)]),
    (0.55, [(10.5, -71.5), (7, -70), (5, -71.5)]),
    (0.40, [(7, -70), (8.5, -66), (7.5, -63)]),
    (0.25, [(12.5, -69), (10.5, -66), (11.5, -63)]),
)
GLASS_HOLES = (
    (0.60, [(9.5, -78), (12, -78.5), (13.6, -75.8), (12, -73), (10, -73.8), (8.3, -75.5)]),
    (0.35, [(10.3, -71), (12.6, -69.3), (11.3, -66.6), (9, -68)]),
    (0.18, [(7.2, -81.6), (9.6, -82.6), (10.4, -80.4), (8.3, -79.4)]),
    (0.18, [(8.3, -75.5), (9.5, -78), (12, -78.5), (13.9, -75), (13.7, -70.5), (11.6, -66.2), (8.8, -67.4), (9.6, -71.5)]),
)
MAGIC_BALL, MAGIC_TAIL = "#FFC53D", "#D98E1F"      # his big one is golden, the three small ones are green
WOOD, WOOD_MID = "#E3CFA6", "#A98F63"
WATER, WATER_MID, WATER_DARK, FOAM = "#7CC4F2", "#4A93D0", "#173E66", "#E3F4FF"
SHIELD = "#DCE8F5"
STONE = "#A3A7AD"
DAMAGE_COLORS = ["#6DB8FF", "#4FE38C", "#FF7F76", "#FFB0DA", "#A8FF6E", "#FFE169", "#C3A2FF", "#DDF0A8",
                 "#F0B48C", "#FFB066"]    # damage dealt by this robot
BLOCKED_COLORS = ["#86A9CC", "#7DB598", "#C79A97", "#C9A3BA", "#9DBB86", "#BDB285", "#A698C4", "#A7B08F",
                 "#A8765A", "#B5835A"]   # the same colors, but greyish
SPIKED, SPECIAL = "#EF9F27", "#FFD166"
SIGN_TIME = 0.9            # seconds a damage number stays

MARGIN, TOP = 20, 90
VIEW_W, VIEW_H = WIDTH + 2 * MARGIN, TOP + FLOOR + 90
SIDE = 0.28                # share of the full screen for the win rates
DARK, STEEL, LIGHT = "#15181E", "#7B8596", "#E3E7ED"
ALARM = "#F0352B"
HOT, HOT_MID, HOT_EDGE = "#F2A03D", "#C4581C", "#FFE3A8"     # glowing metal
FLAME_LOW = "#E2571E"


class Game:
    result_hint = "Press Enter for a rematch"
    dummy = None               # what the enemy does to practice: "stands still" or "blocks"

    def __init__(self, root):
        self.root = root
        self.arena = Arena()
        self.pilots = [None, None] # the trained brains that play
        self.you = None            # which robot the keyboard moves
        self.seat = 1              # which one you get back after watching
        self.watching = False      # start the next match by itself
        self.finished = 0.0        # seconds since the match ended
        self.keys, self.tapped = set(), set()
        self.last_arrow = None, 0.0        # the arrow that was pressed last, and when
        self.dash = 0, 0.0                 # way of a double press, and when
        self.sparks = []           # [kind, x, y, age]
        self.signs = []            # [text, x, y, size, color, age]
        self.clock = 0.0
        self.last = time.perf_counter()
        self.behind = 0.0
        self.hud_shown = None

        self.full = False          # full screen
        self.with_stats = False    # and there the win rates next to the fight
        self.side = None
        self.canvas = tk.Canvas(root, bg="#1B1F27", highlightthickness=0)
        self.canvas.pack(side="left", expand=True)
        root.configure(bg="#1B1F27")
        root.title("Robo Arena")
        root.resizable(False, False)
        root.bind("<KeyPress>", self.any_key)
        root.bind("<KeyRelease>", lambda e: self.keys.discard(e.keysym.lower()))
        root.bind("<FocusOut>", lambda e: self.keys.clear())
        self.fit()
        self.canvas.scan_mark(0, 0)

    def fit(self):
        """Make the picture as big as the screen allows, but in a window never bigger than normal."""
        wide, high = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        if self.side:
            self.side.canvas.destroy()
            self.side = None
        if self.full and self.with_stats:
            from stats import Side         # here, because stats.py needs this file, too
            self.side = Side(self.root, round(SIDE * wide), high)
            wide -= round(SIDE * wide)
        self.scale = (min(wide / VIEW_W, high / VIEW_H) if self.full
                      else min(1, (wide - 40) / VIEW_W, (high - 120) / VIEW_H))
        self.canvas.config(width=int(VIEW_W * self.scale), height=int(VIEW_H * self.scale))
        self.canvas.delete("all")
        self.hud_shown = None
        self.draw_background()

    # ---- keyboard and game loop ----

    def any_key(self, event):
        """F11 changes to full screen and back, and Esc leaves it first. There, V shows the win rates."""
        key = event.keysym.lower()
        if key == "f11" or key == "escape" and self.full:
            self.full = not self.full
            self.root.attributes("-fullscreen", self.full)
            self.fit()
        elif key == "v" and self.full:
            self.with_stats = not self.with_stats
            self.fit()
        else:
            self.key_down(event)

    def key_down(self, event):
        key = event.keysym.lower()
        if key == "escape":
            self.root.destroy()
        elif key == "return":
            self.restart()
        elif key not in self.keys:
            if key in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0"):
                self.challenge((int(key) - 1) % 10)
            elif key == "c":
                self.change_robot()
            elif key == "b":
                self.watch_or_play()
            self.keys.add(key)
            self.tapped.add(key)   # so very quick taps are never missed
            ways = {KEYS["left"]: -1, KEYS["right"]: 1, KEYS["jump"]: 2}
            if key in ways:
                now = time.perf_counter()
                if key == self.last_arrow[0] and now - self.last_arrow[1] < DOUBLE_TAP:
                    self.dash = ways[key], now
                self.last_arrow = key, now

    def restart(self):
        self.arena.reset()
        self.clear_effects()
        self.finished = 0.0
        for pilot in self.pilots:
            if pilot:
                pilot.reload()     # picks up progress if training is running

    def kind(self, player):
        """Which entry of ROBOTS plays on this side."""
        return ROBOTS.index(self.arena.specs[player])

    def challenge(self, enemy):
        """You fight this robot. Choosing him again makes him stand still, then block, then fight."""
        dummy = None
        if self.you is None:                         # watching, or just started
            mine = 0 if enemy == 1 else 1
        else:
            mine, before = self.kind(self.you), self.kind(1 - self.you)
            if enemy == before:
                dummy = {None: "stands still", "stands still": "blocks"}.get(self.dummy)
            if mine == enemy:                        # you cannot fight yourself: swap
                mine = before
        self.start(mine, enemy, dummy)

    def change_robot(self):
        """You become the next robot that is not fighting right now."""
        if self.you is None:
            return
        mine, enemy = self.kind(self.you), self.kind(1 - self.you)
        others = [k % len(ROBOTS) for k in range(mine + 1, mine + len(ROBOTS))]
        self.start(next(k for k in others if k != enemy), enemy, self.dummy)

    def start(self, mine, enemy, dummy):
        self.arena = Arena(tuple(ROBOTS[k] for k in sorted((mine, enemy))))
        self.watching = False
        self.you = 0 if mine < enemy else 1
        self.pilots = [None, None]
        self.dummy, self.rested = dummy, 0.0
        self.root.title("Robo Arena")
        if not dummy:
            self.load_pilot(1 - self.you)
        self.restart()

    def watch_or_play(self):
        """Let both trained robots fight, one match after the other, or take over."""
        self.root.title("Robo Arena")
        self.watching = not self.watching
        self.dummy = None
        if self.watching:
            self.seat = self.seat if self.you is None else self.you
            self.you = None
            for player in (0, 1):
                if not self.pilots[player]:
                    self.load_pilot(player)
        else:
            self.you = self.seat
            self.pilots[self.you] = None

    def load_pilot(self, player):
        try:
            from brain import NAMES, Pilot
            self.pilots[player] = Pilot(player, NAMES[self.kind(player)])
        except ImportError:
            self.root.title("Robo Arena - for AI robots, start the game with play.bat")
        except FileNotFoundError:
            self.root.title(f"Robo Arena - {self.arena.specs[player].name} has not learned to fight yet")

    def action(self, player):
        if self.pilots[player]:
            return self.pilots[player].act(self.arena)
        if player != self.you:
            return self.just_block(player) if self.dummy == "blocks" else Action()

        def on(name):
            return KEYS[name] in self.keys or KEYS[name] in self.tapped
        # A double press waits a moment, so it also works in the middle of an attack.
        way, pressed = self.dash
        if self.arena.robots[player].roll or time.perf_counter() - pressed > DASH_WAIT:
            way, self.dash = 0, (0, 0.0)
        # The heavy attack wins, so it also charges while the stab key stays down.
        return Action(move=on("right") - on("left"), jump=on("jump"),
                      down=on("down"), stab=on("stab") and not on("heavy"), heavy=on("heavy"),
                      block=on("block"),
                      spin=on("spin_right") - on("spin_left"), special=on("special"),
                      dash=way)

    def just_block(self, player):
        """The enemy blocks to practice, and always turns to you."""
        me, you = self.arena.robots[player], self.arena.robots[1 - player]
        way = 1 if you.x >= me.x else -1
        if me.facing == way:
            return Action(block=True)
        return Action(move=way, block=not me.spec.block_walk)     # the knight only turns without his shield

    def spare_guard(self, before):
        """Only your hits wear down the shield of an enemy who blocks to practice, not the time.
        A moment after the last hit it fills up again."""
        me = self.arena.robots[1 - self.you]
        if not me.blocking:
            return
        guard = min(1.0, me.guard + GUARD_USE * DT)
        self.rested = 0.0 if guard < before - 1e-6 else self.rested + DT
        me.guard = min(1.0, guard + DT) if self.rested > 1 else guard

    def tick(self):
        now = time.perf_counter()
        self.behind = min(self.behind + now - self.last, 0.1)
        self.last = now
        while self.behind >= DT:
            self.update()
            self.behind -= DT
        self.draw()
        self.shake()
        self.root.after(8, self.tick)

    def shake(self):
        """The whole picture trembles a little when the storming hammer bot puts a foot down."""
        power = max((3.5 * abs(r.vx) / r.spec.roll.speed * math.exp(-self.stomp() / 0.05)
                     for r in self.arena.robots if r.rushing and r.on_ground), default=0)
        power = max([power] + [8 * math.exp(-age / 0.08) for kind, _, _, age in self.sparks
                               if kind in ("slam", "stomp", "blast", "boom")])
        self.canvas.scan_dragto(0, round(power * self.scale), gain=1)

    def update(self):
        blocks = self.dummy == "blocks" and self.you is not None
        guard = self.arena.robots[1 - self.you].guard if blocks else 0.0
        self.arena.step([self.action(0), self.action(1)])
        if blocks:
            self.spare_guard(guard)
        self.tapped.clear()
        self.clock += DT
        if self.arena.winner is not None:
            self.finished += DT
            if self.watching and self.finished > 3:
                self.restart()
        self.age_effects()
        self.add_effects(self.arena.events)

    # ---- sparks, damage numbers and signs ----

    def clear_effects(self):
        self.sparks.clear()
        self.signs.clear()
        self.counted = {}              # damage of a beam so far, by the color of its number
        self.deflected = {}        # the last word "Deflected!" of each robot
        self.kept_off = [9.0, 9.0]     # seconds since a shield last kept a shot off each robot

    def age_effects(self):
        self.kept_off = [age + DT for age in self.kept_off]
        for effect in self.sparks + self.signs:
            effect[-1] += DT
        self.sparks = [s for s in self.sparks if s[-1] < 0.25]
        self.signs = [s for s in self.signs if s[-1] < SIGN_TIME]

    def add_effects(self, events):
        for kind, x, y, i, damage in events:
            shield = kind == "block" and not damage  # only the flip of the blade bot
            fresh = kind == "glue" and any(old[0] == "glue" and old[3] < 0.07 for old in self.sparks)
            fresh = fresh or kind == "burn" and damage < 4
            if kind == "block" and damage < 1:       # one picture for a whole beam of ink
                fresh, self.kept_off[i] = self.kept_off[i] < 0.3, 0.0
            if kind != "cancel" and not fresh:       # ink and flames hit many times in a row
                self.sparks.append(["shield" if shield else kind, x, y, 0.0])
            robot = self.arena.robots[i]
            above = robot.y - 2 * robot.half_size()[1] - 22
            if kind in ("glue", "burn"):             # one number that counts up during the beam
                paint = INK_SIGN if kind == "glue" else FLAME_SIGN
                x, y = robot.x, above
                if self.arena.robots[1 - i].spec.slick:       # beside the number of a hit, not next to its digits
                    x, y = x + (52 if robot.x < WIDTH - 90 else -52), y + 26
                old = next((sign for sign in self.signs if sign[4] == paint), None)
                total = self.counted[paint] = damage + (self.counted.get(paint, 0) if old else 0)
                if old:
                    old[0], old[1], old[2], old[5] = str(max(1, round(total))), x, y, 0.0
                    old[3] = min(34, 22 + total * 0.3) if kind == "burn" else old[3]
                    continue
                self.signs.append([str(max(1, round(damage))), x, y, 22, paint, 0.0])
            elif damage >= 0.5:
                colors = BLOCKED_COLORS if kind == "block" else DAMAGE_COLORS
                color = SPIKED if kind == "spike" else colors[self.kind(1 - i)]
                # Quick hits in a row go left and right, so they stay readable.
                side = 34 if kind == "block" else 16    # beside the shield
                side = side if len(self.signs) % 2 else -side
                size = 17 if kind == "block" else 20 + damage * 0.5
                self.signs.append([str(max(1, round(damage))), robot.x + side, above,
                                   size, color, 0.0])
            word = {"break": "Block smashed!", "cancel": "Cancelled!",
                    "hook": "Hooked!", "trip": "Tripped!", "flash": "Stunned!",
                    "lift": "Lifted!", "float": "Whoosh!", "bounce": "Blocked!",
                    "pierce": "Skewered!", "slam": "Slammed!", "glue": "Glued!",
                    "trap": "Trapped!", "bury": "Stuck!"}.get(kind)
            if shield:                               # many drops of ink in a row: one word, it stays
                old = self.deflected.get(i)
                if any(sign is old for sign in self.signs):
                    old[1], old[2], old[5] = robot.x, above - 26, 0.0
                    continue
                self.deflected[i] = ["Deflected!", robot.x, above - 26, 16, SPECIAL, 0.0]
                self.signs.append(self.deflected[i])
            elif word:
                self.signs.append([word, robot.x, above - 26, 16, SPECIAL, 0.0])

    def draw_hole(self, r):
        """The ground in front of somebody who is stuck in it, with broken pieces around him."""
        x, y = r.x, r.y
        if y >= FLOOR - 1:                           # looks just like the floor
            left, right = max(0, x - 85), min(WIDTH, x + 85)
            self.rect(left, FLOOR, right, FLOOR + 45, "#454E5D")
            self.rect(left, FLOOR, right, FLOOR + 7, "#8C97A9")
            for i in range(1, 16):
                if left <= i * WIDTH / 16 <= right:
                    self.line([(i * WIDTH / 16, FLOOR + 9), (i * WIDTH / 16, FLOOR + 44)], "#2B313C", 2)
        else:
            for left, right, top in PLATFORMS:
                if abs(top - y) < 2 and left <= x <= right:
                    self.rect(left, top, right, top + 14, STEEL, DARK, 2)
                    self.line([(left + 6, top + 3), (right - 6, top + 3)], "#C4CCD8", 2)
        for way in (-1, 1):                          # cracks and pieces
            edge = x + way * (r.spec.width / 2 + 2)
            self.line([(edge, y + 4), (edge + way * 13, y + 9), (edge + way * 21, y + 6), (edge + way * 32, y + 11)], DARK, 2)
            for far, size, up in ((5, 10, 0.3), (17, 8, -0.4), (27, 5, 0.7)):
                a = up + way * 0.5
                self.poly([(edge + way * far + size * math.cos(a + k * 1.57 + 0.3 * (k % 2)),
                            y - size * 0.35 + 0.8 * size * math.sin(a + k * 1.57)) for k in range(4)], "#8C97A9", DARK, 1.8)

    def draw_signs(self):
        for text, x, y, size, color, age in self.signs:
            y = max(y - 45 * age, 12)
            if age > SIGN_TIME * 0.7:      # fade into the background
                left = (SIGN_TIME - age) / (SIGN_TIME * 0.3)
                color = "#" + "".join(
                    f"{round(int(b, 16) + (int(c, 16) - int(b, 16)) * max(0, left)):02x}"
                    for c, b in ((color[k:k + 2], "#313844"[k:k + 2]) for k in (1, 3, 5)))
            self.text(x + 1.5, y + 1.5, text, size, DARK, bold=True)
            self.text(x, y, text, size, color, bold=True)

    def draw_block_sign(self, r):
        """A shield above the head; it empties with the block energy."""
        x, y = r.x, r.y - 2 * r.half_size()[1] - 24
        shape = [(-11, -11), (0, -14), (11, -11), (10, 2), (0, 13), (-10, 2)]
        self.poly([(x + px, y + py) for px, py in shape], "#3A414E", SHIELD, 2)
        size = 0.75 * r.guard
        if size > 0.05:
            self.poly([(x + px * size, y + py * size) for px, py in shape],
                      SHIELD if r.guard > 0.35 else "#E24B4A", "")

    # ---- drawing helpers, in arena coordinates ----

    def pts(self, points):
        s = self.scale
        return [v for x, y in points for v in ((x + MARGIN) * s, (y + TOP) * s)]

    def poly(self, points, fill, outline=DARK, width=2, tag="live"):
        self.canvas.create_polygon(self.pts(points), fill=fill, outline=outline,
                                   width=width * self.scale, tags=tag)

    def rect(self, x1, y1, x2, y2, fill, outline="", width=1, tag="live"):
        self.canvas.create_rectangle(self.pts([(x1, y1), (x2, y2)]), fill=fill,
                                     outline=outline, width=width * self.scale, tags=tag)

    def circle(self, x, y, r, fill="", outline="", width=1, tag="live"):
        self.canvas.create_oval(self.pts([(x - r, y - r), (x + r, y + r)]), fill=fill,
                                outline=outline, width=width * self.scale, tags=tag)

    def line(self, points, fill, width, tag="live"):
        self.canvas.create_line(self.pts(points), fill=fill, width=width * self.scale,
                                capstyle="round", joinstyle="round", tags=tag)

    def text(self, x, y, text, size=14, fill=LIGHT, anchor="center", bold=False, tag="live"):
        font = ("Segoe UI", -max(9, int(size * self.scale)), "bold" if bold else "normal")
        self.canvas.create_text(self.pts([(x, y)]), text=text, fill=fill,
                                font=font, anchor=anchor, tags=tag)

    # ---- the arena ----

    def draw_background(self):
        t = "static"
        # Every shape costs time in every picture, so the wall is one plate with gaps.
        self.rect(0, 0, WIDTH, FLOOR, "#313844", tag=t)
        cols, rows = 16, 6
        pw, ph = WIDTH / cols, FLOOR / rows
        for i in range(cols + 1):
            self.rect(max(0, i * pw - 2), 0, min(WIDTH, i * pw + 2), FLOOR, "#2B313C", tag=t)
        for j in range(rows + 1):
            self.rect(0, max(0, j * ph - 2), WIDTH, min(FLOOR, j * ph + 2), "#2B313C", tag=t)
        mid = WIDTH / 2
        self.circle(mid, 340, 62, outline="#3E4756", width=10, tag=t)
        self.poly([(mid + 34 * math.cos(math.radians(a)), 340 + 34 * math.sin(math.radians(a)))
                   for a in range(30, 390, 60)], "#3E4756", "", tag=t)
        for x in (250, 910):
            self.poly([(x - 18, 8), (x + 18, 8), (x + 90, FLOOR), (x - 90, FLOOR)],
                      "#3A3F47", "", tag=t)
            self.rect(x - 20, 0, x + 20, 8, "#FAC775", tag=t)

        left, right, y = PLATFORMS[2]
        for x in (left + 20, right - 20):
            self.line([(x, 0), (x, y)], DARK, 4, tag=t)
        for x, wall in ((PLATFORMS[0][0], 0), (PLATFORMS[1][1], WIDTH)):
            self.rect(min(x, wall), 345, max(x, wall), 351, "#4A5363", tag=t)
        for left, right, y in PLATFORMS:
            self.rect(left, y, right, y + 14, STEEL, DARK, 2, tag=t)
            self.line([(left + 6, y + 3), (right - 6, y + 3)], "#C4CCD8", 2, tag=t)

        self.rect(0, FLOOR, WIDTH, FLOOR + 45, "#454E5D", tag=t)
        self.rect(0, FLOOR, WIDTH, FLOOR + 7, "#8C97A9", tag=t)
        for i in range(1, cols):
            self.line([(i * pw, FLOOR + 9), (i * pw, FLOOR + 44)], "#2B313C", 2, tag=t)
        for start in (0, WIDTH - SPIKE_WIDTH):
            for i in range(3):
                x = start + i * 18
                self.poly([(x, FLOOR), (x + 9, FLOOR - 22), (x + 18, FLOOR)],
                          "#EF9F27", "#633806", 1, tag=t)
        self.rect(-12, -12, WIDTH + 12, 0, "#5F6979", tag=t)
        self.rect(-12, -12, 0, FLOOR + 45, "#5F6979", tag=t)
        self.rect(WIDTH, -12, WIDTH + 12, FLOOR + 45, "#5F6979", tag=t)

        self.draw_help()

    def draw_help(self):
        t = "static"
        self.text(0, FLOOR + 52, HELP[0], 14, LIGHT, "w", tag=t)
        self.text(0, FLOOR + 68, HELP[2], 11, "#8C97A9", "w", tag=t)
        self.text(0, FLOOR + 82, HELP[3], 11, "#8C97A9", "w", tag=t)
        self.text(WIDTH, FLOOR + 52, HELP[1], 14, "#B9C1CE", "e", tag=t)
        self.text(WIDTH, FLOOR + 82, FULL_HELP if self.full else "F11 full screen", 11, "#B9C1CE", "e", tag=t)

    def draw(self):
        self.canvas.delete("live")
        self.draw_hud()
        for robot in self.arena.robots:
            if robot.special == "flash":
                self.draw_light(robot)               # behind the robots
            self.draw_tornado(robot, front=False)
            self.draw_twister(robot, front=False)
            self.draw_thorns(robot, front=False)
            if robot.fly:
                self.draw_lift(robot)
            if robot.cloud:
                self.draw_poison(robot.cloud, front=False)
            if robot.rushing:
                self.draw_steam(robot)
            elif robot.roll and not robot.on_ground and robot.spec.roll.tumbles:
                self.draw_air_roll(robot)
            if robot.rev or robot.ride:
                self.draw_ride(robot)
        for robot in self.arena.robots:
            self.draw_oil(robot)
            self.draw_oil_fire(robot)
        # Whoever hangs on the lance comes last, so it goes through him.
        for player, robot in sorted(enumerate(self.arena.robots), key=lambda p: not p[1].skewer):
            color = COLORS[self.kind(player)]
            paint = (self.draw_hammer, self.draw_blade, self.draw_gunner,
                     self.draw_ringer, self.draw_ninja, self.draw_knight, self.draw_squid,
                     self.draw_old, self.draw_spring, self.draw_oven)[self.kind(player)]
            # Blink while the spikes cannot hurt again.
            if robot.spike_timer > 0 and int(robot.spike_timer * 20) % 2:
                color = "#FFFFFF"
            elif robot.roll and robot.spec.leap:     # bright, because nothing can hit him
                color = "#FFD2AC"
            elif robot.stone > 0:                    # like Medusa's victims
                color = STONE
            elif robot.stun > 0 or robot.down_timer > 0:
                # The ring bot is light already, so she turns darker instead.
                color = "#FF6F91" if self.kind(player) == 3 else "#F7C1C1"
            sunk = 34 * min(1, robot.buried / 0.12) if robot.buried and robot.on_ground else 0
            robot.y += sunk
            paint(robot, color)
            robot.y -= sunk
            if sunk:
                self.draw_hole(robot)
            if robot.charge is not None:
                self.draw_charge(robot, robot.charge)
            elif robot.surge is not None:
                self.draw_charge(robot, robot.surge)
            if robot.blocking:
                f = robot.facing
                # The old bot holds his staff far out, and the knight his own shield, so it is in front of that.
                ahead = (74 if isinstance(robot.spec.special, Thorns) else 62 if robot.rev or robot.ride else 50 if robot.spec is KNIGHT
                         else robot.spec.width / 2 + 12)
                x = robot.x + f * ahead
                self.line([(x - 8 * f, robot.y - 90), (x, robot.y - 68),
                           (x, robot.y - 24), (x - 8 * f, robot.y - 4)], SHIELD, 6)
                self.draw_block_sign(robot)
            if robot.marked > 0:
                self.draw_mark(robot)
            if robot.bleeding > 0:                   # it drips the whole time
                x, y = robot.middle()
                for k in range(4):
                    old = (self.clock * 1.9 + k / 4) % 1
                    self.circle(x - 12 + 8 * k, min(y + 4 + 60 * old * old, FLOOR - 2), 3.2 * (1 - 0.5 * old), BLOOD, "#5A1510", 1)
            if robot.glue > 0:
                self.draw_glue(robot)
            if robot.oily > 0:
                self.draw_oily(robot)
            if robot.burning > 0:
                self.draw_burning(robot)
            if robot.bubble > 0:
                x, y = robot.middle()
                self.draw_bubble(x, y, 58 + 1.5 * math.sin(self.clock * 7))
        for robot in self.arena.robots:
            self.draw_tornado(robot, front=True)
            self.draw_twister(robot, front=True)
            self.draw_thorns(robot, front=True)
        for robot in self.arena.robots:
            for sai in robot.sais:
                self.draw_thrown_sai(sai)
            if robot.cloud:
                self.draw_poison(robot.cloud, front=True)
            if robot.coal:
                self.draw_coal(robot)
        self.draw_ink()
        for bullet in self.arena.bullets:
            self.draw_bullet(bullet)
        for robot in self.arena.robots:
            self.draw_oil_fire(robot, front=True)
            if robot.special in ("inhale", "blow"):
                self.draw_gust(robot)
        for kind, x, y, age in self.sparks:
            color = {"hit": "#FAC775", "block": SHIELD, "spike": "#F09595",
                     "fall": "#B9C1CE", "jump": GREEN_LIGHT, "break": SPECIAL,
                     "hook": SPECIAL, "trip": SPECIAL, "flash": "#FFFFFF",
                     "lift": PINK_LIGHT, "shield": "#FFFFFF", "float": PINK_LIGHT, "bounce": SHIELD, "poof": NINJA_LIGHT, "poison": NINJA_MID,
                     "pierce": SPECIAL, "slam": "#FFFFFF", "grind": HOT, "splash": WATER,
                     "glue": INK, "trap": WATER, "burst": SPECIAL,
                     "stomp": SPECIAL, "boing": "#FFFFFF", "burn": FLAME_SIGN, "bury": SPECIAL, "bleed": BLOOD, "blast": HOT, "boom": HOT}[kind]
            if kind in ("blast", "boom"):                      # a ball of fire as big as what it hits, and pieces of coal
                reach = next((r.spec.lob.reach for r in self.arena.robots if r.spec.lob), 100)
                if kind == "boom":                   # the coal was covered in oil
                    reach *= next((r.spec.special.coal_more for r in self.arena.robots if r.spec.lob), 1)
                old = age / 0.25
                wide = reach * (0.45 + 0.55 * (1 - (1 - old) ** 2))
                for share, paint in ((1, FLAME_LOW), (0.78, HOT), (0.5, "#FFE3A8")):
                    size = wide * share * (1 - max(0, old - 0.35) * (1.5 - 0.7 * share))
                    self.poly([(x + size * (1 if k % 2 else 0.8) * math.cos(k * math.pi / 12 + share),
                                y + size * (1 if k % 2 else 0.8) * math.sin(k * math.pi / 12 + share)) for k in range(24)],
                              paint, "")
                self.circle(x, y, wide, "", "#FFE3A8", max(1, 5 - 16 * age))
                for k in range(9):
                    a, fast = k * math.tau / 9 + 0.4, 360 + 90 * math.sin(k * 5.1)
                    self.circle(x + (16 + fast * age) * math.cos(a), y + (16 + fast * age) * math.sin(a) + 400 * age * age,
                                5 * (1 - 0.6 * old), COAL_MID, HOT, 1.5)
                continue
            if kind == "bleed":                      # drops spurt out and fall
                for k in range(9):
                    a, fast = -math.pi * (0.1 + 0.1 * k), 130 + 60 * math.sin(k * 5.1 + x)
                    self.circle(x + fast * age * math.cos(a), y + fast * age * math.sin(a) + 520 * age * age,
                                4.6 * (1 - age / 0.25) + 1, BLOOD, "#5A1510", 1)
                continue
            if kind in ("splash", "glue"):           # drops fly off
                few = kind == "glue"           # there are many of these in a row
                for k in range(5 if few else 12):
                    a, fast = k * math.tau / 12 + 0.2, 170 + 90 * math.sin(k * 5.1)
                    if few:
                        a, fast = k * 2.4 + x * 0.7 + y * 0.3, 190 + 140 * math.sin(k * 5.1 + y)
                    self.circle(x + (12 + fast * age) * math.cos(a), y + (12 + fast * age) * math.sin(a) + 300 * age * age,
                                5 * (1 - age / 0.25) + 0.8, (FOAM, WATER, WATER_MID)[k % 3] if kind == "splash" else INK,
                                "" if kind == "splash" else VIO_MID, 1)
                continue
            if kind == "poison":
                continue
            if kind == "poof":                       # the ninja bot lets his poison out
                for k in range(16):            # a splash of drops
                    a, fast = k * math.tau / 16 + 0.2, 330 + 130 * math.sin(k * 5.1)
                    self.circle(x + (14 + fast * age) * math.cos(a), y + (14 + fast * age) * math.sin(a) + 300 * age * age,
                                5.5 * (1 - age / 0.25) + 0.8, ("#F4FFC9", NINJA_LIGHT, COLORS[4])[k % 3])
                continue
            if kind == "grind":                      # sparks spray off the shield, up and down
                rider = next(r for r in self.arena.robots if r.spec.wheel)
                way = math.copysign(1, rider.x - x)      # back towards him
                for k in range(7):
                    a, fast = 1.9 * (k / 6 - 0.5), 150 + 60 * math.sin(k * 4.3 + x)
                    ends = [(x + way * q * fast * math.cos(a), y + q * fast * math.sin(a) + 420 * q * q)
                            for q in (age, age + 0.06)]
                    self.line(ends, ("#FFFFFF", SPECIAL, HOT)[k % 3], max(1, 3.4 - age * 11))
                continue
            if kind == "shield":                     # a wave runs over the shield
                for wide, paint in ((14 + age * 190, "#FFFFFF"), (6 + age * 120, GREEN_LIGHT)):
                    self.poly([(x + wide * math.cos(k * math.pi / 3), y + wide * math.sin(k * math.pi / 3))
                               for k in range(6)], "", paint, max(1, 5 - age * 18))
            if kind == "float":                      # rings of wind lift him up
                for k in range(3):
                    wide, up = 26 + 12 * k + age * 130, 14 * k + age * 260
                    self.line([(x + wide * math.cos(q * math.pi / 10), y - up + wide * 0.26 * math.sin(q * math.pi / 10))
                               for q in range(21)], ("#FFFFFF", COLORS[3], PINK_LIGHT)[k], max(1, 5 - age * 16))
                continue
            if kind == "burst":                      # a ring of dust, and leaves fly out of the moss
                wide = 34 + 108 * (1 - (1 - age / 0.25) ** 2)
                for back, paint in ((0, "#D9DCCB"), (9, "#7C8271")):
                    self.circle(x, y, wide - back, "", paint, max(1, 6 - age * 20))
                for k in range(10):
                    a = k * math.tau / 10 + 0.3
                    far, turn, size = wide + 7 * math.sin(k * 4.7), a + k + age * 9, 7 - age * 12
                    cx, cy = x + far * math.cos(a), y + far * math.sin(a) + 160 * age * age
                    along, side = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
                    self.poly([(cx + size * (p * along[0] + q * side[0]), cy + size * (p * along[1] + q * side[1]))
                               for p, q in ((-1, 0), (0, 0.55), (1, 0), (0, -0.55))], (MOSS, MOSS_MID)[k % 2], DARK, 1)
                continue
            if kind == "stomp":                      # the wave runs along the ground to both sides
                size = next((max(1, (r.hook_x - x) / r.spec.stomp.wave_reach) for r in self.arena.robots
                             if r.spec.stomp and r.special == "squash"), 1)      # wider from higher up
                for wide, paint in ((24 + age * (490 * size - 90), SPECIAL), (12 + age * (330 * size - 60), "#F6D98A")):
                    self.line([(x + wide * math.cos(q * math.pi / 10), y - (30 - 60 * age) * size ** 0.5 * math.sin(q * math.pi / 10))
                               for q in range(11)], paint, max(1, 6 - age * 20))
                for k in range(8):                   # and dust flies up
                    side = (1 if k % 2 else -1) * (24 + 9 * k + 260 * age * size)
                    self.circle(x + side, y - 5 - (50 + 14 * (k % 3)) * age, (7 - k * 0.5) * (1 - age / 0.27), STONE)
                continue
            if kind == "slam":                       # a wave of dust and big sparks
                for wide, paint in ((20 + age * 330, "#FFFFFF"), (8 + age * 220, SPECIAL)):
                    self.circle(x, y, wide, "", paint, max(1, 7 - age * 26))
            near, far = 6 + age * 90, 16 + age * 160
            for k in range(8):
                a = k * math.pi / 4 + 0.3
                self.line([(x + near * math.cos(a), y + near * math.sin(a)),
                           (x + far * math.cos(a), y + far * math.sin(a))], color, 3)
        self.draw_signs()
        if self.arena.winner is not None:
            self.draw_result()

    def draw_hud(self):
        # Redrawing the bars is slow, so only do it when something changed.
        state = [math.ceil(self.arena.time_left), self.arena.specs]
        for r in self.arena.robots:
            state += [r.health, round(r.guard, 2), r.guard_broken, round(r.special_wait, 1)]
        state += [self.you, self.dummy] + [pilot is None for pilot in self.pilots]
        if state == self.hud_shown:
            return
        self.hud_shown = state
        self.canvas.delete("hud")
        bar = 480
        for i, robot in enumerate(self.arena.robots):
            left = 0 if i == 0 else WIDTH - bar
            edge, anchor = (0, "w") if i == 0 else (WIDTH, "e")
            color, special = COLORS[self.kind(i)], robot.spec.special
            name = robot.spec.name
            if i == self.you:
                name += " (You)"
            elif self.pilots[i]:
                name += " (AI)"
            elif self.you is not None or self.watching:
                name += f" ({self.dummy or 'stands still'})"
            self.text(edge, -66, name, 17, anchor=anchor, bold=True,
                      tag="hud")
            self.text(edge + (bar if i == 0 else -bar), -66,
                      f"{math.ceil(robot.health)} / {robot.spec.health}", 14, "#B9C1CE",
                      "e" if i == 0 else "w", tag="hud")
            bars = [(-52, 16, robot.health / robot.spec.health, color),
                    (-31, 5, robot.guard, "#E24B4A" if robot.guard_broken else SHIELD)]
            if special:
                bars.append((-22, 5, 1 - robot.special_wait / special.cooldown,
                             "#A9873F" if robot.special_wait else SPECIAL))
            for y, h, share, color in bars:
                self.rect(left, y, left + bar, y + h, "#3A414E", tag="hud")
                x = left if i == 0 else left + bar * (1 - share)
                if share > 0:
                    self.rect(x, y, x + bar * share, y + h, color, tag="hud")
        self.text(WIDTH / 2, -46, str(math.ceil(self.arena.time_left)), 34, bold=True,
                  tag="hud")

    def draw_result(self):
        winner = self.arena.winner
        title = "Draw" if winner == "draw" else f"{self.arena.robots[winner].spec.name} wins"
        color = LIGHT if winner == "draw" else COLORS[self.kind(winner)]
        mid = WIDTH / 2
        self.rect(mid - 210, 90, mid + 210, 200, DARK, color, 3)
        self.text(mid, 130, title, 34, bold=True)
        self.text(mid, 172, self.result_hint, 16, "#B9C1CE")

    # ---- the robots: drawn facing right, then flipped if needed ----

    def draw_charge(self, r, charge):
        """A small bar below the robot that fills up and blinks when full."""
        w, y = 28, r.y + 11
        full = charge == 1 and int(self.clock * 12) % 2
        self.rect(r.x - w, y, r.x + w, y + 6, DARK)
        self.rect(r.x - w, y, r.x - w + 2 * w * charge, y + 6,
                  "#FFFFFF" if full else "#FAC775")

    def draw_flame(self, x, y, power=1.0):
        """A flickering jet flame that always points straight down."""
        flicker = 4 * math.sin(self.clock * 70 + x) + 3 * math.sin(self.clock * 43)
        for half, length, fill in ((7, 38, "#FF8C28"), (4.5, 27, "#FAC775"), (2, 16, "#FFFFFF")):
            half, length = half * (0.6 + 0.4 * power), length * power
            tip = y + length + flicker * length / 38
            self.poly([(x - half, y), (x + half, y), (x + half * 0.7, y + length / 3),
                       (x, tip), (x - half * 0.7, y + length / 3)], fill, "")

    @staticmethod
    def weapon_color(r):
        """Weapons heat up from light gray to orange with the charge."""
        heat = r.charge or 0
        if r.attack_phase in ("windup", "active"):
            heat = r.attack_charge
        cold, hot = (227, 231, 237), (255, 140, 40)
        return "#%02x%02x%02x" % tuple(round(c + (h - c) * heat) for c, h in zip(cold, hot))

    def turning(self, r, speed):
        """The angle of something in a robot that turns, now faster and now slower."""
        turns, who = self.__dict__.setdefault("turns", {}), r is self.arena.robots[0]
        turn, before = turns.get(who, (0.0, self.clock))
        turn += min(0.1, max(0.0, self.clock - before)) * speed
        turns[who] = turn, self.clock
        return turn

    def manner(self, r, much):
        """How much of his own character a robot shows, 0 to 1, and how fast he walks, -1 to 1. Both
        glide, and the first one never gets above much. In the middle of an attack, a block or a hit it is gone, so those look like always."""
        moods, who = self.__dict__.setdefault("moods", {}), r is self.arena.robots[0]
        spec, calm, walk, before = moods.get(who, (None, 0.0, 0.0, self.clock))
        if spec is not r.spec:
            calm = walk = 0.0
        free = (r.on_ground and r.attack_time is None and r.charge is None and r.special is None and not r.roll
                and not r.stun and not r.down_timer and r.stone <= 0 and r.health > 0 and not r.blocking
                and not r.flip and not r.ride and not r.rev and r.duck < 0.2)
        passed = min(0.1, max(0.0, self.clock - before))
        calm = min(1.0, calm + 5 * passed) if free else max(0.0, calm - 14 * passed)
        aim = max(-1.0, min(1.0, r.vx * r.facing / r.spec.walk_speed)) if r.on_ground else 0.0
        walk += max(-8 * passed, min(8 * passed, aim - walk))
        moods[who] = r.spec, calm, walk, self.clock
        return much * calm, walk

    @staticmethod
    def posed(place, degrees, hip, dx=0.0, dy=0.0, whole=False):
        """A version of place() that leans everything above the hip and moves it. The legs stay."""
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))

        def lean(points):
            out = []
            for x, y in points:
                share = 1 if whole else max(0.0, min(1.0, (-y - hip) / 12 + 0.5))
                up = y + hip
                out.append((x + share * (x * c - up * s - x + dx), y + share * (x * s + up * c - up + dy)))
            return place(out)
        return lean

    def power(self, r):
        """0 to 1: how much a robot lights up while charging, during that hit and in his special."""
        if r.stone > 0 or r.health <= 0:
            return 0.0
        full = r.charge or 0.0
        if r.attack_phase in ("windup", "active"):
            full = max(full, r.attack_charge)
        elif r.attack_phase:                         # goes out again afterwards
            since = r.attack_time - r.attack.windup_time - r.attack.hit_time
            full = max(full, r.attack_charge * max(0.0, 1 - since / 0.25))
        if r.special:
            full = max(full, min(1.0, 0.3 + r.special_time / 0.15))
        return full * (0.9 + 0.1 * math.sin(self.clock * 30)) if full == 1 else full

    @staticmethod
    def blend(start, end, share):
        """A color between two others, all written like #FF8800."""
        a, b = (bytes.fromhex(c[1:]) for c in (start, end))
        return "#%02x%02x%02x" % tuple(round(x + (y - x) * share) for x, y in zip(a, b))

    @staticmethod
    def swing(r, rest, raised, hit):
        """Moves a value (such as an angle) through the stages of an attack."""
        s, t = r.attack, r.attack_time
        if t is None:
            return rest + (raised - rest) * CHARGE_WINDUP * (r.charge or 0)
        if t < s.windup_time:
            return rest + (raised - rest) * t / s.windup_time
        t -= s.windup_time
        if t < s.hit_time:
            return raised + (hit - raised) * t / s.hit_time
        return hit + (rest - hit) * (t - s.hit_time) / s.recover_time

    @staticmethod
    def stabbing(r):
        return r.attack_time is not None and (r.attack is r.spec.stab or r.cutting)

    STOMPS = 10            # how quickly he moves his legs while storming forward

    def stomp(self):
        """Seconds since the storming hammer bot last put a foot down."""
        return (self.clock * self.STOMPS - math.pi / 2) % math.pi / self.STOMPS

    def stride(self, r, stand, step, speed, high=5, turn=None):
        """Where the back and front foot are, and how far each is lifted."""
        if r.special == "slide":   # feet first
            return (stand * 0.9, 4), (stand * 1.9, 1)
        if r.flip:                 # legs tucked in
            return (-stand * 0.6, 17), (stand * 0.8, 20)
        if not r.on_ground:
            return (-stand * 0.8, 7), (stand * 0.6, 10)
        if r.rushing and r.on_ground:    # slow, heavy steps, already on the spot at the start
            turn, fast = self.clock * self.STOMPS, min(1, abs(r.vx) / r.spec.roll.speed)
            return tuple(((6 + 13 * fast) * math.sin(turn + p) + 5,
                          max(0, (8 + 5 * fast) * math.cos(turn + p))) for p in (0, math.pi))
        if abs(r.vx) < 20 or r.stun > 0:
            return (-stand, 0), (stand, 0)
        turn = self.clock * speed if turn is None else turn      # turn: for a speed that changes
        return tuple((step * math.sin(turn + p), max(0, high * math.cos(turn + p)))
                     for p in (0, math.pi))

    @staticmethod
    def turned(x, y, degrees):
        """Returns a function that turns points and moves them to (x, y)."""
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        return lambda points: [(x + px * c - py * s, y + px * s + py * c)
                               for px, py in points]

    @staticmethod
    def rolled(r):
        """How far a rolling robot has turned, seen as if it faced right."""
        if not r.roll or r.rushing or not r.spec.roll.tumbles:
            return 0.0
        return (1 - r.roll / r.spec.roll.roll_time) * 2 * math.pi * r.roll_way * r.facing

    @staticmethod
    def twirled(r):
        """How far the ring bot has turned in a pirouette. She tips over first."""
        done = 1 - r.roll / r.roll_length
        return 4 * math.pi * min(1, max(0, (done - 0.15) / 0.7))

    @staticmethod
    def crouched(r):
        """Two versions of r.place for a ducking robot: one presses the body
        down, the other moves the weapon down without changing its shape."""
        low = 1 - (1 - DUCK_HEIGHT) * r.duck
        wide = 1 + 0.12 * r.duck
        lean = 0.45 * r.duck if r.special == "slide" else 0    # lies back while sliding
        if r.special == "coil":                    # bends forward before the dash
            ready = min(1, 1.6 * r.special_time / r.spec.special.ready_time)
            low, lean = low - 0.26 * ready, -0.3 * ready
        c, s, middle = 1, 0, -r.height / 2
        if r.special == "slide" and not r.on_ground:    # a dash points the feet at the enemy
            x, y = r.middle()
            tilt = math.atan2(r.hook_y - y, (r.hook_x - x) * r.facing)
            c, s = math.cos(tilt), math.sin(tilt)
        elif r.rushing:                            # leans back, the legs go first
            lean = 0.36 * min(1, 1.6 * r.roll / r.spec.roll.windup_time)
        elif r.roll and r.spec.roll.low:
            turn = Game.rolled(r)
            c, s = math.cos(turn), math.sin(turn)
        side = 1                                   # a pirouette turns away and back
        if r.roll and not r.spec.roll.low:
            side = math.cos(Game.twirled(r))
            side = math.copysign(max(0.2, abs(side)), side)

        def place(points):
            return r.place([(x * c - (y - middle) * s, middle + x * s + (y - middle) * c)
                            for x, y in points])
        return (lambda points: place([((x * wide + y * lean) * side, y * low)
                                      for x, y in points]),
                lambda points: place([((x + y * lean) * side, y + 48 * (1 - low))
                                      for x, y in points]))

    def draw_hammer(self, r, color):
        """Barrel body, huge toothed lower jaw, antenna lamp, spiked hammer."""
        at, at_arm = self.crouched(r)
        mid, glow = BLUE_MID, 0
        if r.steaming:             # glows like hot metal: he only takes half the damage now
            heat = 1 if r.fly else r.roll / r.spec.roll.windup_time
            glow = 0.45 + 0.55 * heat + 0.12 * math.sin(self.clock * 14)
            glow = min(1, glow)
            color, mid = self.blend(color, HOT, glow), self.blend(mid, HOT_MID, glow)
        if r.rushing and r.on_ground:    # his weight presses him down with every step
            sink = 5 * math.exp(-self.stomp() / 0.07)
            body, body_arm = at, at_arm
            at = lambda points: body([(x, y + sink * min(1, -y / 25)) for x, y in points])
            at_arm = lambda points: body_arm([(x, y + sink) for x, y in points])

        # He waddles, his antenna flops around and his mouth hangs open. When he stands still he
        # puts his head to one side, as if he was trying to understand something.
        calm, walk = self.manner(r, 0.55)
        step = self.turning(r, 13 - 3 * calm)
        rock = calm * (7 * walk * math.sin(step) + 1.2 * math.sin(self.clock * 1.3))
        hop = -3.5 * calm * abs(walk * math.cos(step))
        wonder = math.tanh(3 * math.sin(self.clock * 1.1))
        nod = calm * ((1 - abs(walk)) * 9 * wonder + 7 * walk * math.sin(step + 1))
        droop = calm * ((1 - abs(walk)) * (6 + 4 * math.sin(self.clock * 1.1 + 0.8)) + 11 * abs(walk * math.sin(step)))

        def bolt(x, y, size=1.6, fill=BLUE_LIGHT, at=at):
            x, y = at([(x, y)])[0]
            self.circle(x, y, size, fill, BLUE_DARK, 1)

        # Legs: steel pistons with a knee joint and flat metal feet.
        for (foot, lift), hip, fill in zip(self.stride(r, 9, 11 + 3 * calm, 13, 5 + 5 * calm, step), (-11, 1),
                                           (mid, color)):
            knee = ((hip + foot) / 2 + 6, -13 - lift / 2)
            leg = at([(hip, -22), knee, (foot - 4, -5 - lift)])
            self.line(leg, BLUE_DARK, 8)
            self.line(leg, STEEL, 4)
            bolt(*knee, 3, fill)
            self.poly(at([(foot - 9, -6 - lift), (foot + 8, -6 - lift),
                          (foot + 13, -2 - lift), (foot + 13, -lift), (foot - 9, -lift)]),
                      fill, BLUE_DARK, 1.5)

        at, at_arm = self.posed(at, rock, 20, 0, hop), self.posed(at_arm, rock, 20, 0, hop, True)
        tilt = self.turned(-3, -60, nod)

        def top(points):                             # his head
            return at(tilt([(x + 3, y + 60) for x, y in points]))

        # Antenna: sways while moving, and its lamp grows with the charge.
        sway = 2 * math.sin(self.clock * 5) - r.facing * r.vx / 90
        sway += calm * (9 * walk * math.sin(step - 0.9) + 3 * math.sin(self.clock * 1.9))
        tip = (-23 + sway, -99)
        antenna = top([(-3, -86), (-5, -96), (-12 + sway / 2, -103), (-19 + sway, -103), tip])
        self.line(antenna, BLUE_DARK, 5)
        self.line(antenna, STEEL, 2)
        x, y = top([tip])[0]
        # Alarm while he aims the hook: the lamp flashes and his head turns red.
        alarm = min(1, r.special_time / 0.15) if r.special == "aim" else 0
        head = self.blend(color, ALARM, alarm)
        if alarm and int(r.special_time * 12) % 2 == 0:
            for k in range(8):
                a = k * math.pi / 4 + self.clock * 5
                self.line([(x + q * math.cos(a), y + q * math.sin(a)) for q in (13, 22)],
                          ALARM, 3)
            self.circle(x, y, 9, "#FFFFFF", ALARM, 4)
        elif alarm:
            self.circle(x, y, 7, ALARM, BLUE_DARK, 2)
        else:
            self.circle(x, y, 5 + 3 * (r.charge or 0), "#FAC775", BLUE_DARK, 2)

        # Body: a barrel made of three bolted plates, with a bright rim while it glows.
        if glow:
            rim = self.blend(HOT, HOT_EDGE, glow)
            self.poly(at([(-16, -62), (9, -62), (20, -49), (20, -27), (10, -12), (-16, -12),
                          (-29, -27), (-29, -48)]), rim, rim, 3)
            self.poly(at([(-19, -60), (-21, -76), (-14, -86), (3, -88), (12, -81), (14, -62)]),
                      rim, rim, 7)
        self.poly(at([(-15, -59), (8, -59), (17, -47), (17, -28), (8, -15), (-15, -15),
                      (-26, -28), (-26, -47)]), color, BLUE_DARK)
        self.poly(at([(-26, -28), (17, -28), (8, -15), (-15, -15)]), mid, BLUE_DARK, 1.5)
        self.line(at([(-25, -47), (16, -47)]), BLUE_DARK, 1.5)
        for x in (-21, -12, 12):
            bolt(x, -32, at=at)
        for x in (-10, -4, 2):
            self.line(at([(x, -24), (x, -19)]), BLUE_DARK, 2)

        # Two swiveling jets on his sides.
        for x, y in at([(-23, -38), (14, -38)]):
            if r.jets_on:
                self.draw_flame(x, y + 4, 1.8 if r.fly else 1.0)
            self.circle(x, y, 5.5, STEEL, BLUE_DARK, 2)
            self.circle(x, y, 2, DARK)

        # Head: a flat-sided helmet with one tiny round lamp for an eye.
        self.poly(top([(-19, -60), (-21, -76), (-14, -86), (3, -88), (12, -81), (14, -62)]),
                  head, BLUE_DARK)
        self.line(top([(-20, -75), (-5, -75)]), BLUE_DARK, 1.5)
        x, y = top([(5 + 1.5 * calm * math.sin(self.clock * 0.7), -81.5)])[0]
        self.circle(x, y, 2.8, "#FAC775", DARK, 1.5)

        # Lower jaw: one big plate over the face. Its teeth are cut from the
        # same metal, and it opens around the hinge while charging. The hook
        # comes from behind it, so the jaw drops wide open for that.
        gape = 9 * (r.charge or 0) + droop
        if r.special:
            gape = 30 * min(1, r.special_time / 0.12) if r.special == "aim" else 30
            self.poly(at([(-8, -64), (-2, -71), (13, -74), (14, -60), (2, -52)]), DARK, "")
            self.draw_hook(r)
        opening = self.turned(-14, -64, gape)
        teeth = [(5 + k * 10.5 + d, y) for k in range(3) for d, y in ((0, -4), (5, -13))]
        self.poly(top(opening([(-6, -3), (-3, -6), (2, -6)] + teeth
                             + [(36.5, -4), (36, 4), (31, 9), (0, 9), (-6, 4)])),
                  head, BLUE_DARK, 1.5)
        self.line(top(opening([(9, 3), (32, 3)])), BLUE_DARK, 1.5)
        bolt(-14, -63, 3.5, STEEL, top)

        # Arm and hammer: 0 degrees points forward, negative is raised. He carries
        # it low, and lifts it quickly as soon as a heavy hit begins.
        low, ready, high = 15 - 22 * r.duck, -42, -120
        # The handle slides like a piston: how far the hammer is from the shoulder.
        tucked, full, poke = 42, 64, 78
        if self.stabbing(r):       # pull back, then poke straight ahead
            angle = self.swing(r, low, -10, -20)
            length = self.swing(r, tucked, tucked - 4, poke)
        else:
            angle = self.swing(r, low, high, 25)
            length = self.swing(r, tucked, full, full + 10)
            if r.charge is not None or r.attack_phase == "windup":
                raised = self.swing(r, 0, 1, 1)
                length = tucked + (full - tucked) * min(1, raised / 0.12)
                angle = (low + (ready - low) * min(1, raised / 0.12)
                         + (high - ready) * max(0, raised - 0.12) / 0.88)
        arm = self.turned(6, -44, angle)
        handle = at_arm(arm([(16, 0), (length - 8, 0)]))
        self.line(handle, DARK, 8)
        self.line(handle, STEEL, 4)
        busy = r.charge is not None or r.attack_time is not None
        roll = self.clock * 9 if busy else 0
        spikes = [(length + q * math.cos(roll + k * math.pi / 12),
                   q * math.sin(roll + k * math.pi / 12))
                  for k in range(24) for q in [21 if k % 2 else 14]]
        self.poly(at_arm(arm(spikes)), self.weapon_color(r))
        x, y = at_arm(arm([(length, 0)]))[0]
        self.circle(x, y, 11, STEEL, DARK, 1.5)
        self.circle(x, y, 4, BLUE_DARK)
        self.poly(at_arm(arm([(-4, -6), (20, -5), (26, -3), (26, 3), (20, 5), (-4, 6)])),
                  color, BLUE_DARK)
        for x, y in arm([(0, 0), (20, 0)]):
            bolt(x, y, 3, STEEL, at_arm)

    def draw_hook(self, r):
        """A chain out of the mouth with a claw that snaps shut on the enemy."""
        x, y = r.mouth()
        way = math.degrees(math.atan2(r.hook_y - y, r.hook_x - x))
        far = math.hypot(r.hook_x - x, r.hook_y - y)
        chain = self.turned(x, y, way)
        self.line(chain([(-10, 0), (max(0, far - 8), 0)]), DARK, 6)
        for k in range(int(max(0, far - 8) // 11)):         # every other link lies flat
            a, b = 11 * k + 1, 11 * k + 10
            if k % 2:
                self.line(chain([(a, 0), (b, 0)]), LIGHT, 3)
            else:
                self.poly(chain([(a, -3), (b, -3), (b, 3), (a, 3)]), "", STEEL, 2)
        claw = self.turned(r.hook_x, r.hook_y, way)
        wide = 7 if r.special in ("pull", "back") else 13
        for side in (-1, 1):
            self.poly(claw([(-9, 2 * side), (-4, wide * side), (6, (wide + 1) * side),
                            (17, (wide - 9) * side), (6, (wide - 5) * side),
                            (0, (wide - 6) * side)]), STEEL, DARK, 1.5)
        self.circle(*claw([(-7, 0)])[0], 5, LIGHT, DARK, 1.5)

    def draw_shield(self, x, y, done, way):
        """A bubble with six plates that whirl around the blade bot during his flip.
        It snaps open at the start and shrinks away at the end. Nothing gets through."""
        size = min(1, done / 0.12, (1 - done) / 0.10 + 0.35)
        wide = 56 * size
        self.circle(x, y, wide, self.blend("#313844", GREEN_MID, 0.45), GREEN_MID, 2)
        self.circle(x, y, wide * 0.72, self.blend("#313844", GREEN_MID, 0.25), "", 0)
        turn = way * done * 3 * math.pi
        for k in range(6):
            a = turn + k * math.pi / 3
            arc = [a + q * 0.105 for q in range(-4, 5)]
            self.poly([(x + (wide + 7) * math.cos(v), y + (wide + 7) * math.sin(v)) for v in arc]
                      + [(x + (wide - 3) * math.cos(v), y + (wide - 3) * math.sin(v))
                         for v in reversed(arc)],
                      ("#FFFFFF", GREEN_LIGHT)[k % 2], GREEN_DARK, 1.5)

    def draw_flag(self, r, at, color):
        """A samurai's flag that lies on his back. A wooden rod above and one below hold it, and
        both stick out on either side. Only the cloth between them moves a little."""
        still = r.stone > 0 or r.health <= 0
        run = 0.0 if still else min(1.0, abs(r.vx) / r.spec.walk_speed)
        wide, top, tall, start = 15, -57, 37, -3

        def cloth(u, v):
            """A point of the cloth: u from his body to the free edge, v from the top down."""
            loose = math.sin(math.pi * v)            # both rods hold it tightly
            wave = 0 if still else math.sin(self.clock * (4 + 6 * run) - 5 * v)
            return start - wide * u - (2 * run + (0.6 + 0.8 * run) * wave) * loose * u, top + tall * v

        def shape(points):
            return at([cloth(u, v) for u, v in points])
        steps = [k / 8 for k in range(9)]
        self.poly(shape([(1, v) for v in steps] + [(0, 1), (0, 0)]), color, GREEN_DARK, 1.8)
        for high, low in ((0, 0.16), (0.84, 1)):
            self.poly(shape([(0.06, high), (0.94, high), (0.94, low), (0.06, low)]), GREEN_MID, "")
        # His sign: his own hat over a sword stroke, in a ring.
        half = 0.40 * wide / tall
        power = self.power(r)

        def disc(size):
            return shape([(0.52 + 0.40 * size * math.cos(a), 0.5 + half * size * math.sin(a))
                          for a in (k * math.tau / 16 for k in range(16))])
        if power:                                    # it lights up with his power
            for k in range(8):
                a = k * math.tau / 8 + self.clock * 1.5
                self.line(shape([(0.52 + 0.40 * q * math.cos(a), 0.5 + half * q * math.sin(a))
                                 for q in (1.3, 1.45 + 0.9 * power)]), self.blend(color, "#F2FFB8", power), 1.8)
            self.poly(disc(1 + 0.45 * power), self.blend(color, "#B4FF9E", power), "")
        self.poly(disc(1 + 0.12 * power), self.blend("#D8FFE4", "#FFFFD0", power), self.blend(GREEN_DARK, "#F2FFB8", 0.8 * power), 1.3)
        self.poly(shape([(0.52, 0.5 - 0.7 * half), (0.80, 0.5 + 0.1 * half), (0.24, 0.5 + 0.1 * half)]), GREEN_DARK, "")
        self.line(shape([(0.32, 0.5 + 0.52 * half), (0.52, 0.5 + 0.4 * half), (0.72, 0.5 + 0.52 * half)]), GREEN_DARK, 1.6)
        for y in (top, top + tall):
            rod = at([(start + 5, y), (start - wide - 5, y)])
            self.line(rod, DARK, 5.6)
            self.line(rod, "#B98A4E", 3)
            for x in (start - 2, start - wide + 2):  # tied to the rod with cord
                self.line(at([(x, y - 1.6), (x, y + 1.6)]), "#FAC775", 1.8)

    def draw_blade(self, r, color):
        """Triangle head, thin body, long legs and a curved sword."""
        at, at_arm = self.crouched(r)

        if r.special == "slide":   # speed lines behind him
            x, y = r.middle()
            way = 0 if r.facing > 0 else 180
            if not r.on_ground:
                way = math.degrees(math.atan2(r.hook_y - y, r.hook_x - x))
            behind = self.turned(x, y, way)
            for k, side in enumerate((-12, 0, 12)):
                self.line(behind([(-36 - 7 * (k % 2), side), (-82 + 9 * (k % 2), side)]),
                          GREEN_LIGHT, 3)
        if r.special == "coil":    # a warning: power gathers at his feet
            left = max(0, 1 - r.special_time / r.spec.special.ready_time)
            for k in range(7):
                a = math.pi * k / 6
                c, s = math.cos(a), math.sin(a)
                self.line([(r.x + q * c, r.y - 4 - q * s) for q in (22 + 44 * left, 34 + 62 * left)],
                          ("#FFFFFF", GREEN_LIGHT)[k % 2], 3)
        if r.flip:                 # two streaks that follow the flip
            way = math.copysign(1, r.flip)
            x, y = r.x, r.y - r.half_size()[1]
            self.draw_shield(x, y, 1 - min(1, abs(r.flip) / (2 * math.pi)), way)
            for start in (r.angle, r.angle + math.pi):
                self.line([(x + 50 * math.cos(start - way * k * 0.2),
                            y + 50 * math.sin(start - way * k * 0.2)) for k in range(7)],
                          GREEN_LIGHT, 3)

        # Sure of himself: upright on wide feet, the chest out, long calm steps, and he never
        # rocks. He looks straight at the enemy.
        calm, walk = self.manner(r, 0.6)
        still = calm * (1 - abs(walk))
        for (foot, lift), hip, fill in zip(self.stride(r, 13 + 4 * calm, 15 + 4 * calm, 18, 5 + 5 * calm, self.turning(r, 18 - 5 * calm)), (-3, 3),
                                           (GREEN_MID, color)):
            knee = ((hip + foot) / 2 + 3, -17 - lift / 2)
            leg = at([(hip, -32), knee, (foot, -4 - lift)])
            self.line(leg, GREEN_DARK, 10)
            self.line(leg, fill, 6)
            self.poly(at([(foot - 5, -5 - lift), (foot + 5, -5 - lift),
                          (foot + 9, -lift), (foot - 5, -lift)]), GREEN_DARK, "")

        breath = -1.5 * calm - 1.1 * still * (0.5 + 0.5 * math.sin(self.clock * 1.8))
        at, at_arm = self.posed(at, 0, 30, 0, breath), self.posed(at_arm, 0, 30, 0, breath, True)
        self.poly(at([(-7, -62), (7 + 1.5 * calm, -62), (7 + 2.5 * calm, -51), (6, -30), (-6, -30)]), color, GREEN_DARK)
        for y in (-41, -36):
            self.line(at([(-5, y), (5, y)]), GREEN_DARK, 1.5)
        self.draw_flag(r, at, color)

        self.poly(at([(-3, -86), (21, -60), (-18, -60)]), color, GREEN_DARK)
        self.poly(at([(-3, -86), (-7, -60), (-18, -60)]), GREEN_MID, GREEN_DARK, 1)
        self.poly(at([(0, -74), (8, -74), (12, -70), (0, -69)]), "#D8FFE4", GREEN_DARK, 1)

        # Arm and sword move separately, so the sword whips around.
        if self.stabbing(r):       # elbow back, then a straight thrust
            arm_angle, sword_angle = self.swing(r, 35, 130, -20), self.swing(r, -72, -5, -5)
            lunge = self.swing(r, 0, -4, 9)
        else:
            arm_angle, sword_angle = self.swing(r, 35, -70, 0), self.swing(r, -72, -150, 8)
            lunge = 0
            arm_angle -= 5 * calm
            sword_angle -= 3 * calm
        arm = self.turned(lunge, -52, arm_angle)
        hand_x, hand_y = arm([(23, 0)])[0]
        sword = self.turned(hand_x, hand_y, sword_angle)
        self.poly(at_arm(sword([(-1, 4), (10, 8), (23, 11), (36, 10.5), (49, 6), (62, -3),
                            (48, 0), (35, 3), (22, 3), (10, 1), (-1, -3)])),
                  self.weapon_color(r), DARK, 1.5)
        self.line(at_arm(sword([(-8, -1), (0, 0)])), DARK, 5)
        self.line(at_arm(sword([(0, -7), (0, 8)])), "#FAC775", 3)
        limb = at_arm(arm([(0, 0), (21, 0)]))
        self.line(limb, GREEN_DARK, 8)
        self.line(limb, GREEN_LIGHT, 4)
        x, y = at_arm([(0, -52)])[0]
        self.circle(x, y, 5, color, GREEN_DARK, 1.5)

    def draw_backpack(self, r, at):
        """The life support of an astronaut, strapped tightly to his back."""
        on = r.stone == 0 and r.health > 0
        white, gray = ("#E3E6EC", "#B4BAC6") if r.stone == 0 else ("#C9CCD1", STONE)
        strap = self.curve([(-8, -65), (-2, -64), (2, -58), (0, -51), (-8, -46)], 4)
        self.line(at(strap), RED_DARK, 5)
        self.line(at(strap), gray, 2.4)
        power = self.power(r)
        if power:                                    # steam hisses out of the top, and the box glows
            x, y = at([(-12, -67)])[0]
            gap, long = 0.05, 0.5
            first = int(self.clock / gap)
            for k in range(10, -1, -1):              # the oldest cloud first
                old = (self.clock - (first - k) * gap) / long
                if old < 1:
                    wave = math.sin((first - k) * 2.4)
                    self.circle(x - r.facing * (4 + 20 * old) - r.vx * 0.35 * old * long + 4 * wave * old,
                                y + 2 - (18 + 32 * power) * old, (2.2 + 7 * old + wave * old) * (0.4 + 0.6 * power),
                                self.blend("#F4F7FB", "#3A414D", old ** 0.8))
            for size, share in ((5, 0.35), (2.5, 0.7)):
                q = size * power
                self.poly(at([(-6, -68 - q), (-13 - q / 2, -68 - q), (-16.5 - q, -65 - q / 2), (-16.5 - q, -39 + q / 2),
                              (-13 - q / 2, -36 + q), (-6, -36 + q)]), self.blend("#3A414D", "#FF9A3C", share * power), "")
            white, gray = self.blend(white, "#FFE2A8", power), self.blend(gray, "#FF9A3C", 0.8 * power)
        lamp = "#7DF0B0" if on and int(self.clock * (12 if power else 1.6)) % 2 else "#3E7D66"
        box = [(-6, -68), (-13, -68), (-16.5, -65), (-16.5, -39), (-13, -36), (-6, -36)]
        self.poly(at(box), white, "")
        self.poly(at([(-13, -68), (-16.5, -65), (-16.5, -39), (-13, -36), (-13.6, -39), (-13.6, -65)]), gray, "")
        self.line(at([(-13.2, -59), (-6.6, -59)]), self.blend(RED_MID, "#FF7A1E", power), 3.2)
        for y in (-46, -42):
            self.line(at([(-12, y), (-8, y)]), gray, 1.6)
        self.poly(at(box), "", RED_DARK, 1.8)
        self.circle(*at([(-10, -52.5)])[0], 1.9, lamp, RED_DARK, 1)

    # One leg while running: moment, thigh to the front, bend of the knee, toes down. In degrees.
    RUN = ((0.00, 27, 14, -6), (0.16, 4, 26, 0), (0.35, -27, 10, 30), (0.52, -14, 82, 62),
           (0.70, 30, 98, 45), (0.87, 44, 48, 6))

    def run_leg(self, moment):
        """The angles of a running leg, smooth between the moments in RUN."""
        moment, keys = moment % 1, self.RUN
        n = len(keys)
        k = max(i for i in range(n) if keys[i][0] <= moment)
        a, b, c, d = (keys[(k + i) % n] for i in (-1, 0, 1, 2))
        t = (moment - b[0]) / ((c[0] - b[0]) % 1)
        return [b[i] + t / 2 * (c[i] - a[i] + t * (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]
                                                   + t * (3 * (b[i] - c[i]) + d[i] - a[i]))) for i in (1, 2, 3)]

    def draw_gunner(self, r, color):
        """Big round helmet, thin bent body, long legs and a ray gun."""
        at, at_arm = self.crouched(r)

        # Agile: always on his toes, never quite still, and he looks around with quick jerks.
        # He never walks, he runs: he pushes off, flies a moment and pulls his heels up behind him.
        calm, walk = self.manner(r, 0.5)
        still, beat = calm * (1 - abs(walk)), self.clock * 7
        running = r.on_ground and not (r.special or r.roll or r.flip or r.stun or r.down_timer or r.blocking
                                       or r.stone > 0 or r.health <= 0 or r.duck > 0.2)
        run = min(1, 1.6 * abs(walk)) if running else 0         # his legs keep running while he shoots
        moment = self.turning(r, math.copysign(3.0, walk))
        legs = []
        for side, (foot, lift) in zip((-1, 1), self.stride(r, 12, 14, 15)):
            if running:
                foot, lift = 12 * side, 3.5 * still * max(0, side * math.sin(beat))
            knee, sole = (foot * 0.7 + 3 * side, -16 - lift / 2), (foot, -4 - lift)
            thigh, bend, toes = self.run_leg(moment + (0.5 if side > 0 else 0))
            a, b = math.radians(thigh), math.radians(thigh - bend)
            fast_knee = 15 * math.sin(a), -31 + 15 * math.cos(a)
            fast_sole = fast_knee[0] + 14 * math.sin(b), fast_knee[1] + 14 * math.cos(b)
            knee, sole = (tuple(p + (q - p) * run for p, q in zip(*two))
                          for two in ((knee, fast_knee), (sole, fast_sole)))
            c, s = math.cos(math.radians(toes * run)), math.sin(math.radians(toes * run))
            shoe = [(sole[0] + x * c - y * s, sole[1] + x * s + y * c)
                    for x, y in ((-5, -1), (5, -1), (9, 4), (-5, 4))]
            legs.append((knee, sole, shoe, foot * 0.4 * (1 - run)))
        # The lower foot stands on the floor, but between two steps he is in the air.
        air = max(0, math.sin(math.pi * (moment % 0.5 - 0.35) / 0.15)) if moment % 0.5 > 0.35 else 0
        drop = -run * (max(y for leg in legs for x, y in leg[2]) + 3 * air)
        bob = drop - 2.6 * still * abs(math.sin(beat))
        lean = calm * (18 * walk + 3)
        looks = (0, -16, 5, 5, 14, -6)
        look, since = int(self.clock / 0.7), self.clock / 0.7 % 1
        look = looks[(look - 1) % 6] + (looks[look % 6] - looks[(look - 1) % 6]) * min(1, since / 0.16)
        upright, upright_arm = at, at_arm

        def at(points):
            return self.posed(upright, lean, 31)([(x, y + bob * min(1, -y / 25)) for x, y in points])

        def at_arm(points):
            return self.posed(upright_arm, lean, 31, 0, 1.4 * bob, True)(points)

        def limb(points, width, fill, at=at):
            self.line(at(points), RED_DARK, width + 4)
            self.line(at(points), fill, width)

        def leg_at(points):
            return upright([(x, y + drop) for x, y in points])

        for (knee, sole, shoe, middle), way, fill in zip(legs, (-1, 1), (RED_MID, color)):
            half = ((middle + knee[0]) / 2 + way * (1 - run), (knee[1] - 31) / 2 - 1.5 * (1 - run))
            limb([(0, -31), half, knee, sole], 5, fill, leg_at)
            self.poly(leg_at(shoe), RED_DARK, "")

        # The body bends backwards like in the sketch.
        limb([(1, -62), (-4, -57), (-6, -51), (-4, -43), (-1, -36), (0, -30)], 7, color)
        for x, y in ((-6, -51), (-4, -44), (-1, -37)):
            self.line(at([(x - 3, y), (x + 3, y)]), RED_DARK, 1.5)

        self.draw_backpack(r, at)

        # Head: a glass visor in front, the rest is painted metal.
        x, y = at([(1, -73)])[0]
        self.circle(x, y, 14, color, RED_DARK, 2)
        rim = [(1 + 14 * math.cos(math.radians(a)), -73 + 14 * math.sin(math.radians(a)))
               for a in range(-58, 59, 12)]
        curve = [(8.5 - 4 * math.cos(math.radians(a)), -73 + 12 * math.sin(math.radians(a)))
                 for a in range(80, -81, -20)]
        # Placed around the middle of the head, so it stays round while ducking.
        spin = self.rolled(r) * r.facing + r.angle + r.facing * math.radians(lean + look * still)
        c, s = math.cos(spin), math.sin(spin)

        def on_head(points):
            return [(x + (px - 1) * r.facing * c - (py + 73) * s,
                     y + (px - 1) * r.facing * s + (py + 73) * c) for px, py in points]
        glass = "#FFFFFF" if r.special else "#FFE9E6"
        if r.special == "glow":              # a warning before the flash
            gx, gy = on_head([(11, -73)])[0]
            size = r.special_time / r.spec.special.glow_time
            for k in range(8):
                a = k * math.pi / 4 + self.clock * 6
                self.line([(gx + 8 * math.cos(a), gy + 8 * math.sin(a)),
                           (gx + (12 + 14 * size) * math.cos(a),
                            gy + (12 + 14 * size) * math.sin(a))], "#FFF3B0", 2)
        self.poly(on_head(rim + curve), glass, RED_DARK, 1.5)
        left = r.health / r.spec.health              # his glass breaks, and there is nothing behind it
        for below, way in GLASS_CRACKS:
            if left < below:
                self.line(on_head(way), RED_DARK, 1.3)
        for below, hole in GLASS_HOLES:
            if left < below:
                self.poly(on_head(hole), "#000000", RED_DARK, 0.8)
        self.line(on_head([(-7, -79), (-3, -83)]), RED_LIGHT, 2)

        # Ray gun: a drop with cooling ribs. It kicks back with every shot.
        kick = 0
        if r.attack_phase in ("active", "recover"):
            since = r.attack_time - r.attack.windup_time
            kick = max(0, 1 - since / 0.18) * (5 + 6 * r.attack_charge)
        elif r.attack_phase == "windup":
            kick = 2 * r.attack_time / r.attack.windup_time
        kick += calm * run * (1 + math.sin(4 * math.pi * moment))         # swings a little with his steps
        gun = self.turned(17 - kick, -57, -1.6 * kick - 0.8 * lean)
        limb([(-4, -50), (4, -45), (13 - kick, -47)], 4, RED_LIGHT, at_arm)
        self.poly(at_arm(gun([(-3, 4), (4, 4), (2, 15), (-4, 15)])), RED_MID, RED_DARK, 1.5)
        self.poly(at_arm(gun([(19, -1.5), (10, -5), (3, -8), (-4, -8.5), (-9, -5), (-10, 0),
                              (-9, 5), (-4, 7), (3, 6), (10, 4), (19, 1.5)])),
                  self.weapon_color(r), RED_DARK, 1.5)
        for px, half in ((-5, 6), (0, 6), (5, 5)):
            self.line(at_arm(gun([(px, -half), (px, half)])), RED_MID, 2)
        self.line(at_arm(gun([(-9, -1), (12, -1)])), RED_DARK, 1.5)
        if r.charge:                         # a ball of energy grows at the tip
            x, y = at_arm(gun([(22, 0)]))[0]
            self.circle(x, y, 2 + 8 * r.charge, "#FF8C28")
            self.circle(x, y, 1 + 4.5 * r.charge, "#FFFFFF")

    def draw_light(self, r):
        """The cone of light from the visor. It is brightest close to him."""
        s = r.spec.special
        x, y = r.visor()
        cone = self.turned(x, y, math.degrees(r.angle) + (0 if r.facing > 0 else 180))
        for share, fill in ((1, "#5E6068"), (0.75, "#85857F"), (0.5, "#B9B69C"), (0.25, "#FFF8D6")):
            edge = [(s.reach * share * math.cos(a), s.reach * share * math.sin(a))
                    for a in (s.angle * k / 8 for k in range(-8, 9))]
            self.poly(cone([(0, 0)] + edge), fill, "")

    # edge, middle and deepest part of the glass, the arms of the galaxy, their light
    GLASS = ("#C9CFDC", "#858BA9", "#46427A", "#FF8FD2", "#FFDDF2")

    def draw_glass_head(self, r, body, color):
        """Her whole head is milky glass, a little pointed in front. A galaxy turns inside."""
        still, power = r.stone > 0 or r.health <= 0, self.power(r)
        now = 0 if still else self.clock
        turn = self.turning(r, 0 if still else 1.1 + 11 * power)     # faster with her power
        edge, middle, deep, arms, light = self.GLASS
        glass = [edge, self.blend(middle, "#B98BD8", 0.6 * power), self.blend(deep, "#8A2FC4", 0.8 * power),
                 self.blend(arms, "#FFE4F6", 0.7 * power), self.blend(light, "#FFFFFF", power)]
        if color != COLORS[3]:                       # hit, stunned or stone: the glass shows it too
            glass = [self.blend(paint, color, 0.9 if r.stone > 0 else 0.55) for paint in glass]
        edge, middle, deep, arms, light = glass
        head = [(-14, -60), (15, -60.5), (19, -63), (19.5, -67), (17.5, -73), (14, -79), (9, -84),
                (3, -87), (-4, -88), (-10, -86.5), (-15, -82.5), (-18, -76), (-18.5, -69), (-17, -63)]
        for size, share in ((1.24, 0.3), (1.12, 0.6)) if power else ():      # a glow around her head
            big = 1 + (size - 1) * power
            self.poly(body([(0.5 + (x - 0.5) * big, -74 + (y + 74) * big) for x, y in head]),
                      self.blend("#3A414D", "#FF8FD2", share * power), "")
        self.poly(body(head), edge, "")

        def oval(x, y, wide, high, tilt=0.0):
            c, s = math.cos(tilt), math.sin(tilt)
            return body([(x + wide * math.cos(k * math.tau / 20) * c - high * math.sin(k * math.tau / 20) * s,
                          y + wide * math.cos(k * math.tau / 20) * s + high * math.sin(k * math.tau / 20) * c)
                         for k in range(20)])
        # The glass gets clearer towards its middle, so the galaxy seems to float deep inside.
        for size, share in ((1.0, 0.4), (0.88, 1.0)):
            self.poly(oval(-1, -74, 16.8 * size, 11.8 * size), self.blend(edge, middle, share), "")
        x, y, tilt, flat = -4, -74.5, -0.25, 0.66
        for size, share in ((12, 0.35), (10, 0.7), (7.5, 1.0)):
            self.poly(oval(x, y, size, size * 0.74, tilt), self.blend(middle, deep, share), "")
        c, s = math.cos(tilt), math.sin(tilt)
        for side in (0, math.pi):                    # two arms wind around a bright middle
            way = []
            for k in range(12):
                far, a = 11.8 * (0.12 + 0.08 * k), side + turn - 0.36 * k
                px, py = far * math.cos(a), far * math.sin(a) * flat
                way.append((x + px * c - py * s, y + px * s + py * c))
            self.line(body(way), self.blend(middle, arms, 0.55), 2.4)
            self.line(body(way[:9]), arms, 1.9)
            self.line(body(way[:5]), light, 1.1)
        self.poly(oval(x, y, 3.6 + 2.4 * power, 2.7 + 1.8 * power, tilt), light, "")
        self.poly(oval(x, y, 2.2 + 1.6 * power, 1.7 + 1.2 * power, tilt), "#FFFFFF", "")
        for k, (sx, sy) in enumerate(((-13, -80), (-14, -68), (3.5, -83), (3, -66.5), (-7, -84))):
            size = 0.75 + 0.3 * math.sin(now * 3 + k * 2) + 0.7 * power
            self.circle(*body([(sx, sy)])[0], size, ("#FFFFFF", arms)[k % 2])

        self.poly(body(head), "", PINK_DARK, 2)
        self.line(body([(-14.6, -76), (-12.2, -81), (-7.5, -84.4)]), "#FFFFFF", 2.6)     # the glass shines
        self.circle(*body([(-15.2, -71.8)])[0], 1.2, "#FFFFFF")
        self.line(body([(-11, -62.6), (0, -62.4)]), "#FFFFFF", 1.3)
        # Face: a round lamp as an eye and a straight, dark mouth. It never moves.
        self.circle(*body([(9, -76)])[0], 2.8, "#FFFFFF", PINK_DARK, 1.8)
        self.poly(body([(4.5, -69.5), (18.7, -69.5), (19.5, -67), (19.1, -65), (4.5, -65)]), PINK_DARK, "")

    def draw_ringer(self, r, color):
        """Dome head, a dress-shaped body and no legs: she floats on rings of wind."""
        at, at_arm = self.crouched(r)
        # Spaced out: she drifts along a slow eight as if there was no gravity. Head and arm are not
        # attached to anything, they float after her.
        calm, walk = self.manner(r, 0.5)
        now = self.clock * 1.15
        drift, sway_up, tilt = 5 * calm * math.sin(now), 3.5 * calm * math.sin(2 * now), 5 * calm * math.sin(now + 1.1)
        bob = 0 if r.stun > 0 or r.down_timer > 0 else 2 * (1 - calm) * math.sin(self.clock * 4) + sway_up - 2.5 * calm
        # She leans into her movement, so the wind trails behind.
        lean = max(-1, min(1, r.facing * r.vx / 300)) * (0 if r.stun > 0 or r.roll else 1)

        lean *= 1 + 0.9 * calm

        def body(points):
            c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
            return at([(x * c - (y + 40) * s - (y + 30) * 0.10 * lean + drift, -40 + x * s + (y + 40) * c + bob)
                       for x, y in points])

        def head(points):                            # floats above her and comes a moment later
            far = calm * (2.5 + 2 * math.sin(now * 1.6))
            return body([(x + calm * (2 * math.sin(now - 0.9) - 2.5 * walk), y - far) for x, y in points])

        def ring(x, y, wide, high):
            return [(x + wide * math.cos(k * math.pi / 8), y + high * math.sin(k * math.pi / 8))
                    for k in range(16)]

        # Wind: three rings that shrink towards the ground. Stronger while gliding.
        push = 1.25 if r.jets_on or not r.on_ground else 1.0
        for k, (y, wide) in enumerate(((-20, 12), (-11, 8), (-4, 4.5))):
            sway = (1.5 + k) * math.sin(self.clock * 9 - k * 1.3)
            x = sway * (1 - 0.6 * calm) - 5 * lean * (k + 1) + drift * (1 - k / 3)
            self.poly(at(ring(x, y + bob * (1 - k / 3), wide * push, 3.4 - 0.6 * k)),
                      "", (PINK_LIGHT, color, PINK_MID)[k], 3)

        # Body: narrow at the neck, wide at the hem. The hem flies up in a pirouette.
        twirl = math.sin(math.pi * min(1, r.roll / r.roll_length)) if r.roll else 0
        if twirl:
            self.draw_twirl(r, twirl, front=False)
        out, up = 9 * twirl, 5 * twirl
        self.poly(body([(-4, -61), (5, -61), (18 + out, -28 - up), (-17 - out, -26 - up)]),
                  color, PINK_DARK)
        self.poly(body([(-15 - out * 0.8, -31 - up), (16.5 + out * 0.8, -32.5 - up),
                        (18 + out, -28 - up), (-17 - out, -26 - up)]), PINK_MID, PINK_DARK, 1.5)
        self.line(body([(-3, -57), (-10, -34)]), PINK_LIGHT, 1.5)

        self.draw_glass_head(r, head, color)

        # Arm: a floating tube. The beam comes out of its open end.
        kick = 0
        if r.attack_phase == "windup":
            kick = 5 * r.attack_time / r.attack.windup_time
        elif r.attack_phase:
            kick = max(0, 5 - 40 * (r.attack_time - r.attack.windup_time))
        kick += 3 * (r.charge or 0)

        # It turns to where she aims, quickly at the start and back at the end.
        turn = math.atan2(math.sin(r.aim - r.angle), math.cos(r.aim - r.angle) * r.facing)
        share = min(1, (r.charge or 0) / 0.12)
        if r.attack_time is not None:
            s = r.attack
            left = s.windup_time + s.hit_time + s.recover_time - r.attack_time
            share = min(1, max(r.attack_time / 0.05, r.attack_charge / 0.12), max(0, left) / 0.08)
        c, s = math.cos(turn * share), math.sin(turn * share)

        if r.roll and share:                 # the arm does not turn with her while she aims
            at_arm = r.place

        def arm(points):
            return at_arm([(3 + (x - 3 - kick) * c - (y + 43) * s + drift * 0.6 + calm * (2 + 1.5 * math.sin(now * 1.6 + 2)),
                            -43 + (x - 3 - kick) * s + (y + 43) * c + bob * 0.5 + 2.5 * calm * math.sin(now * 1.6 + 1))
                           for x, y in points])
        tube = ([(20, -49), (22, -46), (22, -40), (20, -37)]
                + [(3 + 6 * math.cos(math.radians(a)), -43 + 6 * math.sin(math.radians(a)))
                   for a in range(90, 271, 30)])
        self.poly(arm(tube), self.weapon_color(r), PINK_DARK, 1.5)
        self.poly(arm(ring(20.5, -43, 2.6, 6)), PINK_MID, PINK_DARK, 1.5)
        if twirl:
            self.draw_twirl(r, twirl, front=True)
        if r.charge:                          # rings gather in front of the tube
            for k in range(3):
                share = (self.clock * 2 + k / 3) % 1
                size = (3 + 13 * (1 - share)) * r.charge
                self.poly(arm(ring(25 + 14 * (1 - share), -43, size * 0.4, size)), "",
                          DAMAGE_COLORS[3] if r.charge < 1 else "#FFFFFF", 2)

    @staticmethod
    def curve(points, steps=6, closed=False):
        """A smooth line through these points."""
        n = len(points)
        out = []
        for i in range(n if closed else n - 1):
            a, b, c, d = (points[k % n] if closed else points[min(n - 1, max(0, k))]
                          for k in range(i - 1, i + 3))
            for k in range(steps):
                t = k / steps
                out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t
                                        + (3 * q - p - 3 * r + s) * t ** 3)
                                 for p, q, r, s in zip(a, b, c, d)))
        return out if closed else out + [points[-1]]

    def draw_sai(self, at, hot=0.0, glow=False, long=0.0):
        """A dagger with two prongs. (0, 0) is the hand, at() puts the points into the arena.
        It glows for a cut, and then light makes it longer."""
        if glow:
            beat = 1 + 0.15 * math.sin(self.clock * 16)
            self.poly(at([(0, -6 * beat), (24, -5.5 * beat), (39 + long, 0), (24, 5.5 * beat), (0, 6 * beat)]), CUT, "")
        metal = self.blend(METAL, HOT, hot)
        for side in (-1, 1):
            prong = at([(3, 0), (4.5, 5.5 * side), (8.5, 8 * side), (14, 7.2 * side), (16.5, 8.8 * side)])
            self.line(prong, DARK, 4.4)
            self.line(prong, metal, 2)
        self.line(at([(-9, 0), (3, 0)]), DARK, 5.4)
        self.line(at([(-8, 0), (2, 0)]), GRIP, 2.6)
        self.poly(at([(3, -2.6), (24, -1.8), (33, 0), (24, 1.8), (3, 2.6)]), metal, DARK, 1.5)
        self.poly(at([(4, 0.3), (31, 0.2), (24, 1.2), (4, 1.9)]), self.blend(METAL_DARK, HOT_MID, hot), "")
        if glow:
            self.poly(at([(6, -1.3), (24, -1.2), (33 + long, 0), (24, 1.2), (6, 1.3)]), CUT_LIGHT, "")
        self.circle(*at([(3, 0)])[0], 2.6, "#FAC775", DARK, 1.2)

    def draw_mark(self, r):
        """A sai has hit him: four corners close in on him until the next cut."""
        x, y = r.middle()
        left = r.marked / NINJA.throw.mark_time
        far = 36 + 20 * left + 2 * math.sin(self.clock * 12)
        turn = self.clock * 1.5
        for k in range(4):
            a = turn + k * math.pi / 2
            corner = [(x + far * math.cos(a + d), y + far * math.sin(a + d)) for d in (-0.3, -0.15, 0, 0.15, 0.3)]
            for width, paint in ((6.5, DARK), (3.4, CUT)):
                self.line(corner, paint, width)
                self.line([(x + far * math.cos(a), y + far * math.sin(a)),
                           (x + (far - 11) * math.cos(a), y + (far - 11) * math.sin(a))], paint, width)

    def draw_thrown_sai(self, sai):
        # Its position is the tip, and a stuck one sits a little inside.
        at = self.turned(sai.x, sai.y, math.degrees(math.atan2(sai.way[1], sai.way[0])))
        if not sai.stuck:
            for y, long in ((-6, 26), (0, 40), (6, 26)):
                self.line(at([(-46, y), (-46 - long, y)]), NINJA_LIGHT, 1.8)
        inside = 7 if sai.stuck else 0
        self.draw_sai(lambda points: at([(x - 33 + inside, y) for x, y in points]),
                      0 if sai.stuck else sai.charge)

    def draw_ninja(self, r, color):
        """A thin dark body with a poison green scarf, a black face with three
        infrared lights, legs like springs and a sai in each hand."""
        if r.special == "mist":
            self.draw_mist(r)
            return
        at, at_arm = self.crouched(r)
        # The poison comes out of his spikes: they swell while he brews and then spray it.
        swell = spray = 0.0
        if r.special == "brew":
            swell = min(1, r.special_time / r.spec.special.ready_time)
            spray = max(0.0, swell - 0.35)
        elif r.cloud:
            swell = spray = max(0.0, 1 - (r.cloud.spec.stay_time - r.cloud.left) / 0.5)
        if swell:                              # he bends down, and shakes a little
            upright, upright_arm, shake = at, at_arm, 1.3 * swell * math.sin(self.clock * 75)
            low = 1 - 0.13 * math.sin(math.pi / 2 * swell)
            at = lambda points: upright([(x + 0.10 * swell * (-22 - y) + shake, y * low) for x, y in points])
            at_arm = lambda points: upright_arm([(x + 0.10 * swell * (-22 - y) + shake, y * low) for x, y in points])
        fading = max(0.0, r.teleport - r.spec.throw.teleport_lag)
        if fading:                             # he shrinks to a green flash and grows out of one
            total = r.spec.throw.teleport_time
            there = abs(2 * fading / total - 1)     # 1 is all of him, 0 nothing
            leaving = fading > total / 2
            self.draw_portal(*r.middle(), 1 - there, r.facing)
            if leaving and r.sais:             # it shows where he will come out
                sai = r.sais[0]
                self.draw_portal(sai.x, min(sai.y, FLOOR - 44), 0.6 * (1 - there), -r.facing)
            if there < 0.12:
                return
            whole, whole_arm = at, at_arm
            thin, tall = there ** 1.3, 1 + 0.25 * (1 - there)

            def squeeze(points):
                return [(x * thin, -44 + (y + 44) * tall) for x, y in points]
            at = lambda points: whole(squeeze(points))
            at_arm = lambda points: whole_arm(squeeze(points))
            color = self.blend("#FFFFFF", color, there)
            tint = lambda paint: self.blend("#FFFFFF", paint, there)
        elif r.stone > 0:
            tint = lambda paint: self.blend(paint, STONE, 0.75)
        else:
            tint = lambda paint: paint
        steel, shade, bright, dark_green = (tint(p) for p in (NINJA_STEEL, NINJA_SHADE, NINJA_BRIGHT, NINJA_DEEP))
        at_head = at
        # On a wall he keeps climbing while he attacks: his body, his legs and one hand stay
        # there, only his head and the other arm turn to the enemy.
        turned = r.climb and r.facing != r.climb
        if turned:
            out, out_arm = at, at_arm
            at = lambda points: out([(-x, y) for x, y in points])
            at_arm = lambda points: out_arm([(-x, y) for x, y in points])
            at_head = lambda points: at([(18 - x, y) for x, y in points])
        eyes_on = r.stun == 0 and r.down_timer == 0 and r.stone == 0 and r.health > 0
        reach = lift = longer = 0.0            # how far the front hand is, and how high
        ready = r.cutting and self.stabbing(r) or any(foe.marked > 0 for foe in self.arena.robots if foe is not r)
        stab = self.stabbing(r)
        if stab:
            reach = self.swing(r, 0, -7, r.spec.stab.reach - (14 if r.cutting else 28))
            longer = max(0.0, self.swing(r, 0, 0, r.attack.reach - r.spec.stab.reach - 14))
        elif r.attack_time is not None or r.charge is not None:
            back = self.swing(r, 0, 1, -1)     # 1 behind his head, -1 after the throw
            reach, lift = (-24 * back, 17 * back) if back > 0 else (-20 * back, -8 * back)
        thrown = not stab and r.attack_phase in ("active", "recover")
        holds = [r.armed > 0 and not (thrown and r.attack_landed), r.armed > 1 or thrown and r.armed > 0]

        def limb(points, width, fill, at=at):
            self.line(at(points), NINJA_EDGE, width + 3.4)
            self.line(at(points), fill, width)

        def arm(hand, fill, armed, tilt, front):
            x, y = hand
            shoulder = (-11, -62) if front else (-6, -62)
            at_arm = arms
            if front and turned:               # the same shoulder, but he reaches outwards
                shoulder, at_arm = (11, -62), out_arm
            limb([shoulder, ((shoulder[0] + x) / 2 - 1, (shoulder[1] + y) / 2 + 5), hand], 3.8, fill, at_arm)
            if armed:
                turn = self.turned(x, y, tilt)
                self.draw_sai(lambda points: at_arm(turn(points)), (r.charge or 0) if front else 0,
                              ready, longer if front == (r.hand == 0 or turned) else 0)
            else:
                self.circle(*at_arm([hand])[0], 3.4, bright, NINJA_EDGE, 1.4)

        arms = at_arm
        climbing = bool(r.climb)
        steps = 0.11 * r.y                     # climbing moves his hands and feet in turns
        front, behind = (8, -47), (5, -55)
        if stab:
            front, behind = ((8 + reach, -48), behind) if r.hand == 0 or turned else (front, (5 + reach + 4, -54))
        else:
            front = (8 + reach, -47 - lift)
        tilt = 0
        if climbing:
            high = 9 * math.sin(steps)
            behind, tilt = (-2, -66 - high), -14
            if turned:
                front = 17 + reach * (1 if reach > 0 else 0.7), -52 - lift
            else:
                front = -2, -66 + high
        self.draw_scarf(r, at, color, dark_green, swell, spray, eyes_on)
        arm(behind, shade, holds[1], tilt, False)

        # Legs: a thigh, and a springy blade instead of a foot.
        if climbing:
            feet = (3, 9 + 6 * math.sin(steps)), (6, 9 - 6 * math.sin(steps))
        else:
            feet = self.stride(r, 12, 15, 20)
        for (foot, up), side, fill in zip(feet, (-1, 1), (shade, steel)):
            foot -= 6
            knee = (foot + 7, -22 - up * 0.7)
            blade = at(self.curve([knee, (foot - 3, -13 - up), (foot - 3.5, -6 - up),
                                   (foot + 2, -2.2 - up), (foot + 10, -2.4 - up)], 4))
            self.line(blade, NINJA_EDGE, 6)
            self.line(blade, METAL if side > 0 else METAL_DARK, 2.6)
            limb([(-1.5 + 1.5 * side, -33), knee], 5, fill)
            self.circle(*at([knee])[0], 3, color if side > 0 else shade, NINJA_EDGE, 1.4)

        # A spine of thin discs, the hips and a chest like a wedge. While he brews, the poison
        # rises: the discs light up one after the other, from below, and then the V.
        for k in range(4):
            x, y, lit = 0.2 * k, -49 + 4.3 * k, min(1.0, max(0.0, 4 * swell - (3 - k)))
            self.poly(at([(x - 5, y), (4, y), (4, y + 3.4), (x - 5, y + 3.4)]),
                      self.blend(tint(METAL_DARK if k % 2 else METAL), COLORS[4], lit), NINJA_EDGE, 1.3)
        self.poly(at([(-8, -35), (6, -35), (3, -28), (-5, -28)]), steel, NINJA_EDGE)
        chest = [(-15, -66), (11, -66), (5, -49), (-5, -48)]
        self.poly(at(chest), steel, "")
        self.poly(at([(-15, -66), (-8, -66), (-3, -48.3), (-5, -48)]), shade, "")
        self.poly(at(chest), "", NINJA_EDGE)
        self.line(at([(-2, -62), (1, -53), (6, -62)]), self.blend(color, "#F4FFC9", swell), 2 + 1.2 * swell)
        self.poly(at([(-10, -68), (10, -69), (13, -64), (-13, -63)]), self.blend(color, "#F4FFC9", 0.6 * swell),
                  NINJA_EDGE, 1.5)

        # While he aims a throw, his eyes shine brighter and show where it will go.
        eye = self.blend(INFRARED, "#FF8A6B", r.charge or 0)
        eyes = ((8, -79), (12.7, -78.9), (17.3, -78.7))
        if r.charge and eyes_on:
            for (x, y), drift in zip(eyes, (-0.03, 0.07, 0.02)):
                for k in range(8):
                    a, b = 60 * r.charge * k / 8, 60 * r.charge * (k + 1) / 8
                    self.poly(at_head([(x + a, y + a * drift - 1), (x + b, y + b * drift - 1 - b * 0.01),
                                  (x + b, y + b * drift + 1 + b * 0.01), (x + a, y + a * drift + 1)]),
                              self.blend(eye, "#313844", (k / 8) ** 0.8), "")

        helmet = [(-9, -80), (-2, -88), (8, -90), (24, -79), (13, -69), (-2, -68.5), (-8, -72)]
        self.poly(at_head(helmet), steel, "")
        self.poly(at_head([(-9, -80), (-2, -88), (1, -88.6), (-3, -78), (0, -68.5), (-2, -68.5), (-8, -72)]), shade, "")
        self.poly(at_head(helmet), "", NINJA_EDGE)
        self.poly(at_head([(4, -82.5), (20, -80.5), (21.5, -77.5), (6, -75.5)]),
                  PIT, NINJA_EDGE, 1.2)
        for spot in eyes:
            x, y = at_head([spot])[0]
            if not eyes_on:
                self.circle(x, y, 1.5, "#5A1510")
                continue
            for size, share in ((3.3, 0.22), (2.5, 0.5), (1.9, 0.8)):
                self.circle(x, y, size * (1 + 0.25 * (r.charge or 0)), self.blend(PIT, eye, share))
            self.circle(x, y, 1.5, self.blend("#FF5A45", "#FFC2AE", r.charge or 0))
            self.circle(x, y, 0.8, "#FFE3D6")

        arm(front, steel, holds[0], 0 if turned else tilt, True)
        self.poly(at([(-18, -68), (-8, -68), (-6, -59), (-14, -57)]), bright, NINJA_EDGE)

    def draw_scarf(self, r, at, color, dark, swell, spray, awake):
        """Two loose ends that blow behind him: flat when he runs, up when he falls. His poison
        streams out of them."""
        run = max(-0.4, min(1.0, r.vx * r.facing / r.spec.walk_speed))
        fall = max(-1.0, min(1.0, r.vy / 700)) if not r.on_ground and not r.climb else 0.0
        wind = 1.0 if awake else 0.0
        for k, paint in ((1, dark), (0, color)):
            way = math.atan2(0.35 - 0.3 * run - 0.9 * fall - (0.25 + 0.45 * (1 - k)) * swell + 0.22 * k + 0.7 * (1 - wind),
                             -0.55 - 0.6 * max(run, 0.0) - 0.3 * wind)
            c, s = math.cos(way), math.sin(way)
            middle = []
            for q in range(8):
                far = (27 + 5 * max(run, 0) - 3 * k) * q / 7
                wave = wind * 0.55 * q * math.sin(self.clock * (9 + 5 * max(run, 0)) - 0.9 * q + 1.3 * k)
                middle.append((-9 + far * c - wave * s, -65.5 + 3 * k + far * s + wave * c))
            half = lambda q: (2.7 - 0.12 * q) * (1 + 0.5 * swell * q / 7)
            edge = [(x + s * half(q), y - c * half(q)) for q, (x, y) in enumerate(middle)]
            edge += [(x - s * half(q), y + c * half(q)) for q, (x, y) in reversed(list(enumerate(middle)))]
            self.poly(at(edge), self.blend(paint, "#F4FFC9", 0.7 * swell), NINJA_EDGE, 1.4)
            if spray:                          # it gets wider and darker on its way
                (tx, ty) = middle[-1]
                for p in range(11):
                    share = (p / 11 + self.clock * 3.0 + 0.4 * k) % 1
                    far, side = 4 + 80 * share, 15 * share * math.sin(self.clock * 19 + 2.4 * p + 3 * k)
                    (x, y), = at([(tx + c * far - s * side, ty + s * far + c * side + 12 * share * share)])
                    size = (3 + 9.5 * share) * min(1, 2 * spray) * (1 - 0.4 * share)
                    self.circle(x, min(y, FLOOR - size), size, self.blend("#E4FF9C", "#3F8A2C", share), "", 0)

    # ---- the old bot ----

    def old_colors(self, color):
        """His body, belly, light spots and edges, then his plants, their shadow and their
        edges, and his magic. Everything turns gray when he is petrified."""
        if color == COLORS[7]:
            return OLD_BODY, OLD_MID, OLD_LIGHT, OLD_DARK, MOSS, MOSS_MID, MOSS_DARK, MAGIC
        if color == STONE:
            return STONE, "#80848A", "#C9CCD1", "#3A3D42", "#8B8F95", "#74787E", "#3A3D42", "#B9BCC1"
        return (color, self.blend(color, OLD_DARK, 0.3), "#FFFFFF", OLD_DARK, MOSS, MOSS_MID, MOSS_DARK, MAGIC)

    def draw_old(self, r, color):
        """Bent, with a big head and a hump full of moss, and a crooked wooden staff."""
        main, low, light, edge, moss, _, moss_dark, magic = self.old_colors(color)
        r.wand = None                                # where the top of his staff is, for the string of light
        if r.bowling:
            self.draw_boulder(r, color)
            return
        press, shift = self.crouched(r)
        bob = 0.7 * math.sin(self.clock * 2) * (r.stun == 0)
        awake = r.stun == 0 and r.down_timer == 0 and r.stone == 0 and r.health > 0
        body = lambda points: press([(x, y + bob) for x, y in points])

        def bolt(x, y, size=1.6, fill=light):
            self.circle(*body([(x, y)])[0], size, fill, edge, 1)

        # The staff: where his hand is, how far the staff leans, and the ball in its fork.
        s, poking = r.spec.special, self.stabbing(r)
        hand_x, hand_y, lean, ball = 53, -45, 0.0, 0.0
        if poking:
            hand_x = self.swing(r, 53, 50, 60)       # raises it and rams it into the ground
            hand_y = self.swing(r, -45, -84, -44)
            lean = self.swing(r, 0, -10, 4)
            ball = 5.0
            bob += self.swing(r, 0, -3, 4)
        elif r.attack_time is not None or r.charge is not None:
            hand_x = self.swing(r, 53, 61, 60)
            hand_y = self.swing(r, -45, -56, -50)
            lean = self.swing(r, 0, 8, 24)
            ready = r.attack_phase == "windup" or r.charge is not None
            power = r.attack_charge if r.charge is None else r.charge
            ball = (3.5 + 11 * power + 0.8 * math.sin(self.clock * 20)) * ready
        elif r.special == "sprout":                  # raises it and rams it into the ground, too
            ready = r.special_time / s.ready_time
            up = min(1, ready / 0.6) if ready < 0.8 else max(0, 1 - (ready - 0.8) / 0.2)
            hand_x, hand_y, lean, ball = 53 + 7 * ready, -44 - 42 * up, -10 * up, 3 + 5 * ready
            bob -= 3 * up
        elif r.special == "thorns":                  # leans on it and shakes
            shake = 0.5 * math.sin(self.clock * 55)
            hand_x, hand_y, ball = 60 + shake, -43, 5 + math.sin(self.clock * 25)
            bob += 2 + shake
        swung = next((b for b in self.arena.bullets if b.owner is r and b.loop), None)
        if swung and awake and not poking and r.special is None and r.charge is None:
            # He swings the magic ball around on a string of light, and the staff follows it.
            pull = min(1, (swung.attack.reach + swung.attack.charge_far * swung.charge - swung.left) / 70)
            to = (swung.x - r.x) * r.facing
            hand_x += (55 - hand_x) * pull
            hand_y += (-64 - hand_y) * pull
            lean += (min(max(to * 0.22, -30), 30) - lean) * pull
        hand_y += 0.4 * bob
        turn = self.turned(hand_x, hand_y, lean)
        staff = lambda points: shift(turn(points))
        r.wand = staff([(5.5, -26)])[0]

        # Legs: steel pistons, heavy shins and flat feet.
        back, front = self.stride(r, 12, 9, 9)
        for (foot, up), hip, fill in ((front, 3, low), (back, -11, main)):
            foot -= 1
            leg = body([(hip, -28)]) + press([(foot - 1, -17 - up)])
            self.line(leg, edge, 8)
            self.line(leg, STEEL, 4)
            self.poly(press([(foot - 7, -19 - up), (foot + 5, -19 - up), (foot + 9, -6 - up),
                             (foot - 9, -6 - up)]), fill, edge, 1.8)
            self.poly(press([(foot - 10, -6 - up), (foot + 10, -6 - up), (foot + 14, -2 - up),
                             (foot + 14, -up), (foot - 10, -up)]), fill, edge, 1.5)

        # A crooked branch, pale like old bone, with a fork.
        wood = WOOD if color != STONE else "#C0C3C8"
        ways = (([(0, -12), (-3.5, -19), (-2.5, -28)], 3.2), ([(0, -12), (9, -16), (14, -22), (13.5, -31)], 3.2),
                ([(1, 44), (0, 28), (4.5, 14), (-1, 0), (0, -13)], 4.4))
        for way, wide in ways:
            self.line(staff(way), DARK, wide + 3.2)
        for way, wide in ways:
            self.line(staff(way), wood, wide)
        for scar in ([(-1.4, 33), (2, 31.5)], [(1.2, 18), (4.6, 19.5)]):
            self.line(staff(scar), WOOD_MID, 1.6)
        if ball > 0:
            big = r.charge is not None or r.attack_time is not None and r.attack is r.spec.heavy
            self.draw_magic(*staff([(5.5, -26)])[0], ball, MAGIC_BALL if big and magic == MAGIC else magic)

        # Body: a barrel that leans back, with a dark belly.
        self.poly(body([(-13, -70), (12, -68), (17, -52), (13, -35), (4, -23), (-15, -23), (-24, -35),
                        (-23, -52)]), main, edge)
        self.poly(body([(-24, -36), (13.3, -36), (4, -23), (-15, -23)]), low, edge, 1.5)
        for x in (-11, -5, 1):
            self.line(body([(x, -32), (x, -27)]), edge, 2)
        for x in (-18.5, 8.5):
            bolt(x, -40)
        # The hump, a vine down his side, and moss that hangs over it all.
        self.poly(body([(-20, -70), (-11, -82), (1, -88), (14, -86), (23, -77), (22, -66), (12, -60),
                        (-8, -61)]), main, edge)
        for x, y in ((-7, -65.5), (3, -64.5), (13, -65)):
            bolt(x, y)
        vine = [(-6, -76), (-13, -63), (-7, -54), (-15, -46), (-10, -39)]
        self.line(body(vine), moss_dark, 4.6)
        self.line(body(vine), moss, 2.2)
        for x, y, d in ((-12, -61, -1), (-8, -53, 1), (-14, -46, -1), (-10, -39, 1)):
            self.poly(body([(x, y - 1.5), (x + 8 * d, y - 3.5), (x + 3 * d, y + 3.5)]), moss, moss_dark, 1.3)
        self.poly(body([(-15.5, -77), (-11, -83.5), (1, -90), (14, -88), (22, -80), (17, -73.5), (13, -80),
                        (8, -71), (3, -79.5), (-2.5, -71.5), (-7, -78), (-11, -72.5)]), moss, moss_dark, 1.8)

        # Head: a big egg with a flat top, a tiny lamp for an eye and a slit.
        neck = body([(16, -72), (26, -77)])
        self.line(neck, edge, 9)
        self.line(neck, STEEL, 5)
        self.poly(body([(20, -101), (37, -102), (45, -94), (47.5, -82), (44.5, -70), (37, -63), (28, -66),
                        (21, -78), (18, -91)]), main, edge)
        self.poly(body([(20.8, -100), (27, -100.4), (25.5, -88), (29, -75), (34.5, -65), (28.6, -66.8),
                        (22, -78.3), (19, -91)]), low, "")
        self.line(body([(31, -98), (36, -98.2)]), light, 2.2)
        glowing = r.special in ("sprout", "thorns")
        if glowing:                                  # light shines through cracks in his head
            thick, *ways = OLD_FACE_CRACK            # the same ones that he gets from damage
            for crack in ways:
                self.line(body(crack), edge, thick)
                self.line(body(crack), magic, thick * 0.55)
        if awake:
            bolt(38, -88, 3, magic if glowing else "#FAC775")
        else:
            self.line(body([(35, -88), (41, -88)]), edge, 2)
        self.line(body([(35, -76), (45.5, -76)]), edge, 2.4)

        self.draw_cracks(r, body, OLD_CRACKS, edge, magic)

        # Arm: one plate with a joint at both ends, and a steel hand around the staff.
        (x, y), (hx, hy) = body([(6, -53)])[0], staff([(0, 0)])[0]
        far = math.hypot(hx - x, hy - y) or 1.0
        c, n = (hx - x) / far, (hy - y) / far
        flip = r.facing
        arm = lambda points: [(x + px * c - py * n * flip, y + px * n + py * c * flip) for px, py in points]
        rod = arm([(far * 0.6, 0), (far - 3, 0)])
        self.line(rod, edge, 7.5)
        self.line(rod, STEEL, 4)
        self.poly(arm([(-6, -6), (far * 0.45, -7), (far * 0.76, -4.5), (far * 0.76, 4.5), (far * 0.45, 7),
                       (-6, 6)]), main, edge)
        self.draw_cracks(r, arm, OLD_ARM_CRACKS, edge, magic)
        for px in (0, far * 0.66):
            self.circle(*arm([(px, 0)])[0], 3.2, STEEL, edge, 1.6)
        self.poly(arm([(far - 5, -6), (far + 4, -6), (far + 6, -3), (far + 6, 3), (far + 4, 6),
                       (far - 5, 6)]), STEEL, DARK, 1.6)

        if poking and s:
            self.draw_slam(r, r.attack_time - r.attack.windup_time, r.attack.whack.reach, True)
        elif r.special == "thorns":
            self.draw_slam(r, r.special_time, 45, False)

    def draw_cracks(self, r, place, cracks, edge, magic):
        """He breaks apart: from half his health on, more and longer cracks the less he has left.
        During his special his magic shines through them."""
        left = r.health / r.spec.health
        if left >= CRACKS_FROM:
            return
        broken = 1 - max(0.0, left) / CRACKS_FROM    # 0 with half his health, 1 with nothing left
        for start, thick, *ways in cracks:
            grown = min(1.0, (broken - start) / 0.2 + 0.2 * (broken > start))
            if grown <= 0:
                continue
            for way in ways:
                reach = grown * (len(way) - 1)       # so many corners far
                k = min(int(reach), len(way) - 2)
                (x, y), (to_x, to_y), part = way[k], way[k + 1], reach - k
                line = place(way[:k + 1] + [(x + (to_x - x) * part, y + (to_y - y) * part)])
                self.line(line, edge, thick)
                if r.special in ("sprout", "thorns"):
                    self.line(line, magic, thick * 0.55)

    def draw_slam(self, r, old, reach, balls):
        """Shards of light shoot out of the ground where his staff hits it, and the light of
        the small shots rises from there."""
        if not 0 <= old < 0.3:
            return
        start, end = 61, r.spec.width / 2 + reach
        out = min(1, old / 0.04) * min(1, (0.3 - old) / 0.16)
        if balls and old < 0.2:
            for side in (-1, 0, 1):
                (x, y), (to_x, to_y) = r.place([(start, -4), (12 + 34 * side, -122 + 9 * abs(side))])
                a, b = max(0, old / 0.2 * 1.5 - 0.5), min(1, old / 0.08)
                bend = lambda q: (x + (to_x - x) * q + 26 * r.facing * math.sin(math.pi * q), y + (to_y - y) * q)
                way = [bend(a + (b - a) * k / 5) for k in range(6)]
                self.line(way, MOSS, 5)
                self.line(way, MAGIC, 2.4)
        if not r.on_ground:                          # nothing to break open: only a flash
            (x, y), = r.place([(start, -2)])
            self.circle(x, y, 8 + 70 * old, "", MAGIC, 4 * out)
            return
        self.line(r.place([(start - 22 * out, -1), (start + (end - start) * out, -1)]), MAGIC, 4)
        for k, (far, tall, tilt) in enumerate(((-0.35, 15, -7), (0.12, 30, -3), (0.42, 44, 3), (0.72, 33, 7), (0.98, 19, 9))):
            x, tall = start + (end - start) * far, tall * out
            wide = 5.5 if k % 2 else 7
            self.poly(r.place([(x - wide, 0), (x + tilt * out, -tall), (x + wide, 0)]), MAGIC, MOSS_DARK, 1.6)
            self.poly(r.place([(x - wide * 0.3, 0), (x + tilt * out * 0.8, -tall * 0.7), (x + wide * 0.35, 0)]), "#EFFFF4", "")

    def draw_magic(self, x, y, size, color, leaves=True):
        """A glowing ball, usually with two leaves that fly around it."""
        self.circle(x, y, size, color, MOSS_DARK, 2)
        self.circle(x - size * 0.25, y - size * 0.25, size * 0.42, "#EFFFF4")
        if leaves and size > 6:
            for k in (0, math.pi):
                a = self.clock * 9 + k
                at = self.turned(x + 1.35 * size * math.cos(a), y + 1.35 * size * math.sin(a), math.degrees(a) + 90)
                self.poly(at([(size * 0.5, 0), (0, -size * 0.24), (-size * 0.4, 0), (0, size * 0.24)]),
                          MOSS, MOSS_DARK, 1.2)

    def draw_magic_ball(self, b):
        """A tail of small sparks, then the ball."""
        flown = b.attack.reach + b.attack.charge_far * b.charge - b.left
        size = b.half
        if b.attack is b.owner.spec.stab:            # a glowing seed, pointed once it flies
            size += 0.8 * math.sin(self.clock * 16 + b.x)
            if flown <= 0:
                self.circle(b.x, b.y, size + 4, "", MOSS, 1.6)
            else:
                at = self.turned(b.x, b.y, math.degrees(math.atan2(b.way[1], b.way[0])))
                self.poly(at([(size, -size), (size, size), (-min(30, flown + 6), 0)]), MOSS, MOSS_DARK, 1.4)
            self.draw_magic(b.x, b.y, size, MAGIC, leaves=False)
            return
        wand = getattr(b.owner, "wand", None)
        if b.loop and wand:                          # thrown away from the enemy: he swings it around
            self.draw_string(*wand, b)
        if b.left < 110:                             # it fades away
            size *= 0.45 + 0.55 * max(0, b.left) / 110
        for k in (3, 2, 1):
            back = min(k * (7 + b.half), flown)
            self.circle(b.x - b.way[0] * back, b.y - b.way[1] * back + 3 * math.sin(self.clock * 18 + k * 2),
                        b.half * (0.62 - 0.14 * k), (MAGIC_BALL, MAGIC_TAIL, MOSS_MID)[k - 1])
        self.draw_magic(b.x, b.y, size, MAGIC_BALL)

    def draw_string(self, x, y, b):
        """A thin, pale string of light from his staff to the ball. It fades towards the staff."""
        dx, dy = b.x - x, b.y - y
        far = math.hypot(dx, dy) or 1.0
        bend = -b.loop * min(26, far * 0.16)         # it hangs back behind the ball
        way = [(x + dx * k / 10 - dy / far * bend * math.sin(math.pi * k / 10),
                y + dy * k / 10 + dx / far * bend * math.sin(math.pi * k / 10)) for k in range(11)]
        for k in range(10):
            self.line(way[k:k + 2], self.blend("#3A414D", MAGIC_BALL, 0.22 + 0.33 * k / 9), 1.4)

    def draw_boulder(self, r, color):
        """Curled up into a rock. It turns as fast as it rolls."""
        main, low, light, edge, moss, _, moss_dark, _ = self.old_colors(color)
        size = 27
        x, y = r.x, r.y - size
        turn = r.x / size
        rock = lambda points: self.turned(x, y, math.degrees(turn))([(px, py) for px, py in points])
        spot = lambda a, far: (far * size * math.cos(a), far * size * math.sin(a))
        self.poly(rock([spot(k * math.tau / 9, 1.06 if k % 2 else 0.98) for k in range(9)]), main, edge)
        self.poly(rock([spot(a, f) for a, f in ((0.5, 0.96), (1.1, 1), (1.8, 0.96), (2.4, 0.96), (1.5, 0.45))]), low, edge, 1.5)
        for a in (0.9, 1.5, 2.1):
            self.circle(*rock([spot(a, 0.76)])[0], 1.7, light, edge, 1)
        self.poly(rock([spot(a, f) for a, f in ((3.3, 1.12), (3.9, 1.14), (4.5, 1.14), (5.1, 1.1), (4.9, 0.6), (4.55, 0.85),
                                                (4.2, 0.5), (3.9, 0.82), (3.6, 0.6))]), moss, moss_dark, 1.8)
        self.circle(*rock([spot(5.9, 0.62)])[0], 3, "#FAC775", edge, 1)
        self.line(rock([spot(0.05, 0.5), spot(0.0, 0.88)]), edge, 2.4)
        if r.on_ground and abs(r.vx) > 120:          # dust and gravel fly up behind him
            for k in range(6):
                old = (self.clock * 3.2 + k / 6) % 1
                px = x - r.roll_way * (size * 0.6 + 46 * old + 5 * math.sin(k * 7))
                self.circle(px, r.y - 3 - (18 + 9 * math.sin(k * 5)) * old * (2 - 1.6 * old),
                            (6 if k % 2 else 3.4) * (1 - 0.8 * old), STONE if k % 2 else low)

    def draw_vine(self, points, thick, dim=False):
        """An angular vine through these points, thinner towards the thorn at its end."""
        moss, mid = (MOSS_MID, MOSS_DARK) if dim else (MOSS, MOSS_MID)
        n = len(points) - 1
        for extra, fill in ((3.4, MOSS_DARK), (0, moss)):
            for k in range(n):
                self.line(points[k:k + 2], fill, thick * (1 - 0.6 * k / n) + extra)
        for k in range(1, n):
            (x, y), (bx, by) = points[k], points[k - 1]
            a, side = math.atan2(y - by, x - bx), 1 if k % 2 else -1
            at = self.turned(x, y, math.degrees(a) + 70 * side)
            size = thick * (1.7 - 0.8 * k / n)
            self.poly(at([(0, -size * 0.35), (size, 0), (0, size * 0.35)]), mid if k % 2 else moss, MOSS_DARK, 1.4)
        (x, y), (bx, by) = points[-1], points[-2]
        at = self.turned(x, y, math.degrees(math.atan2(y - by, x - bx)))
        self.poly(at([(15, 0), (-2, -5.5), (-2, 5.5)]), moss if dim else "#D8F2A6", MOSS_DARK, 1.5)

    def draw_thorns(self, r, front):
        """Vines grow out of his hump, wave around and lash at the enemy, one after the other."""
        s = r.spec.special
        if not isinstance(s, Thorns) or r.special not in ("sprout", "thorns"):
            return
        (x, y), = r.place([(-2, -76)])
        if r.special == "sprout":
            if front:                                # the first tips break through the moss
                for k in range(5):
                    a = math.pi * (1.12 + 0.19 * k)
                    far = 8 + 26 * r.special_time / s.ready_time + 2 * math.sin(self.clock * 50 + k)
                    self.draw_vine([(x + q * math.cos(a), y + q * math.sin(a)) for q in (0, far * 0.6, far)], 5)
            return
        t, whole = r.special_time, s.lashes * s.lash_every
        out = min(1, 0.35 + t / 0.12, (whole - t) / 0.14 + 0.15)
        other = next(foe for foe in self.arena.robots if foe is not r)
        to_x, to_y = other.middle()
        aim = math.atan2(to_y - y, to_x - x)
        lash, now = divmod(t / s.lash_every, 1)
        strike = max(0, 1 - abs(now - 0.5) / 0.28)   # all the way out when it hits
        busy = r.attack_time is not None or r.charge is not None     # then nothing hides his staff
        for k in range(8):
            striking = k == int(lash) * 3 % 8
            if front != (striking and not busy):     # only this one comes in front of him
                continue
            a = -math.pi / 2 + (k - 3.5) * 0.62 + 0.22 * math.sin(self.clock * 6 + k * 1.9)
            far = (0.62 + 0.13 * math.sin(k * 2.3 + self.clock * 5)) * s.reach
            if striking:
                a += math.remainder(aim - a, math.tau) * min(1, strike * 1.6)
                far += (min(s.reach - 10, math.hypot(to_x - x, to_y - y)) - far) * strike
            far, wild = far * out, 15 * (1 - 0.8 * strike * striking)
            points = [(x, y)]
            for q in range(1, 6):
                along = far * q / 5
                side = wild * (1 if q % 2 else -0.8) * (1 - 0.12 * q) + 10 * math.sin(self.clock * 7 + k + q * 0.8) * q / 5 * (1 - strike * striking)
                points.append((x + along * math.cos(a) - side * math.sin(a),
                               min(FLOOR - 3, y + along * math.sin(a) + side * math.cos(a))))
            self.draw_vine(points, (13 if lash == s.lashes - 1 else 10) if striking else 8, not striking)

    def draw_mist(self, r):
        """He is a cloud of poison himself: puffs that tumble around his middle and drag a tail
        behind them, and his three red eyes glow in it."""
        total, old = r.spec.special.mist_time, r.special_time
        left = total - old
        whole = min(1, old / 0.10, 0.35 + left / 0.12)       # bursts open, closes at the end
        x, y = r.middle()
        blink = left < 0.22 and int(left * 28) % 2           # soon he can be hurt again
        for k in range(9, 0, -1):                            # the tail thins out behind him
            far = 0.018 * k * min(1, old / 0.18)
            tx, ty = x - r.vx * far, y - r.vy * far + 5 * math.sin(self.clock * 9 + 1.7 * k)
            self.circle(tx, ty, (22 - 1.9 * k) * whole, self.blend("#6FBF3E", "#2C4A2C", k / 9), "", 0)
        for ring, (count, out, size, paint) in enumerate((
                (9, 27, 19, "#2F6428"), (8, 19, 17, "#4B9234"), (6, 9, 14, "#7CCB45"))):
            for k in range(count):
                a = k * math.tau / count + self.clock * (3.2, -4.1, 5.0)[ring]
                wave = 1 + 0.18 * math.sin(self.clock * 11 + 2.3 * k + ring)
                self.circle(x + out * whole * wave * math.cos(a), y + 1.15 * out * whole * wave * math.sin(a),
                            size * whole * (2 - wave), "#E4FF9C" if blink and ring else paint, "", 0)
        for k in range(5):                                   # wisps that curl off
            a = self.clock * 4 + k * math.tau / 5
            self.line([(x + (30 + 3 * q) * whole * math.cos(a - 0.16 * q),
                        y + 1.1 * (30 + 3 * q) * whole * math.sin(a - 0.16 * q)) for q in range(7)],
                      NINJA_LIGHT, 2)
        f = r.facing
        for ex, ey in ((-1, -4), (6, -4), (13, -4)):
            self.circle(x + f * ex, y + ey, 3.4, "#5A1510", "", 0)
            self.circle(x + f * ex, y + ey, 2, "#FF5A45", "", 0)

    def draw_portal(self, x, y, open_, way):
        """A spinning green ring, open_ says how far it is open, 0 to 1."""
        if open_ < 0.05:
            return
        wide, high = 30 * open_, 54 * open_
        self.poly([(x + wide * math.cos(k * math.pi / 12), y + high * math.sin(k * math.pi / 12))
                   for k in range(24)], self.blend("#313844", NINJA_DARK, open_), COLORS[4], 3.5)
        for arm in range(3):                   # swirls that turn inwards
            start = way * self.clock * 14 + arm * 2 * math.pi / 3
            self.line([(x + wide * (1 - k / 9) * math.cos(start + way * k * 0.32),
                        y + high * (1 - k / 9) * math.sin(start + way * k * 0.32)) for k in range(9)],
                      NINJA_LIGHT, 2.2)

    def draw_knight(self, r, color):
        """A knight on one wheel: a great helm, plates over the wheel, a long lance in his far hand
        and a shield on his near arm."""
        dark, mid, light = GOLD_DARK, GOLD_MID, GOLD_LIGHT
        spinning = r.special == "whirl"
        # Protective: the shield is always between him and the enemy, higher when that one is close.
        # He stays low behind it, looks over the edge and keeps the lance ready underneath.
        calm, walk = self.manner(r, 0.7)
        enemy = next(q for q in self.arena.robots if q is not r)
        ahead = (enemy.x - r.x) * r.facing > 0
        danger = max(0.0, min(1.0, (330 - abs(enemy.x - r.x)) / 200)) * ahead
        watch = calm * (1 - 0.6 * abs(walk)) * math.tanh(3 * math.sin(self.clock * 1.4))
        side = 1.0                             # the whirl turns him away and back
        if spinning:
            side = math.cos(r.special_time * 2 * math.pi * 3.5)
            side = math.copysign(max(0.22, abs(side)), side)
        lean = max(-0.15, min(0.2, r.vx * r.facing / 1300)) if r.on_ground and not r.ride else 0.0
        if r.rev:
            lean = 0.28 * min(1, r.rev / 0.3)
        elif r.ride:
            lean = 0.36
        elif r.special == "wedge":
            lean = 0.2 - 0.42 * r.special_time / r.spec.wheel.wedge_time
        elif r.stun > 0 and r.down_timer == 0:
            lean = -0.16
        lean += calm * (0.05 + 0.05 * danger)

        twist = 1.0                            # he turns around his own lance, like a drill
        if r.special in ("tip", "plunge"):
            old = r.special_time + (r.spec.wheel.plunge_ready if r.special == "plunge" else 0)
            twist = math.cos(2 * math.pi * 7 * old * min(1, 0.4 + old))
            twist = math.copysign(max(0.2, abs(twist)), twist)

        def turned(y):
            return -38 + (y + 38) * twist

        def flat(points):                      # the wheel does not lean
            return r.place([(x * side, turned(y)) for x, y in points])

        def at(points):
            return r.place([((x - (y + 9) * lean) * side, turned(y)) for x, y in points])

        def ring(radius, start, end, n=10):
            return [(radius * math.cos(math.radians(start + (end - start) * k / n)),
                     -10 + radius * math.sin(math.radians(start + (end - start) * k / n)))
                    for k in range(n + 1)]

        # Lance: pulled back while he charges, then thrust forward.
        if r.ride or r.skewer:
            thrust = 6 if r.skewer else -4
        elif spinning:
            thrust = 2
        elif r.special == "wedge":             # pulls at it, harder and harder
            share = r.special_time / r.spec.wheel.wedge_time
            thrust = 4 - 5 * share * abs(math.sin(r.special_time * 26))
        elif r.special == "tip":               # pulls it back before the dive
            thrust = -14 * math.sin(math.pi / 2 * min(1, r.special_time / r.spec.wheel.plunge_ready))
        elif r.special in ("plunge", "stuck"):
            thrust = 2 if r.special == "stuck" else -14 + 16 * min(1, r.special_time / 0.07)
        elif self.stabbing(r):
            thrust = self.swing(r, 0, -11, 45)
        else:
            thrust = self.swing(r, 0, -16, 40 + 35 * r.attack_charge)
        hot = r.charge or (r.attack_charge if r.attack_phase in ("windup", "active") else 0)
        if r.ride or r.special in ("tip", "plunge"):
            hot = max(0.0, min(1.0, (r.ride - 400) / 500)) if r.ride else 0.9
            if r.special == "tip":
                hot *= r.special_time / r.spec.wheel.plunge_ready
        hand = 13 + thrust
        shoulder = (6, -52)

        def lance(points):
            c, s = math.cos(0.09 * calm), math.sin(0.09 * calm)
            return at([(hand + x * c - y * s, -38 + x * s + y * c) for x, y in points])

        def lance_arm():
            for width, fill in ((7, dark), (3.6, mid)):
                self.line(at([shoulder, (4 + thrust * 0.45, -41), (hand, -38)]), fill, width)
            self.poly(lance([(-7, -2), (0, -2), (0, 2), (-7, 2)]), STEEL, dark, 1.3)
            cone = self.curve([(2, -10), (9, -5.6), (23, -3.5), (64, 0)])
            self.poly(lance(cone + [(x, -y) for x, y in reversed(cone)]), self.blend(METAL, HOT, hot), dark, 1.6)
            self.poly(lance(self.curve([(5, 3.5), (12, 2.5), (28, 1.6), (60, 0.2)])
                            + [(28, 2.7), (10, 4.8), (4, 7.6)]), self.blend(METAL_DARK, HOT_MID, hot), "")
            for x, high in ((18, 3.7), (28, 2.9)):
                self.line(lance([(x, -high), (x - 1.5, high)]), dark, 1.4)
            self.poly(lance([(2 + 3.6 * math.cos(k * math.pi / 9), 10.5 * math.sin(k * math.pi / 9))
                             for k in range(18)]), mid, dark, 1.6)

        # In front while he blocks, pulled back while he hits. It glides from one to the other.
        aim = 20 if r.blocking else -7 if r.attack_time is not None else 3 + calm * (11 + 4 * danger)
        old, then = getattr(r, "shield_at", (aim, self.clock))
        shield_x = old + max(-1, min(1, aim - old)) * min(abs(aim - old), 260 * max(0, self.clock - then))
        r.shield_at = shield_x, self.clock
        power = self.power(r) if r.special in (None, "whirl") else 0.0
        if r.stone == 0 and r.health > 0:            # also while his wheel spins up, then it fades with his speed
            power = max(power, r.rev, min(1.0, (r.ride - 330) / 430))
        wheel = 0.3 + self.turning(r, 9 * power)     # the wheel on his shield turns with his power

        def shield():
            up = calm * (2 + 6 * danger) + 0.8 * calm * math.sin(self.clock * 2.2)

            def flat_on(points):
                return at([(shield_x + x * 0.88, -41 - up + y) for x, y in points])
            field, sign = self.blend("#3A424F", "#D9801E", 0.85 * power), self.blend(color, "#FFFFFF", power)
            for width, fill in ((7, dark), (3.6, light)):
                self.line(at([(3, -52), ((3 + shield_x) / 2, -43), (shield_x, -41 - up)]), fill, width)
            self.circle(*at([(3, -52)])[0], 3.6, color, dark, 1.4)
            edge = [(-15, -24), (0, -27), (15, -24), (15.5, -6), (11, 10), (0, 25), (-11, 10), (-15.5, -6)]
            for size, share in ((0.42, 0.3), (0.22, 0.65)) if power else ():     # it glows
                self.poly(flat_on([(x * (1 + size * power), -1 + (y + 1) * (1 + size * 0.8 * power)) for x, y in edge]),
                          self.blend("#3A414D", SPECIAL, share * power), "")
            self.poly(flat_on(edge), color, dark, 2)
            self.poly(flat_on([(-11, -20), (0, -22.5), (11, -20), (11.4, -5), (8, 8), (0, 19), (-8, 8), (-11.4, -5)]),
                      field, dark, 1.2)
            self.poly(flat_on([(0, -22.5), (11, -20), (11.4, -5), (8, 8), (0, 19)]), self.blend("#4C5667", "#FFA83C", 0.85 * power), "")
            for radius, fill in ((8, sign), (5, field)):           # his wheel
                self.poly(flat_on([(radius * math.cos(k * math.pi / 9), -5 + radius * math.sin(k * math.pi / 9))
                                   for k in range(18)]), fill, dark, 1.1)
            for k in range(3):
                x, y = 6 * math.cos(wheel + k * math.pi / 3), 6 * math.sin(wheel + k * math.pi / 3)
                self.line(flat_on([(x, y - 5), (-x, -y - 5)]), sign, 1.8)
            self.line(flat_on([(-12.5, -21.5), (-13, -7)]), light, 1.8)

        # Turned around in a whirl or a drill, his far side comes to the front.
        front = side * twist > 0
        if front:
            lance_arm()
        else:
            shield()

        # Wheel. It turns with the way he rolls, much faster while it spins on the spot.
        turn = r.facing * r.x / 10
        if r.rev or r.ride:
            turn = self.clock * (14 + 30 * r.rev + r.ride / 25)
        self.poly(flat(ring(10, 0, 360, 24)), DARK, dark, 1.5)
        self.poly(flat(ring(6.6, 0, 360, 18)), STEEL, dark, 1.2)
        for k in range(3):
            a = math.degrees(turn) + 60 * k
            self.line(flat([ring(6, a, a, 1)[0], ring(6, a + 180, a + 180, 1)[0]]), dark, 1.3)
        self.poly(flat(ring(2.4, 0, 360, 10)), light, dark, 1)

        # Body: slim, darker at the back.
        body = self.curve([(1, -24), (-3, -36), (-3, -48), (0, -60), (6, -61), (9.5, -50),
                           (8.5, -37), (5, -24)], closed=True)
        self.poly(at(body), color, dark)
        self.poly(at(self.curve([(1, -25), (-2.6, -36), (-2.6, -48), (0.6, -59)])
                     + self.curve([(2.5, -59), (1.5, -48), (1.5, -36), (3, -25)])), mid, "")
        for y in (-32, -28):
            self.line(at([(0, y), (6, y)]), dark, 1.3)

        # Three plates over the wheel that overlap to the back.
        for start, end, radius, fill in ((172, 222, 18.6, mid), (208, 268, 17.6, color),
                                         (254, 336, 16.6, color)):
            self.poly(flat(ring(radius, start, end) + ring(radius + 1.6, end, end, 1)[:1]
                           + ring(11.8, end, start)), fill, dark, 1.8)
            x, y = flat(ring((radius + 11.8) / 2, start + 12, start + 12, 1)[:1])[0]
            self.circle(x, y, 1.3, light, dark, 0.8)
        self.line(flat(ring(15.2, 276, 322)), light, 1.5)

        peek = self.turned(0, -60, calm * 5 + 5 * watch)

        def top(points):                             # his helmet
            return at(peek([(x, y + 60 + 1.5 * calm) for x, y in points]))

        # Helm: flat on top, a slit that glows, and holes to breathe.
        back = self.curve([(-2, -93), (-0.5, -82), (0, -71), (-3, -65.5), (-9, -62.5)])
        front = self.curve([(-8, -60), (0, -58.5), (8, -60), (15, -67), (19, -77), (19.4, -86), (17, -94)])
        self.poly(top(back + front), color, dark)
        self.poly(top([(4, -93.3)] + self.curve([(-1.3, -92.3), (0.3, -82), (0.8, -71), (-2.4, -65), (-8, -62)])
                     + self.curve([(-7, -60.8), (0, -59.4), (5, -60.5), (5.5, -72), (4, -93.3)])), mid, "")
        self.line(top([(8, -90.5), (14, -90.8)]), light, 2)
        self.poly(top([(3.5, -85), (19.6, -85), (19.9, -78), (3.5, -78.6)]), dark, dark, 1)
        awake = r.stun == 0 and r.down_timer == 0 and r.stone == 0 and r.health > 0
        self.line(top([(7, -81.8), (17.6, -81.6)]), GLOW if awake else "#8A7430", 2.4)
        for x, y in top([(9, -73.5), (13.5, -73.5), (8, -69), (12.5, -69), (9.5, -64.6)]):
            self.circle(x, y, 1.15, dark)

        if front:
            shield()
        else:
            lance_arm()

        if r.attack is r.spec.heavy and r.attack_charge > 0.15 and r.attack_phase in ("active", "recover"):
            # The charge bursts off the lance, as high and low as it hits.
            hit = r.attack
            age = (r.attack_time - hit.windup_time) / (hit.hit_time + 0.08)
            if age < 1:
                wide, far = hit.charge_wide * r.attack_charge, r.spec.width / 2 + hit.reach + hit.charge_far * r.attack_charge
                top, low = -r.spec.height - wide, -10 + 0.6 * wide
                mid_y, half = (top + low) / 2, (low - top) / 2
                for k, paint in enumerate(("#FFFFFF", GOLD_LIGHT, HOT)):
                    x = far * min(1, 0.55 + 0.9 * age) - 15 * k
                    high = half * (1 - 0.13 * k)
                    arc = [(x - 30 * (q / 6) ** 2, mid_y + high * q / 6) for q in range(-6, 7)]
                    self.line(at(arc), paint, (6 - 1.4 * k) * (1 - 0.7 * age) * (0.5 + 0.5 * r.attack_charge))
        if r.special == "tip":                 # the tip of the lance flashes
            for k in range(12):                # dots show where he is going to fly
                x, y = r.place([(104 + 34 * k, -38)])[0]
                if 4 < x < WIDTH - 4 and 4 < y < FLOOR - 4:
                    self.circle(x, y, 3.4 - 0.18 * k, GOLD_LIGHT, "")
            share = r.special_time / r.spec.wheel.plunge_ready
            x, y = lance([(64, 0)])[0]
            for k in range(4):
                a, long = k * math.pi / 2 + 1.5 * share, 20 * math.sin(math.pi * share)
                self.line([(x, y), (x + long * math.cos(a), y + long * math.sin(a))], GLOW, 2.6)
        elif r.special == "plunge":            # air streams past him
            fast = min(1, r.special_time / 0.12)
            for k, (y, back) in enumerate(((-84, -34), (-62, -18), (-40, -26), (-18, -14), (2, -30))):
                x = back - 10 * math.sin(self.clock * 40 + 2 * k)
                self.line(r.place([(x, y), (x - 85 * fast, y)]), ("#FFFFFF", GOLD_LIGHT)[k % 2], 2.6)
            for wide, far, paint in ((17, 0, "#FFFFFF"), (25, -16, GOLD_LIGHT)):
                self.line(lance([(62 + far - 26 * fast, -wide * fast), (70 + far, -5), (74 + far, 0), (70 + far, 5),
                                 (62 + far - 26 * fast, wide * fast)]), paint, 2.4)
        if spinning:                           # the lance leaves bright trails all around
            wide = r.spec.width / 2 + r.spec.special.reach
            for k, y in enumerate((-50, -40, -30)):
                start = -r.special_time * 2 * math.pi * 3.5 - k * 0.8
                for part in range(2):
                    trail = [(r.x + wide * math.cos(start + part * math.pi + q * 0.2),
                              r.y + y + 11 * math.sin(start + part * math.pi + q * 0.2)) for q in range(9)]
                    self.line(trail, ("#FFFFFF", GOLD_LIGHT, color)[k], 3 - 0.5 * k)
        if r.rev or r.ride:
            self.draw_breath(r)

    # ---- the boxer bot ----

    def spring_pose(self, r):
        """Where everything is on a robot that faces right: how far the foot is lifted, where his
        body starts, how far that and the head lean, how far the head sinks in, and for the front
        and back arm the elbow, the ball, its angle and size."""
        rest = ((12, -54), (27, -61), -0.35, 1.0), ((14, -58), (22, -70), -0.9, 0.95)
        foot, top, lean, nod, sink, arms = 0.0, (1, -41 + 0.8 * math.sin(self.clock * 3)), 0.10, 0.02, 0.0, list(rest)
        if r.special in ("heat", "beat", "cool"):
            s = r.spec.special
            if r.special == "heat":                  # both balls pulled back, shaking harder and harder
                ready = min(1, r.special_time / 0.2)
                shiver = 1.6 * math.sin(self.clock * 70) * r.special_time / s.ready_time
                return 0, (-3 * ready + shiver, -39), 0.10 - 0.16 * ready, 0.04, 0, (
                    ((12 - 26 * ready, -54), (27 - 40 * ready, -61 + 6 * ready + shiver), -0.2, 1.05),
                    ((14 - 20 * ready, -60), (22 - 26 * ready, -72 + 4 * ready - shiver), -0.3, 1.0))
            if r.special == "cool":                  # hangs his arms, out of breath
                back = max(0, r.special_time / s.cool_time - 0.6) / 0.4
                y = -35 - 5 * back
                return 0, (4 - 3 * back, y), 0.24 - 0.14 * back, 0.14 * (1 - back), 0, (
                    ((14, y - 8), (24, y + 7 - 27 * back), 0.9 - 1.2 * back, 1.0), ((16, y - 12), (28, y + 1 - 29 * back), 0.7 - 1.6 * back, 0.95))
            turn = r.special_time / s.punch_every * math.pi      # one arm out, the other one back
            last = r.special_time > (s.punches - 1) * s.punch_every
            front, back = (1, 0.1) if last else (0.5 + 0.5 * math.sin(turn), 0.5 - 0.5 * math.sin(turn))
            return 0, (5, -40), 0.26, -0.06, 0, (
                ((16 + 6 * front, -56), (26 + (38 + 24 * last) * front, -58 - 5 * math.sin(turn * 0.37)), 0.0, 1.05 + 0.3 * last),
                ((18 + 6 * back, -62), (26 + 38 * back, -71 + 5 * math.sin(turn * 0.53)), 0.0, 1.0))
        if r.special in ("hang", "drop"):            # both balls up, the foot goes first
            long = -33 if r.special == "hang" else -48
            return 0, (0, long), 0.0, 0.1, 0, (((-14, long - 28), (-22, long - 44), -1.8, 1.0),
                                               ((16, long - 28), (24, long - 44), -1.3, 1.0))
        if r.special == "squash":                    # the spring takes the landing
            back = max(0, r.special_time / r.spec.stomp.stuck_time - 0.5) * 2
            y = -24 - 17 * back
            return 0, (0, y), 0.0, 0.0, 0, (((-13, y - 12), (-22, y - 2), 2.2, 0.95), ((16, y - 12), (24, y - 2), 0.9, 0.95))
        if not r.on_ground:                          # the spring stretches in the air
            top = (0, -46)
        elif abs(r.vx) > 20 and r.stun == 0 and not r.roll:   # he hops
            hop = abs(math.sin(self.clock * 9))
            foot, top = 7 * hop, (1, -36 - 11 * hop)
            lean = 0.10 + 0.10 * math.copysign(1, r.vx * r.facing)
        if r.roll:                                   # a step: low and leaning into it, or back on the spot
            way, y = r.roll_way * r.facing or -1, top[1] + 22 * r.duck
            return 0, (5 * way, y), 0.34 * way, 0.05 * way, 11 * r.duck, (
                ((13, y - 14), (24, y - 26), -0.9, 1.05), ((16, y - 18), (28, y - 34), -1.0, 0.95))
        if r.blocking:
            return foot, (0, top[1] + 4), 0.04, 0.1, 0, (((17, -46), (23, -60), -1.5, 1.05), ((18, -50), (27, -68), -1.6, 0.95))
        # The ball of the arm that hits: pulled back, out, and slowly back in after the heavy hit.
        # It is on its way just before it can hit, so it is there when the enemy feels it.
        s, t, w = r.attack, r.attack_time, r.spec.width / 2
        early = s.windup_time - 0.04
        if t is None and r.charge is None:
            pass
        elif t is not None and s is r.spec.air_stab:     # both arms out, one in front and one behind
            turn, out = self.whirled(r)
            out = max(0.25, out * abs(math.cos(turn)))
            far, y = (w + s.reach - 21) * out, top[1] - 24
            size = 1 + 0.14 * math.sin(turn)
            pair = [((0.4 * far, y + 3), (far, y), 0.0, size), ((-0.4 * far, y + 3), (-far, y), math.pi, 2 - size)]
            arms, lean = pair if math.sin(turn) >= 0 else pair[::-1], 0.0
        elif t is not None and s is r.spec.stab:
            k = r.hand
            (ex, ey), (fx, fy), a, z = rest[k]
            far = w + s.reach - 21
            over = (t - s.windup_time - s.hit_time) / s.recover_time
            out = min(1, max(0, t - early) / 0.05) if over < 0 else 1 - min(1, over / 0.8)
            x = fx + (far - fx) * out - 13 * min(1, t / early) * (t < early)
            arms[k] = ((ex + 4 * out, ey + (-61 - ey) * out), (x, fy + (-66 - fy) * max(out, 0.3)), a * (1 - out), z)
            top, lean = (top[0] + 3 * out, top[1]), lean + 0.10 * out
        else:
            charge = r.attack_charge if t is not None else r.charge
            size = 1.1 + 0.5 * charge
            far = w + s.reach + s.charge_far * charge - 21 * size
            back, x, out = (-23, -48), 0, 0.0
            if t is None:
                pull = 0.5 + 0.5 * charge
            elif t < early:
                pull = 1.0
            else:
                pull, over = 0.0, (t - s.windup_time - s.hit_time) / s.recover_time
                out = min(1, (t - early) / 0.055) if over < 0 else 1 - min(1, max(0, over - 0.4) / 0.55)
            (ex, ey), (fx, fy), a, z = rest[0]
            fx, fy = (fx + (far - fx) * out, fy) if not pull else (fx + (back[0] - fx) * pull, fy + (back[1] - fy) * pull)
            ex, ey = (ex + 12 * out, ey - 5 * out) if not pull else (ex - 26 * pull, ey + 8 * pull)
            arms[0] = (ex, ey), (fx, fy), a * (1 - max(out, pull)), 1 + (size - 1) * max(out, pull)
            top, lean = (top[0] + 7 * out - 4 * pull, top[1] + 6 * pull), lean + 0.22 * out - 0.08 * pull
        down = r.duck                                # everything slides into itself
        if down:
            shiver = 0.7 * math.sin(self.clock * 55) * (r.surge or 0)     # the spring wants to jump
            top, foot = (top[0] + shiver, top[1] + 25 * down), 0
            arms = [((ex, ey + 27 * down), (fx, fy + 27 * down), a, z) for (ex, ey), (fx, fy), a, z in arms]
        return foot, top, lean, nod, 13 * down, arms

    @staticmethod
    def whirled(r):
        """How far the boxer bot has turned in his spin, and how far his arms are out, 0 to 1."""
        s, t = r.attack, r.attack_time
        done = t / (s.windup_time + s.hit_time + s.recover_time)
        back = max(0, t - s.windup_time - s.hit_time) / s.recover_time
        return 4 * math.pi * done, min(1, 0.35 + 0.65 * t / s.windup_time) - 0.6 * back

    def draw_oil(self, r):
        """Black oil that shines in violet and blue. It dries up at the end."""
        for x, y, *_, burns in r.drips:
            if burns:                                # a falling flame
                now = self.clock * 40 + x
                for share, paint in ((1, FLAME_LOW), (0.68, HOT), (0.36, "#FFE3A8")):
                    self.poly([(x - 6 * share, y - 2), (x + 2 * math.sin(now), y - 24 * share - 3 * math.sin(now * 0.7)),
                               (x + 6 * share, y - 2), (x, y + 5 * share)], paint, "")
                continue
            self.poly([(x, y - 11), (x + 3.4, y - 2), (x + 2.4, y + 2), (x - 2.4, y + 2), (x - 3.4, y - 2)], "#0E0B12", "#5B4A8C", 1)
        for oil in r.oil:
            thick = min(1, oil.left / 0.7)
            x1, x2 = oil.x1 - 4 * thick, oil.x2 + 4 * thick
            n = max(4, round((x2 - x1) / 16))
            top = [(x1 + (x2 - x1) * k / n, oil.y - thick * (0 if k in (0, n) else 2.6 + 1.2 * math.sin(k * 2.3 + oil.x1)))
                   for k in range(n + 1)]
            low = [(x2 - (x2 - x1) * k / n, oil.y + thick * (1 if k in (0, n) else 4.5 + 1.5 * math.sin(k * 1.7)))
                   for k in range(n + 1)]
            self.poly(top + low, "#0E0B12", "#000000", 1)
            if oil.fire is None and thick > 0.5:
                for k in range(1, n - 1):
                    if k % 3:
                        glow = 0.5 + 0.5 * math.sin(self.clock * 2 + k * 0.9)
                        x = x1 + (x2 - x1) * k / n
                        self.line([(x, oil.y), (x + 11, oil.y + 0.6)], self.blend("#5B4A8C", "#3F8FA8", glow), 1.6)

    def draw_gust(self, r):
        """Wind full of oil out of his oven, or a long flame if it burns."""
        s, now = r.spec.special, self.clock

        def at(points):                              # out of his oven door, wherever that points
            return [(x, min(y, FLOOR - 1)) for x, y in r.place([(20 + a, b - 48) for a, b in points])]
        if r.special == "inhale":                    # air rushes into the door
            for k in range(7):
                old = (now * 4 + k * 0.37) % 1
                a = -0.9 + 0.3 * k
                far, end = 95 * (1 - old) + 6, 95 * (1 - old) + 28 * (1 - old) + 6
                self.line(at([(far * math.cos(a), far * math.sin(a)), (end * math.cos(a), end * math.sin(a))]), "#8E9AAD", 2.2 * old + 0.4)
            return
        reach = s.reach * min(1, r.special_time / 0.15) * (0.95 * s.flame if r.torch else 1)

        def half(far):
            return s.wide[0] + (s.wide[1] - s.wide[0]) * far

        def low(far):                                # it sweeps over the ground
            return max(half(far), 46 * min(1, 0.3 + 4 * far))
        if r.torch:
            for share, paint in ((1, FLAME_LOW), (0.74, HOT), (0.44, "#FFE3A8")):
                n, top, under = 12, [], []
                for k in range(n + 1):
                    far = k / n
                    wave = 1 + 0.22 * math.sin(9 * far * 3 - now * 34) + 0.12 * math.sin(k * 2.1 + now * 51)
                    end = min(1, (1 - far) / 0.35) ** 0.6
                    wide = half(far) * share * wave * end * min(1, 0.45 + 2.2 * far)
                    px = reach * (0.55 + 0.5 * share) * far
                    top.append((px, -wide - 10 * far * far))
                    under.append((px, 0.9 * wide * low(far) / half(far) - 6 * far * far))
                self.poly(at(top + under[::-1]), paint, "")
        else:
            for k in range(9):                       # the wind
                side, old = -1 + k / 4, (now * 2.6 + k * 0.43) % 1
                points = []
                for q in range(7):
                    far = old - 0.05 * q
                    if 0 < far * s.reach < reach:
                        points.append((s.reach * far, side * (half(far) if side < 0 else low(far)) * 0.9 + 4 * math.sin(far * 14 + k)))
                if len(points) > 1:
                    self.line(at(points), self.blend("#4A5364", "#C9D3E2", math.sin(math.pi * old)), 2.4)
        for k in range(16):                          # drops of oil in it
            old = (now * 2.9 + k * 0.618) % 1
            if old * s.reach > reach:
                continue
            side = math.sin(k * 5.3 + 1)
            px, py = s.reach * old, side * (half(old) if side < 0 else low(old)) * 0.85 + 6 * old * old
            size = (2.2 + 1.8 * abs(math.sin(k * 2.7)))
            if r.torch:
                self.circle(*at([(px, py)])[0], 0.8 * size, "#FFE3A8", "", 0)
            else:
                tail = 9 + 7 * old
                self.poly(at([(px + size, py), (px, py - size), (px - tail, py - 2 * old), (px, py + size)]),
                          "#0E0B12", "#5B4A8C", 1)

    def draw_oily(self, r):
        """Oil runs down the enemy and drips off."""
        left, high = min(1, r.oily / 0.5), r.height / 88
        half = r.spec.width / 2
        for k, (x, y, size) in enumerate(((-0.35, -70, 7), (0.4, -58, 6), (-0.1, -46, 8), (0.45, -34, 5), (-0.5, -30, 6))):
            run = (4 + 3 * math.sin(self.clock * 1.6 + k)) * left
            a, b = r.place([(x * half * 1.3, y * high), (x * half * 1.3, y * high + size + run)])
            self.line([a, b], "#5B4A8C", size * 1.1 * left + 2)
            self.line([a, b], "#0E0B12", size * 1.1 * left)
            self.circle(*a, size * left, "#0E0B12", "#5B4A8C", 1.1)
            self.circle(a[0] - 0.3 * size, a[1] - 0.3 * size, 0.24 * size * left, "#3F8FA8", "", 0)
        for k in range(3):
            fall = (self.clock * 1.7 + k * 0.37) % 1
            self.circle(r.x + (k - 1) * half * 0.8, min(r.y - 26 + 60 * fall * fall, FLOOR - 1), 2.4 * left, "#0E0B12", "#5B4A8C", 0.8)

    def draw_burning(self, r):
        """Flames all over him."""
        size, high, half = min(1, r.burning / 0.4), r.height / 88, r.spec.width / 2
        for k, (px, py) in enumerate(((-0.9, -14), (0.85, -20), (-0.5, -42), (0.6, -50), (0, -28), (-0.6, -72), (0.35, -80))):
            x, y = r.place([(px * half, py * high)])[0]
            now = self.clock * (10 + k * 1.3 % 3) + 2.4 * k
            tall, bend = size * (27 + 8 * math.sin(now)), 5 * math.sin(0.8 * now + k) - r.vx * 0.03
            for share, paint in ((1, FLAME_LOW), (0.66, HOT), (0.34, "#FFE3A8")):
                wide = 9 * share * size
                self.poly([(x - 0.6 * wide, y + 5 * share), (x - wide, y - 0.25 * tall * share), (x + bend * share, y - tall * share),
                           (x + wide, y - 0.25 * tall * share), (x + 0.6 * wide, y + 5 * share)], paint, "")

    def draw_oil_fire(self, r, front=False):
        """The fire on his oil: high flames behind the robots, low ones in front of them."""
        for oil in r.oil:
            if not oil.fire:
                continue
            (x1, x2), size = oil.fire, min(1, oil.left / 0.5) * (0.5 if front else 1)
            n = max(1, round((x2 - x1) / 15))
            for k in range(n + 1):
                x = x1 + (x2 - x1) * (k + (0.5 if front else 0)) / n
                if x > x2:
                    continue
                now = self.clock * (9 + k * 1.7 % 3) + k * 2.4 + 2 * front
                high = size * (30 + 9 * math.sin(now) + 6 * math.sin(1.7 * now + k))
                bend = 4 * math.sin(now * 0.7 + k)
                for share, paint in ((1, FLAME_LOW), (0.68, HOT), (0.36, "#FFE3A8")):
                    wide, tall = 10 * share * (0.7 + 0.3 * size), high * share
                    self.poly([(x - wide, oil.y + 2), (x - 0.75 * wide, oil.y - 0.35 * tall), (x + bend * share, oil.y - tall),
                               (x + 0.75 * wide, oil.y - 0.35 * tall), (x + wide, oil.y + 2)], paint, "")

    def draw_coal(self, r):
        """The lump he has thrown. It leaves a trail, and glows on the ground until it blows up."""
        c = r.coal
        beat = 0.5 + 0.5 * math.sin(self.clock * (10 if c.lies else 25))
        if c.lies:
            self.circle(c.x, c.y, c.size + 5 + 3 * beat, self.blend("#4A3A38", "#8A3A14", beat), "", 0)
        elif c.ready:
            for k in range(1, 6):                    # where it was a moment ago
                back = k * 0.022
                if back > c.age or c.y - c.vy * back + GRAVITY / 2 * back * back > FLOOR - 0.5 * c.size:
                    break
                self.circle(c.x - c.vx * back, c.y - c.vy * back + GRAVITY / 2 * back * back,
                            c.size * (1 - 0.15 * k), (HOT, FLAME_LOW)[k % 2], "", 0)
        if c.ready:                                  # he can blow it up now: a flash, then a glow around it
            new = max(0.0, 1 - (c.age - c.arm) / 0.12)
            self.circle(c.x, c.y, c.size + 4 + 9 * new, self.blend("#F0621E", "#FFF1C4", new), "", 0)
        if c.fuse is not None:                       # about to blow up: it flashes and spits sparks
            flash = math.sin(self.clock * 60) > 0
            self.circle(c.x, c.y, c.size + (9 if flash else 5), "#FFE3A8" if flash else HOT, "", 0)
            for k in range(6):
                a, far = k * math.pi / 3 + self.clock * 9, c.size + 9 + 7 * abs(math.sin(self.clock * 31 + 2 * k))
                self.line([(c.x + (far - 5) * math.cos(a), c.y + (far - 5) * math.sin(a)), (c.x + far * math.cos(a), c.y + far * math.sin(a))], "#FFC45A", 2)
        turn = c.x / c.size if c.lies else self.clock * 11      # rolls on the ground
        self.poly([(c.x + c.size * (1.05 if k % 2 else 0.85) * math.cos(turn + k * math.pi / 3.5),
                    c.y + c.size * (1.05 if k % 2 else 0.85) * math.sin(turn + k * math.pi / 3.5)) for k in range(7)],
                  COAL_MID, COAL_DARK, 2)
        if c.oily:
            self.circle(c.x, c.y, c.size + 1.5, "", "#5B4A8C", 2.6)
            self.circle(c.x - 3, c.y - 4, 1.6, "#3F8FA8", "", 0)
        for a in (0.5, 2.6, 4.7):                    # glowing cracks
            self.line([(c.x, c.y), (c.x + 0.72 * c.size * math.cos(turn + a), c.y + 0.72 * c.size * math.sin(turn + a))],
                      self.blend("#F0621E", "#FFE08A", beat) if c.ready or c.fuse is not None else "#6E3A24", 2)

    def draw_oven(self, r, color):
        """A black stove on two heavy feet, full of glowing coal. His head is a chimney with a
        red lid and one lamp, and he hits with a bowl of coal."""
        def scaled(place):
            return lambda points: place([(0.92 * x, 0.92 * y) for x, y in points])

        def tint(paint):                             # hurt, blinking or stone
            return paint if color == COLORS[9] else self.blend(paint, color, 0.7)

        at, at_arm = (scaled(place) for place in self.crouched(r))
        slide = r.roll > 0
        if slide:                                    # leans back against the way he slides
            whole = r.spec.roll.roll_time
            tip = -9 * r.roll_way * r.facing * min(1, (whole - r.roll) / 0.08, r.roll / 0.08)
            at, at_arm = self.posed(at, tip, 37), self.posed(at_arm, tip, 37, whole=True)
        alive = r.stone <= 0 and r.health > 0
        main, mid = tint(COAL), tint(COAL_MID)
        push = self.swing(r, 0, -0.15, 1) if self.stabbing(r) else 0       # how far the arm is out
        # For a throw he pulls the bowl down and back, and flicks it up: -1 is down there, 1 up in front.
        flick = 0
        if r.lobbing or r.charge is not None:
            flick = self.swing(r, 0, -1, 1) if r.lobbing else -min(1, 0.4 + 0.6 * r.charge)
        heat = 0.5 + 0.5 * math.sin(self.clock * 6)
        heat = max(heat, push, self.power(r)) if alive else 0
        ember = tint(self.blend("#E0500F", "#FF8A1E", heat))
        hot = tint(self.blend("#FF9A2A", "#FFD070", heat))
        nervous = 0.7 * math.sin(self.clock * 41) if alive else 0          # he trembles, and his lid rattles
        rattle = -1.3 * max(0, math.sin(self.clock * 29)) if alive else 0

        def poly(points, fill, outline=COAL_DARK, width=2, at=at):
            self.poly(at(points), fill, outline, width)

        def stroke(points, fill, width, at=at):
            self.line(at(points), fill, width)

        def dot(x, y, size, fill, outline=COAL_DARK, width=1.5, at=at):
            self.circle(*at([(x, y)])[0], size, fill, outline, width)

        def coals(spots, at=at):
            for n, (x, y, size) in enumerate(spots):
                poly([(x + size * math.cos(n + k * math.pi / 3), y + 0.85 * size * math.sin(n + k * math.pi / 3))
                      for k in range(6)], tint("#1E1412" if n % 2 else "#8A2A0A"), "#0C0605", 1, at)

        fast = math.hypot(r.vx, r.vy)
        if alive and r.blown and not r.on_ground and fast > 330:           # the explosion carries him
            c, d = -r.vx / fast, -r.vy / fast
            x, y = at([(0, -30)])[0]
            long = min(1, (fast - 330) / 400)
            for k in range(7, 0, -1):                # smoke, then flames under his feet
                far = (24 + 13 * k) * (0.5 + 0.5 * long)
                sway = (3 + k) * math.sin(self.clock * 23 + k * 2.3)
                self.circle(x + far * c - sway * d, y + far * d + sway * c, 4 + 0.9 * k, ("#4A505C", "#5B616C")[k % 2], "", 0)
            for side in (-1, 0, 1):
                for share, paint in ((1, FLAME_LOW), (0.66, HOT), (0.34, "#FFE3A8")):
                    wide, tip = 9 * share, (34 + 34 * long - 12 * abs(side)) * (0.45 + 0.55 * share) + 5 * math.sin(self.clock * 37 + side * 2)
                    a, b = x - 9 * side * d, y + 9 * side * c
                    self.poly([(a - wide * d, b + wide * c), (a + tip * c, b + tip * d), (a + wide * d, b - wide * c)], paint, "")
        if alive:                                    # smoke out of his pipe
            x, y = at([(1.5, -114)])[0]
            for k in range(4):
                old = (self.clock * 0.6 + k / 4) % 1
                self.circle(x + r.facing * (3 * math.sin(old * 7 + k) - 15 * old), y - 24 * old,
                            2.2 + 4.6 * old, self.blend("#8F96A3", "#3A414D", old ** 0.8), "", 0)

        # Legs: short steel rods in heavy feet. He slides with one foot ahead, and oil sprays up.
        back, front = self.stride(r, 12, 12, 12)
        if slide:
            ahead = r.roll_way * r.facing
            back, front = (-9 * ahead, 0), (22 * ahead, 0)
            for k in range(6 if r.on_ground else 0):
                old = (self.clock * 4 + k / 6) % 1
                self.circle(r.x - r.roll_way * (18 + 46 * old + 5 * (k % 3)), r.y - (16 + 5 * (k % 2)) * 4 * old * (1 - old) - 1,
                            3 * (1 - 0.6 * old), "#0E0B12", "#5B4A8C", 0.8)
        (near, near_up), (far, far_up) = sorted((back, front))
        for (foot, lift), hip, fill in (((far, far_up), 8, mid), ((near, near_up), -9, main)):
            stroke([(hip, -37), (foot, -20 - lift)], COAL_DARK, 9)
            stroke([(hip, -37), (foot, -20 - lift)], STEEL, 5)
            top = hip * 0.35 + foot * 0.65
            poly([(top - 5.5, -25 - lift), (top + 5.5, -25 - lift), (foot + 10, -7 - lift), (foot + 10, -lift),
                  (foot - 9, -lift), (foot - 9, -7 - lift)], fill)
            stroke([(foot - 9, -7 - lift), (foot + 10, -7 - lift)], COAL_DARK, 1.6)
            dot(top, -19 - lift, 1.5, STEEL, width=0.8)
        poly([(-16, -41), (14, -41), (11, -34), (-13, -34)], mid)

        # Body: iron plates, with the coal behind the bars of his oven door.
        poly([(-14, -72), (11, -72), (18, -65), (18, -46), (13, -39), (-15, -39), (-23, -47), (-23, -62)], main)
        poly([(-14, -71), (-22, -61.6), (-22, -47.4), (-14.6, -40), (-9, -40), (-13, -48), (-13, -62), (-8, -71)], mid, "", 0)
        seam = [(-8, -70.4), (-13, -62), (-13, -48), (-9, -40.6)]
        stroke(seam, COAL_DARK, 3.4)
        stroke(seam, ember, 1.5)
        for x, y in ((-18.4, -59), (-18.4, -50)):
            dot(x, y, 1.2, STEEL, width=0.8)
        poly([(3, -65), (14, -65), (18, -61), (18, -49), (14.6, -45), (3, -45), (-1.6, -49.6), (-1.6, -60.4)], mid)
        poly([(4, -62.6), (13.2, -62.6), (16, -59.8), (16, -50), (13.4, -47.2), (4, -47.2), (0.8, -50.4), (0.8, -59.4)],
             tint("#7A1E08"), width=1.2)
        poly([(1, -54.6), (15.8, -54.6), (15.8, -50), (13.3, -47.4), (4.2, -47.4), (1, -50.4)], ember, "", 0)
        coals([(4.4, -50, 2.6), (8.6, -50.4, 2.8), (12.8, -50, 2.6), (6.6, -53.4, 2.4), (11, -53.6, 2.4)])
        if r.special in ("inhale", "blow"):          # the door is open, and it glows inside
            poly([(2, -61.6), (15, -61.6), (15, -48.2), (2, -48.2)], tint("#FFC45A" if r.torch else "#F0621E"), "", 0)
            poly([(5, -58.8), (13, -58.8), (13, -51), (5, -51)], tint("#FFF0C0" if r.torch else "#FFB347"), "", 0)
        else:
            for y in (-58.8, -55, -51.2):
                stroke([(0.6, y), (16.4, y)], COAL_DARK, 1.9)

        # Neck and head. The fire in it gets brighter until his stab has sparks again, and then it blinks a little.
        heat = 0
        if alive:
            heat = (0.8 * (1 - r.spark_wait / r.spec.sparks_cooldown) if r.spark_wait
                    else 0.86 + 0.14 * math.sin(self.clock * 9))
        def head(points):
            return at([(x + nervous, y) for x, y in points])

        def lid(points):
            return at([(x + nervous, y + rattle) for x, y in points])
        poly([(-1, -78), (8, -78), (9, -71), (-2, -71)], mid, at=head)
        stroke([(-1, -74.6), (8.4, -74.6)], STEEL, 1.4, head)
        poly([(-9, -94), (13, -94), (13, -80), (9.6, -76.6), (-5.6, -76.6), (-9, -80)], tint("#3B3F49"), at=head)
        poly([(-8.2, -93), (-3.4, -93), (-3.4, -77.4), (-5.4, -77.4), (-8.2, -80.2)], tint("#2A2D35"), "", 0, head)
        poly([(3, -85), (13, -85), (13, -80), (10.4, -77.6), (3, -77.6)], tint(self.blend("#23262D", "#FFC45A", heat)), width=1.4, at=head)
        for x in (5.4, 8, 10.6):
            stroke([(x, -84), (x, -78.8)], tint(self.blend("#6B7280", COAL_DARK, min(1, 2 * heat))), 1.1, head)
        poly([(-3, -111), (6, -111), (19, -96), (17, -91.5), (-13, -91.5), (-16, -96)], tint(LID), at=lid)
        poly([(-3, -110), (-15, -96), (-12.4, -92.4), (-6, -92.4), (-6, -97), (0, -110)], tint(LID_DARK), "", 0, lid)
        stroke([(-14.6, -96), (18, -96)], COAL_DARK, 1.4, lid)
        if heat:                                     # it shines out from under the lid
            stroke([(-11.5, -90.4), (15.5, -90.4)], self.blend("#23262D", HOT, heat), 4, lid)
            stroke([(-10, -90.4), (14, -90.4)], self.blend("#23262D", "#FFE3A8", heat), 1.8, lid)
        poly([(-4, -113.5), (7, -113.5), (7, -110), (-4, -110)], mid, width=1.6, at=lid)
        dot(9, -100.4, 4.7, mid, width=1.6, at=lid)
        dot(9, -100.4, 3.3, self.blend("#5A3A1E", "#FFB03A", heat) if alive else mid, "", 0, lid)
        if alive:
            dot(9.8, -100.6, 1.5, self.blend("#7A5230", "#FFF6CF", heat), "", 0, lid)

        # Arm: it slides out like a piston, and the big bowl tips forward so that the coal hits.
        out = max(0, push)
        shoulder, elbow = (-7, -54), (5 + 15 * push, -37.5 - 14 * out)
        hand = (24 + 44 * push, -41 - 16 * out)
        if flick < 0:
            elbow, hand = (5 + 9 * flick, -37.5 - 2 * flick), (24 + 11 * flick, -41 - 9 * flick)
        elif flick:
            elbow, hand = (5 + 6 * flick, -37.5 - 14 * flick), (24 + 6 * flick, -41 - 29 * flick)
        for start, end in ((shoulder, elbow), (elbow, hand)):
            stroke([start, end], COAL_DARK, 10, at_arm)
            stroke([start, end], STEEL, 6, at_arm)
        if out > 0.2:                                # the sleeve that the rod comes out of
            sleeve = [elbow, (elbow[0] + 0.45 * (hand[0] - elbow[0]), elbow[1] + 0.45 * (hand[1] - elbow[1]))]
            stroke(sleeve, COAL_DARK, 13, at_arm)
            stroke(sleeve, main, 9, at_arm)
        dot(*shoulder, 5.8, main, width=2, at=at_arm)
        dot(*shoulder, 2, STEEL, "", 0, at_arm)
        dot(*elbow, 4, main, width=1.8, at=at_arm)
        tip = self.turned(*hand, 78 * out + (14 * flick if flick < 0 else -16 * flick))

        def bowl(points):
            return at_arm(tip(points))
        poly([(3, -5), (7, -12), (14, -14.4), (21, -12), (25, -5)], hot, width=1.8, at=bowl)
        left = [(7.4, -7.6, 3.5), (20.8, -7.6, 3.5)]
        coals(left if r.coal or r.coal_wait else [left[0], (14, -11, 3.9), left[1]], bowl)     # the big one is thrown
        poly([(0, -5.6), (28, -5.6), (22.6, 6.4), (5.4, 6.4)], main, at=bowl)
        stroke([(4, -1.4), (24, -1.4)], ember, 2, bowl)
        if alive:                                    # a few sparks, and many when he hits
            for k in range(3):
                old = (self.clock * 1.1 + k / 3) % 1
                x, y = bowl([(14 + 6 * (k - 1), -14)])[0]
                self.circle(x + 3 * math.sin(8 * old + k), y - 17 * old, 1.6 * (1 - old) + 0.4, hot, "", 0)
        age = r.attack_time - r.attack.windup_time if self.stabbing(r) else -1
        if age >= 0 and r.sparking:                  # sparks fly out of the bowl to all sides
            x, y = r.middle()
            old = min(1, age / (r.attack.hit_time + r.attack.recover_time))
            far = r.spec.sparks * (1 - (1 - old) ** 3)
            for k in range(34):
                a, long = k * math.tau / 34 + 0.2 * math.sin(k * 4.1), far * (0.72 + 0.28 * math.sin(k * 5.3))
                if old > 0.55 + 0.45 * (k * 0.618 % 1):
                    continue
                drop, tail = 26 * old * old, 1 - 0.3 * (1 - old)
                ends = [(x + long * q * math.cos(a), min(y + long * q * math.sin(a) + drop * q, FLOOR - 1)) for q in (tail, 1)]
                self.line(ends, ("#FFE3A8", "#FFC45A", HOT)[k % 3], 3.4 * (1 - 0.7 * old))

    def draw_spring(self, r, color):
        """The boxer bot. While he spins, his back is a mirrored front."""
        if r.attack_time is None or r.attack is not r.spec.air_stab:
            self.draw_boxer(r, color)
            return
        turn, out = self.whirled(r)
        facing, wide = r.facing, (r.spec.width / 2 + r.attack.reach) * out
        for half in (1, 0):                          # wind around him, behind him and in front
            for size, y, paint in ((1.0, -64, "#FFFFFF"), (0.86, -56, COPPER_LIGHT)):
                self.line(r.place([(wide * size * math.cos(a), y + (-1 if half else 1) * 13 * size * math.sin(a))
                                   for a in (0.15 + k * 2.84 / 12 for k in range(13))]), paint, 1 + 2 * out)
            if half:
                r.facing = facing if math.cos(turn) >= 0 else -facing
                self.draw_boxer(r, color)
                r.facing = facing

    def draw_boxer(self, r, color):
        """A copper piston on a big steel spring, with two heavy steel balls as fists."""
        if color == COLORS[8]:
            main, low, light, edge, eye = color, COPPER_MID, COPPER_LIGHT, COPPER_DARK, "#FFF6E6"
        elif color == STONE:
            main, low, light, edge, eye = STONE, "#80848A", "#C9CCD1", "#3A3D42", "#D5D8DC"
        else:
            main, low, light, edge, eye = color, self.blend(color, COPPER_DARK, 0.3), "#FFFFFF", COPPER_DARK, "#FFF6E6"
        foot, top, lean, nod, sink, arms = self.spring_pose(r)
        heat = r.charge or 0
        if r.attack_phase in ("windup", "active") and r.attack is r.spec.heavy:
            heat = r.attack_charge
        if r.special in ("heat", "beat"):
            heat = min(1, r.special_time / r.spec.special.ready_time) if r.special == "heat" else 1
        both = r.special in ("heat", "beat")         # otherwise only the front ball glows

        if r.roll and abs(r.vx) > 100:               # wind behind him
            back = -r.roll_way * r.facing
            for y, long in ((-14, 34), (-34, 52), (-54, 40)):
                self.line(r.place([(back * 24, y), (back * (24 + long), y)]), COPPER_LIGHT, 2.5)

        def poly(points, fill, outline=IRON_DARK, width=2):
            self.poly(r.place(points), fill, outline, width)

        def circle(x, y, size, fill, outline=IRON_DARK, width=1.6):
            self.circle(*r.place([(x, y)])[0], size, fill, outline, width)

        def line(points, fill, width):
            self.line(r.place(points), fill, width)

        def coil(a, b, wide, turns, wire, rod):
            """A steel spring from a to b, around a rod."""
            line([a, b], IRON_DARK, rod + 2.4)
            line([a, b], IRON_MID, rod)
            long = math.dist(a, b) or 1
            to = (b[0] - a[0]) / long, (b[1] - a[1]) / long

            def at(k, side):
                return (a[0] + to[0] * long * k - to[1] * wide * side, a[1] + to[1] * long * k + to[0] * wide * side)
            for i in range(turns):
                bar = [at(i / turns, -1), at((i + 0.55) / turns, 1)]
                line(bar, IRON_DARK, wire + 2.4)
                line(bar, "#AAB3C2", wire)

        def arm(shoulder, elbow, ball, a, size, back):
            line([shoulder, elbow], edge, 8.8)
            line([shoulder, elbow], low if back else main, 5.2)
            at = self.turned(*ball, math.degrees(a))
            cuff = at([(-5 * size, 0)])[0]
            coil(elbow, cuff, 3.7, max(3, min(11, round(math.dist(elbow, cuff) / 6))), 2.3, 2.4)
            circle(*elbow, 3.9, IRON_MID if back else IRON)
            (x, y), = at([(9.5 * size, 0)])
            wide = 11.5 * size
            if heat and (both or not back):
                circle(x, y, wide + 1 + 2.6 * heat, self.blend(COPPER_MID, SPECIAL, heat), "", 0)
            circle(x, y, wide, "#3B424D" if back else IRON_MID, IRON_DARK, 2.2)
            circle(x - 0.1 * wide, y - 0.14 * wide, 0.78 * wide, self.blend("#59626F" if back else IRON, "#FF9A3C", 0.7 * heat * (both or not back)), "", 0)
            line([(x + 0.55 * wide * math.cos(t), y + 0.55 * wide * math.sin(t)) for t in (-2.6, -2.2, -1.8)],
                 "#7C8796" if back else IRON_LIGHT, 2.6 * size)
            poly(at([(q * size, p * size) for q, p in ((-6, -7), (0, -7), (1.5, -5), (1.5, 5), (0, 7), (-6, 7))]),
                 low if back else main, edge, 1.8)

        body = self.turned(*top, math.degrees(lean))
        neck = body([(1, -30 + sink)])[0]
        head = self.turned(*neck, math.degrees(lean * 0.5 + nod))
        front, rear = arms
        arm(body([(5, -24)])[0], *rear, True)
        coil((0, -18 - foot), top, 7.5, 3 if top[1] > -34 else 4, 3.4, 6)
        if r.surge:                                  # and it glows
            for x in (-12, 12):
                line([(x, -21), (x, -21 - 7 * r.surge)], self.blend(COPPER_MID, SPECIAL, r.surge), 3)
        # The foot, a heavy bell.
        f = lambda points: [(x, y - foot) for x, y in points]
        bell = [(-8, -17), (8, -17), (12, -12), (18, -5), (-18, -5), (-12, -12)]
        poly(f(bell), main, edge)
        poly(f([(-7, -16), (-2, -16), (-5, -11), (-8, -6), (-16, -6), (-11, -12)]), low, "")
        poly(f([(-19, -6), (19, -6), (21, 0), (-21, 0)]), IRON_MID, IRON_DARK, 1.8)
        poly(f([(-9.5, -20), (9.5, -20), (9.5, -16), (-9.5, -16)]), IRON, IRON_DARK, 1.7)
        # The motor on his back. It runs faster when he moves and fastest when he charges.
        dead = r.stone > 0 or r.health <= 0
        power = max(heat, r.surge or 0)
        turn = self.turning(r, 0 if dead else 2 if r.stun > 0 or r.down_timer > 0
                            else 7 + abs(r.vx) / 30 + 20 * power)
        # Two pistons push out at the back, one after the other.
        for k, y in enumerate((-25, -14)):
            at = self.turned(-8, y, 24)
            out = 11 + 4 * (1 + math.sin(turn + k * math.pi))
            poly(body(at([(-8, -1.6), (-out - 1, -1.6), (-out - 1, 1.6), (-8, 1.6)])), IRON_LIGHT, IRON_DARK, 1.4)
            poly(body(at([(-out, -4.3), (-out - 4.5, -4.3), (-out - 4.5, 4.3), (-out, 4.3)])),
                 self.blend(IRON, SPECIAL, power), IRON_DARK, 1.6)
            poly(body(at([(0, -4.6), (-10, -4.6), (-10, 4.6), (0, 4.6)])), low, edge, 1.8)
            line(body(at([(-6.4, -3.6), (-6.4, 3.6)])), edge, 1.4)
        # The body: a joint and an engine block.
        poly(body([(-6, 0), (-6, -10), (6, -10), (6, 0)]), IRON_MID, IRON_DARK, 1.8)
        poly(body([(-9, -9), (-11, -12), (-11, -27), (-8, -30), (8, -30), (11, -27), (11, -12), (9, -9)]), main, edge)
        poly(body([(-8.4, -10), (-10, -12.4), (-10, -26.6), (-7.6, -29), (-4, -29), (-5, -10)]), low, "")
        poly(body([(1.5, -17.5), (9, -17.5), (9, -11.5), (1.5, -11.5)]), edge, edge, 1)
        poly(body([(-8.5, -2), (8.5, -2), (8.5, 2.5), (-8.5, 2.5)]), IRON, IRON_DARK, 1.7)
        # The head: a piston. Its rings glow when he charges.
        poly(head([(-13, -27), (14, -27), (14, -3), (11, 0), (-10, 0), (-13, -3)]), main, edge)
        poly(head([(-12, -26), (-6, -26), (-6, -1), (-9.6, -1), (-12, -3.4)]), low, "")
        poly(head([(4, -19), (12, -19), (11.4, -3), (4.6, -3)]), edge, edge, 1)
        if r.stun == 0 and r.down_timer == 0 or r.stone:
            poly(head([(6.4, -18), (9.6, -18), (9.2, -5), (6.8, -5)]), eye, "")
        else:                                        # the light flickers and is low
            poly(head([(6.6, -10), (9.4, -10), (9.2, -5), (6.8, -5)]), eye, "")
        for y in (-24.5, -20.2):
            poly(head([(-14.6, y - 1.6), (15.6, y - 1.6), (15.6, y + 1.6), (-14.6, y + 1.6)]),
                 self.blend(IRON, SPECIAL, heat), self.blend(IRON_DARK, COPPER_MID, heat), 1.6)
        poly(head([(-12.5, -33), (13.5, -33), (15.5, -30.6), (15.5, -27.4), (-14.5, -27.4), (-14.5, -30.6)]), main, edge, 1.8)
        line(head([(-9, -30.8), (1, -30.8)]), light, 1.3)
        circle(*head([(-3.8, -9.5)])[0], 4.1, IRON, edge, 1.7)
        circle(*head([(-3.8, -9.5)])[0], 1.8, edge, "", 0)
        if r.health < 0.35 * r.spec.health:          # cracks
            line(head([(-9, -26), (-5, -19), (-9, -14)]), edge, 1.7)
            line(body([(8, -28), (3, -24), (6, -20)]), edge, 1.7)
        shoulder = body([(-3, -23)])[0]
        if r.special == "beat":
            self.draw_flames(r)
        arm(shoulder, *front, False)
        if r.special == "cool":
            self.draw_smoke(r, [front[1], rear[1]])
        circle(*shoulder, 5.4, main, edge, 1.9)
        circle(*shoulder, 1.6, IRON, edge, 1)

    def draw_flames(self, r):
        """Blurred balls and the fire that they shoot out."""
        s, t = r.spec.special, self.clock
        far = r.spec.width / 2 + r.flame_far
        last = r.special_time > (s.punches - 1) * s.punch_every
        grow = min(1, r.special_time / 0.12)

        def tongue(y, start, long, wide, paint, k):
            """One flame: it gets thicker and wilder on the way, and its tip flickers."""
            n = 9
            up, down = [], []
            for i in range(n + 1):
                q = i / n
                thick = wide * (0.6 + 0.9 * q) * (1 - q ** 3) * (1 + 0.22 * math.sin(26 * q - t * 40 + k * 2))
                wave = (2 + 7 * q) * q * math.sin(11 * q - t * 30 + k * 2.1)
                up.append((start + long * q, y + wave - thick))
                down.append((start + long * q, y + wave + thick))
            self.poly(r.place(up + down[-2::-1]), paint, "", 0)

        rows = ((-75, 0.86, 9), (-46, 0.80, 8), (-61, 1.0, 12))
        for paint, share, thin in ((FLAME_LOW, 1.0, 1.0), (HOT, 0.84, 0.70), (SPECIAL, 0.62, 0.42), ("#FFFFFF", 0.30, 0.2)):
            for k, (y, long, wide) in enumerate(rows):
                flicker = 1 if last else 0.88 + 0.12 * math.sin(t * 47 + k * 2.3)
                tongue(y, 34, (far - 34) * long * flicker * share * grow, wide * thin * (1.5 if last else 1), paint, k)
        for k in range(9):                           # sparks and bits of fire fly out in front
            way = (t * 3.1 + k * 0.37) % 1
            x, y = 50 + (far - 30) * way, -61 + (20 + 22 * way) * math.sin(k * 2.4 + 0.6)
            self.circle(*r.place([(x, y)])[0], 3.4 * (1 - way) + 0.8, (HOT, SPECIAL, FLAME_LOW)[k % 3], "", 0)
        if not last:                                 # more balls than he has
            for k in range(3):
                way = (t * 9.7 + k / 3) % 1
                x, y = 38 + 38 * way, (-73, -49, -60)[k] + 3 * math.sin(t * 31 + k * 2)
                self.line(r.place([(x - 26, y), (x - 8, y)]), IRON_LIGHT, 2.2)
                self.circle(*r.place([(x, y)])[0], 9.5, self.blend(IRON, HOT, 0.35 + 0.4 * way), IRON_DARK, 1.6)

    def draw_smoke(self, r, balls):
        """His balls smoke while they cool down."""
        for k, (x, y) in enumerate(balls * 2):
            up = (self.clock * 1.6 + k * 0.27) % 1
            self.circle(*r.place([(x + 9 + 4 * math.sin(up * 5 + k), y - 12 - 34 * up)])[0], 2.5 + 4 * up,
                        self.blend("#8A919D", "#313844", up), "", 0)

    # ---- the squid bot ----

    @staticmethod
    def oval(x, y, a, b, n=16, start=0, end=360):
        return [(x + a * math.cos(math.radians(start + (end - start) * k / n)),
                 y + b * math.sin(math.radians(start + (end - start) * k / n))) for k in range(n + 1)]

    def draw_leak(self, r, body, cracks):
        """Water comes out of the cracks in the tank: first a few drops, then a thin jet,
        and in the end some also runs down the glass. All of it at the back."""
        ground = r.y if r.on_ground else FLOOR
        pull = 750

        def drop(x, y, vx, vy, size):
            way = math.atan2(vy, vx)                 # pointed at the back, round in front
            at = self.turned(x, y, math.degrees(way))
            long = 1 + min(1.3, math.hypot(vx, vy) / 260)
            self.poly(at([(-size * 1.6 * long, 0), (-size * 0.3, -size), (size * 0.8, -size * 0.6), (size, 0),
                          (size * 0.8, size * 0.6), (-size * 0.3, size)]), WATER, WATER_DARK, 1.2)

        def splash(x, share):                        # where a drop lands
            for side in (-1, 1):
                self.circle(x + side * (3 + 9 * share), ground - 2 - 7 * math.sin(math.pi * share),
                            1.8 * (1 - 0.6 * share), FOAM)

        def fall(x, y, vx, vy, since, every, count, size):
            """Drops that leave the end of the water one after the other, down to the ground."""
            high = max(1.0, ground - y)
            lands = (-vy + math.sqrt(vy * vy + 2 * pull * high)) / pull
            for k in range(count):
                old = (self.clock + k * every / count) % every + since
                if old < lands:
                    drop(x + vx * old, y + vy * old + pull / 2 * old * old, vx, vy + pull * old, size * (1 - 0.12 * (k % 2)) * min(1, (since + every - old) / 0.12))
                elif old < lands + 0.16:
                    splash(x + vx * lands, (old - lands) / 0.16)

        (x, y), = body([(-26, -76.5)])
        f = -r.facing
        if cracks == 1:                              # a drop grows at the crack and falls
            self.circle(x, y + 1.5, 0.8 + 1.9 * (self.clock % 0.9) / 0.9, WATER, WATER_DARK, 1)
            fall(x, y + 2, 8 * f, 0, 0, 0.9, 1, 2.4)
            return
        beat = 1 + 0.07 * math.sin(self.clock * 13) + 0.04 * math.sin(self.clock * 31)
        vx, vy = (38 if cracks == 2 else 58) * beat * f - 0.15 * r.vx, -18 * beat
        thick, solid = (1.6, 0.13) if cracks == 2 else (2.1, 0.17)
        arc = [(x + vx * t, y + vy * t + pull / 2 * t * t, t) for t in (solid * k / 7 for k in range(8))]
        up, down = [], []
        for px, py, t in arc:                        # it gets thinner until it breaks into drops
            a = math.atan2(vy + pull * t, vx)
            half = thick * (1 - 0.6 * t / solid) + 0.5 * math.sin(40 * t - self.clock * 30)
            up.append((px - half * math.sin(a), py + half * math.cos(a)))
            down.append((px + half * math.sin(a), py - half * math.cos(a)))
        self.poly(up + down[::-1], WATER, WATER_DARK, 1.3)
        self.line([(px, py) for px, py, t in arc[:5]], FOAM, 1.1)
        fall(x, y, vx, vy, solid, 0.55, 3 if cracks == 2 else 4, 2.0 if cracks == 2 else 2.4)
        if cracks > 2:                               # runs down the glass and drips from the collar
            way = body([(-26, -76), (-27.3, -71), (-23.5, -61), (-17.5, -52), (-17, -46)])
            self.line(way, WATER_DARK, 4.2)
            self.line(way, WATER, 2.2)
            for k in range(2):
                share = (self.clock * 1.4 + k / 2) % 1 * (len(way) - 1)
                q = min(int(share), len(way) - 2)
                (ax, ay), (bx, by) = way[q], way[q + 1]
                self.circle(ax + (bx - ax) * (share - q), ay + (by - ay) * (share - q), 2.3, FOAM, WATER_DARK, 1)
            fall(way[-1][0], way[-1][1], 6 * f, 0, 0, 0.7, 2, 2.5)

    def draw_squid(self, r, color):
        """A squid in an aquarium steers it with two levers. It stands on a jet of water."""
        helpless = r.stun > 0 or r.down_timer > 0
        low, wide = r.height / r.spec.height * 0.97, 1 + 0.10 * r.duck
        whole = r.spec.roll.roll_time * (1 + (r.spec.water.surge_long - 1) * r.wave)
        surf = min(1, 2.2 * math.sin(math.pi * min(1, r.roll / whole))) if r.roll else 0
        lean = 0 if helpless else max(-1.2, min(1.2, r.facing * r.vx / 300))
        bob = 0 if helpless else math.sin(self.clock * 3)

        def at(points):
            return r.place([(x * wide, y * low) for x, y in points])

        def body(points):
            return at([(x + lean * (-y - 14) * 0.14, y + bob) for x, y in points])

        def dot(x, y, size, fill, edge="", width=1):
            self.circle(*body([(x, y)])[0], size, fill, edge, width)

        # The horns kick back when something comes out, and the levers move with them.
        kick = [0.0, 0.0]
        if r.attack_time is not None:
            s = r.attack
            power = (r.attack_time / s.windup_time if r.attack_phase == "windup"
                     else max(0, 1 - 6 * (r.attack_time - s.windup_time)))
            for k in (0, 1) if s is r.spec.heavy else (r.hand,):
                kick[k] = 6 * power
        elif r.charge:
            kick = [4 * r.charge, 4 * r.charge]
        elif r.special == "gulp":
            kick[1] = 6 * min(1, r.special_time / r.spec.special.ready_time)
        elif r.special == "spray":
            kick[1] = 3 + 2 * math.sin(self.clock * 41) + 1.5 * math.sin(self.clock * 97)
        pull = max(kick) / 6 * (1 if r.hand else -1)
        share = r.health / r.spec.health
        cracks = 0 if share > 0.6 else 1 if share > 0.4 else 2 if share > 0.2 else 3
        self.draw_jets(r, body, lean)
        # Body: a bell with ribs and a hem.
        self.poly(body([(-11, -44), (11, -44), (12, -30), (18, -19), (-18, -19), (-12, -30)]), color, VIO_DARK)
        self.poly(body([(-11, -44), (-5, -44), (-6, -30), (-9, -19), (-18, -19), (-12, -30)]), VIO_MID, "")
        for y, w in ((-38, 9.5), (-33.5, 9.8), (-29, 10.5)):
            self.line(body([(-w, y), (w, y)]), VIO_DARK, 1.5)
        self.poly(body([(-18, -20.5), (18, -20.5), (19.5, -15.5), (-19.5, -15.5)]), VIO_MID, VIO_DARK, 1.5)
        # Two horns.
        def horn(y0, tilt, long, kick, fill):
            c, s = math.cos(tilt), math.sin(tilt)
            def turned(points):
                return body([(13 - kick + x * c - y * s, y0 + x * s + y * c) for x, y in points])
            self.poly(turned([(0, -2), (long * 0.5, -2.8), (long * 0.8, -4.6), (long, -7.5), (long, 7.5), (long * 0.8, 4.6), (long * 0.5, 2.8), (0, 2)]), fill, DARK, 1.6)
            self.line(turned([(long * 0.45, -2.6), (long * 0.45, 2.6)]), DARK, 1.4)
            self.poly(turned(self.oval(long, 0, 2.7, 7.8)), VIO_MID, VIO_DARK, 1.5)
            return 13 - kick + long * c, y0 + long * s
        ends = [horn(-45.5, 0.17, 41, kick[1], METAL_DARK), horn(-49, -0.17, 38, kick[0], METAL)]
        # Aquarium, with corners like cut glass.
        dome = [(-13, -54), (-23, -61), (-27, -71), (-25, -82), (-17, -91), (-5, -95), (7, -95), (18, -91), (25.5, -82), (27, -71), (23, -61), (13, -54)]
        self.poly(body(dome), TANK, VIO_DARK)
        self.poly(body([(-13, -55), (-22.4, -61.3), (-24.5, -66), (24.5, -66), (22.4, -61.3), (13, -55)]), TANK_LOW, "")
        for k in range(3):
            up = (self.clock * 0.3 + k / 3) % 1
            dot((8, 19, 13)[k], -70 - 17 * up, (1.6, 1.3, 1.1)[k], "", VIO_LIGHT, 1)
        # Weed behind the seat.
        for x, foot, high in ((-20.5, -63.5, 9), (-17, -60, 15)):
            self.line(body(self.curve([(x + 1.5 * math.sin(q * 1.6 + self.clock * 2 + x), foot - high * q / 3) for q in range(4)], 5)), VIO_MID, 2.2)
        # Seat on a post.
        self.line(body([(-5.5, -54), (-5.5, -58)]), STEEL, 4)
        self.poly(body([(-14.5, -73), (-11.5, -73), (-11, -61), (4.5, -61), (4.5, -57.5), (-14, -57.5)]), VIO_MID, VIO_DARK, 1.5)
        # Two levers with a ball on top, fixed at the front of the tank.
        knobs = ((16 + 2 * pull, -72), (13 - 2 * pull, -66.5))
        for knob, foot in zip(knobs, ((22, -62), (18, -57.5))):
            (x1, y1), (x2, y2) = foot, knob
            self.poly(body([(x1 - 1.6, y1), (x2 - 1.6, y2), (x2 + 1.6, y2), (x1 + 1.6, y1)]), METAL, VIO_DARK, 1.2)
        # The squid: a big round head on a bunch of tentacles. Two of them hold the levers.
        # One line runs through all that hang down, and one through the two at the levers.
        s = 0.8 * math.sin(self.clock * 3)
        skin = color if color != COLORS[6] else SKIN
        legs = (self.curve([(-10.5 + s, -58.5), (-8, -60), (-9.5, -63.5), (-7, -68)], 4)
                + self.curve([(-4, -68), (-4.5, -63), (-2.5, -59.5), (-4.5 + s, -57)], 4)
                + self.curve([(-4.5 + s, -57), (-2.5, -59.5), (-4.5, -63), (-4, -68)], 4)
                + self.curve([(-1, -68), (1.5, -63.5), (1, -60), (4 + s, -57.5)], 4))
        arms = (self.curve([knobs[0], (15.5, -66), (11.5, -62 + s * 0.5), (6, -63.5), (1, -69)], 4)
                + self.curve([(0, -68), (4.5, -61.5), (9.5, -60.5 - s * 0.5), knobs[1]], 4))
        for way in (legs, arms):
            way = body(way)
            self.line(way, VIO_DARK, 4.6)
            self.line(way, skin, 2.6)
        for knob in knobs:
            dot(*knob, 2.6, "#FAC775", VIO_DARK, 1.4)
        self.poly(body(self.curve([(-7.5, -66), (-9, -70), (-13, -75), (-13.2, -82), (-9, -88), (-2.5, -90), (4, -88), (8.2, -82), (8, -75), (4, -70), (2.5, -66), (-2.5, -65)], 5, True)), skin, VIO_DARK, 1.8)
        dot(2.4, -77.5, 3.0, "#FFFFFF", VIO_DARK, 1.8)
        self.line(body([(-1.4, -82), (5.6, -80.6)]), VIO_DARK, 1.8)
        # Glass in front of him.
        self.line(body([(-22.5, -73), (-21, -81), (-15, -87.5)]), VIO_LIGHT, 2.5)
        for crack in ([(-26, -77), (-19, -79), (-17.5, -72), (-13, -69)], [(-19, -79), (-14.5, -86)], [(26, -78), (19, -80), (17, -73), (11, -72)])[:cracks]:
            self.line(body(crack), "#FFFFFF", 1.5)
        # Collar.
        self.poly(body([(-15, -55), (15, -55), (16.5, -51), (15, -43), (-15, -43), (-16.5, -51)]), color, VIO_DARK)
        self.line(body([(-11, -46.5), (11, -46.5)]), VIO_DARK, 1.5)
        for x in (-11, 0, 11):
            dot(x, -50.5, 1.5, METAL, VIO_DARK, 1)
        if cracks and r.stone == 0:
            self.draw_leak(r, body, cracks)
        if r.charge:                          # the bubble grows in front of the horns
            x, y = body([(ends[1][0] + 5 + 12 * r.charge, -47)])[0]
            self.draw_bubble(x, y, 5 + 17 * r.charge)
        if r.special == "gulp":
            x, y = ends[0]
            dot(x + 5, y, 3 + 8 * min(1, r.special_time / r.spec.special.ready_time), INK, VIO_MID, 1.8)
        if surf:
            self.draw_wave(r.x, r.y, r.roll_way, surf, 1 + 0.75 * r.wave, r.on_ground, r.vy)
        elif r.surge is not None:             # the water piles up in front of him
            self.draw_wave(r.x, r.y, r.facing, 0.35 + 0.45 * r.surge, 0.8 + 0.7 * r.surge,
                           r.on_ground, r.vy)
        if r.tank < 1 and not helpless:       # what is left in the tank
            x, y = r.x - r.facing * 40, r.y - 78
            self.rect(x - 3, y, x + 3, y + 48, DARK)
            self.rect(x - 3, y + 48 * (1 - r.tank), x + 3, y + 48, WATER)

    def draw_jets(self, r, body, lean):
        """Three flat jets out of the nozzle. They get long when they push him up."""
        if r.stun > 0 or r.down_timer > 0 or r.roll and not r.on_ground:
            return
        high = 30 if r.jets_on else 6         # how far it reaches below him in the air
        back = 22 * lean
        if r.on_ground:
            for x, wide, fill in ((-9, 5, WATER_MID), (9, 5, WATER_MID), (0, 6, WATER)):
                s = 1.6 * math.sin(self.clock * 13 + x)
                foot = x * 1.35 - back
                top, low = body([(x - wide, -17), (x + wide, -17)]), body([(foot + wide + 2 + s, -1), (foot + s, 0), (foot - wide - 2 + s, -1)])
                low = [(px, min(py, r.y)) for px, py in low]      # stays on the ground while he bobs
                self.poly(top + low, fill, WATER_DARK, 1.6)
                if fill == WATER:
                    self.line(body([(x, -12), (foot + s, -5)]), FOAM, 1.6)
        else:
            # In the air every jet runs out into a wavy tip of its own length.
            for k, (x, wide, fill) in enumerate(((-9.5, 5.5, WATER_MID), (9.5, 5.5, WATER_MID), (0, 6.5, WATER))):
                long = (17 + high) * (0.74, 0.66, 1.0)[k] * (1 + 0.16 * math.sin(self.clock * (23 + 5 * k) + k))
                left, right = [], []
                for q in range(5):
                    share = q / 5
                    sway = 3.2 * share * math.sin(self.clock * 19 - q * 1.5 + k * 2)
                    mid = x * (1 + 0.35 * share) - back * share * share + sway
                    half = wide * (1 + 0.25 * math.sin(math.pi * share) - 0.7 * share * share)
                    left.append((mid - half, -17 + long * share))
                    right.append((mid + half, -17 + long * share))
                tip = (x * 1.35 - back + 4 * math.sin(self.clock * 19 - 7 + k * 2), -17 + long)
                self.poly(body(left + [tip] + right[::-1]), fill, WATER_DARK, 1.6)
                self.line(body([(x, -12), (x * 1.1 - back * 0.3, -17 + long * 0.55)]), FOAM, 1.6)
            for k in range(6):                # and drops fall out of the tips
                out = (self.clock * 2.2 + k * 0.39) % 1
                x, y = body([((k - 2.5) * 5 * (1 + 0.5 * out) - back * (1 + 0.4 * out), high - 6 + 26 * out)])[0]
                self.circle(x, y, 3.2 * (1 - out) + 0.7, (WATER, FOAM, WATER_MID)[k % 3])
            return
        for k in range(4):
            out = (self.clock * 1.5 + k / 4) % 1
            side = 1 if k % 2 else -1
            x, y = body([(side * (18 + 13 * out) - back * 0.7, -3 - 8 * math.sin(math.pi * out))])[0]
            self.circle(x, y, 1.9 - out, FOAM)

    def draw_wave(self, x, y, way, power, size, on_ground, vy=0.0):
        """The wave he surfs on: it curls over in front of him."""
        if not on_ground:                     # in the air it is a long tongue of water under him
            top = [(-88, 5), (-60, -3), (-30, -9), (0, -14), (26, -24), (42, -38), (54, -40), (60, -30)]
            low = [(51, -29), (46, -16), (34, -3), (10, 6), (-18, 8), (-50, 10)]
            slope = max(-0.5, min(0.5, -vy / 700))      # it points up while he rises
            def bent(points, wild):
                return [(x + way * px * (0.6 + 0.4 * power) * (0.6 + 0.4 * size), y + py * power * size - px * slope * power + wild * math.sin(self.clock * 22 + px * 0.09))
                        for px, py in points]
            self.poly(self.curve(bent(top, 2) + bent(low, 3), 3, True), WATER_MID, WATER_DARK, 2)
            self.poly(self.curve(bent([(-62, 3), (-28, -3), (6, -7), (32, -20), (36, -10), (12, 1), (-24, 5)], 2), 3, True), WATER, "")
            self.line(self.curve(bent(top[1:], 2), 3), FOAM, 3)
            for k in range(9):
                out = (self.clock * 3 + k * 0.37) % 1
                self.circle(x - way * (24 + 8 * k + 34 * out) * power, y + 4 + 5 * math.sin(k * 2.3) + 22 * out * out,
                            3.6 * (1 - out) + 0.8, (FOAM, WATER, WATER_MID)[k % 3])
            return
        points = [(-62, 0), (-40, -7), (-12, -13), (14, -22), (30, -38), (44, -44), (56, -38), (58, -29),
                  (50, -32), (43, -27), (42, -14), (50, 0)]
        shape = [(x + way * px * (0.6 + 0.4 * power) * (0.6 + 0.4 * size), y + py * power * size + (1.5 if py else 0) * math.sin(self.clock * 20 + px))
                 for px, py in points]
        self.poly(shape, WATER_MID, WATER_DARK, 2)
        inner = [(x + way * px * (0.6 + 0.4 * power) * (0.6 + 0.4 * size), y + py * power * size)
                 for px, py in ((-36, -2), (-8, -7), (16, -14), (31, -26), (42, -33), (37, -20), (38, -2))]
        self.poly(inner, WATER, "")
        self.line(shape[1:8], FOAM, 3)
        for k in range(6):
            out = (self.clock * 3 + k / 6) % 1
            self.circle(x - way * (30 + 50 * out), y - (6 + 5 * k) * power * math.sin(math.pi * out), 3.2 - 2 * out, FOAM)

    def draw_bubble(self, x, y, size):
        self.circle(x, y, size, "", WATER_DARK, 5)
        self.circle(x, y, size, "", WATER, 2.6)
        self.line(self.oval(x, y, size * 0.76, size * 0.76, 5, 190, 255), FOAM, max(1.5, size * 0.09))
        self.circle(x + size * 0.45, y + size * 0.45, max(1, size * 0.07), FOAM)

    def draw_glue(self, r):
        """Ink sticks to his feet and pulls threads out of the ground."""
        left = min(1, r.glue / 0.4)
        x, y = r.x, r.y
        if r.on_ground:
            self.poly(self.oval(x, y, 38 * left, 6 * left), INK, VIO_MID, 1.5)
        half = r.spec.width / 2
        top, foot = y - 20 * left, y if r.on_ground else y + 2
        wide = half + (13 if r.on_ground else 2)
        self.poly([(x - half * 0.7, top + 3), (x - half * 0.3, top - 5), (x + half * 0.1, top + 2), (x + half * 0.6, top - 3),
                   (x + half * 0.9, y - 9 * left), (x + wide, foot), (x - wide, foot), (x - half, y - 8 * left)], INK, VIO_MID, 1.8)
        for k in range(4):                    # it drips in the air
            if not r.on_ground:
                px, fall = x + (k - 1.5) * half * 0.6, (self.clock * 1.6 + k * 0.37) % 1
                self.line([(px, y), (px, y + 5 + 11 * fall)], VIO_MID, 7 * left)
                self.line([(px, y), (px, y + 5 + 11 * fall)], INK, 4.5 * left)
        for k in range(3):                    # and some spots on his body
            px, py = r.place([((-9, 8, -1)[k], (-52, -40, -28)[k] * r.height / 88)])[0]
            self.circle(px, py, (6, 5, 7)[k] * left, INK, VIO_MID, 1.2)

    def draw_water_shot(self, b):
        """A blast of water, a bubble or a blob of ink."""
        if b.attack is b.owner.spec.water.loose:     # the wave without him
            feet = b.y + b.half
            solid = feet >= FLOOR - 1 or any(left < b.x < right and abs(feet - top) < 2 for left, right, top in PLATFORMS)
            self.draw_wave(b.x - 24 * b.way[0], feet, 1 if b.way[0] > 0 else -1, min(1, 0.25 + b.left / 110),
                           1 + 0.75 * b.charge, solid)
            return
        if b.bubble:
            self.draw_bubble(b.x, b.y, b.half)
            return
        if b.attack is b.owner.spec.special.shot:
            return                                   # see draw_ink
        at = self.turned(b.x, b.y, math.degrees(math.atan2(b.way[1], b.way[0])))
        size, long = b.half, min(46, b.attack.reach - b.left + 8)
        self.poly(at([(size, 0), (size * 0.3, -size), (-long * 0.5, -size * 0.7), (-long, 0),
                      (-long * 0.5, size * 0.7), (size * 0.3, size)]), WATER, WATER_DARK, 1.8)
        self.line(at([(-long * 0.55, -size * 0.1), (0, -size * 0.3)]), FOAM, 2.4)
        for k in (1, 2):
            self.circle(*at([(-long - 7 * k, 3 * math.sin(self.clock * 25 + 2 * k))])[0], 3.4 - k, WATER)

    def draw_ink(self):
        """It splashes like water out of a loose hose: thin at the horn, wide and torn at the front."""
        for r in self.arena.robots:
            if r.spec.water is None:
                continue
            drops = [(b.x, b.y, b.half) for b in self.arena.bullets
                     if b.owner is r and b.attack is r.spec.special.shot]
            if not drops:
                continue
            if r.special == "spray":                 # it still comes out of the horn
                drops.append((*r.place([(50, -40)])[0], 6))
            spots, parts = [], [[]]
            for k, (x, y, half) in enumerate(drops):
                far = min(1, (half - 6) / r.spec.special.shot.bullet_growth)        # 0 at the horn, 1 at the end of its way
                x2, y2, _ = drops[k + 1] if k + 1 < len(drops) else drops[k - 1]
                long = math.dist((x, y), (x2, y2)) or 1.0
                side = 1 if k + 1 < len(drops) else -1
                across = side * (y - y2) / long, side * (x2 - x) / long
                if parts[-1] and math.dist(parts[-1][-1][:2], (x, y)) > 75:
                    parts.append([])                 # a hit tore a hole into it
                parts[-1].append((x, y, far, across))
                for q in range(1 + round(3 * far)):  # loose drops all around, more at the front
                    a = x * 0.017 + y * 0.029 + k * 1.9 + q * 2.4
                    out = (5 + 34 * far) * (0.5 + abs(math.sin(a * 1.7 + q)))
                    spots.append((x + out * math.cos(a), y + out * math.sin(a) + 6 * far,
                                  1.0 + (1.2 + 4.2 * far) * abs(math.sin(a * 2.3 + q * 1.3))))
            # Four threads of ink. They lie together at the horn and spread out on their way.
            threads = []
            for part in parts:
                for j in (-1.5, -0.5, 0.5, 1.5):
                    way = []
                    for x, y, far, (ax, ay) in part:
                        out = j * (1.5 + 15 * far) + 9 * far * math.sin(x * 0.045 + j * 2.6)
                        way.append((x + out * ax, y + out * ay))
                    if len(way) == 1:
                        spots.append((*way[0], 5.0))
                        continue
                    # Few long lines instead of many short ones, or the game stutters.
                    line, wide = [], 0
                    for k, (x, y) in enumerate(self.curve(way, 2)):
                        far = part[min(len(part) - 1, k // 2)][2]
                        torn = far > 0.3 and math.sin(x * 0.075 + j * 4.1) < 2.6 * far - 1.6
                        if not torn:
                            line.append((x, y))
                            wide = max(wide, 4.5 + 4 * far)
                        if (torn or len(line) > 9) and line:
                            if len(line) > 1:
                                threads.append((line, wide))
                            line, wide = [] if torn else line[-1:], 0
                    if len(line) > 1:
                        threads.append((line, wide))
            for more, paint in ((3, VIO_MID), (0, INK)):
                for line, wide in threads:
                    self.line(line, paint, wide + more)
            for x, y, size in spots:
                self.circle(x, y, size + 0.7, INK, VIO_MID, 1.4)

    def draw_twister(self, r, front):
        """The knight as a drill: bright threads wind around him in a cone that ends at the tip of
        his lance, wherever it points, and the wind pulls everything towards him."""
        if r.special not in ("tip", "plunge") or not r.spec.wheel:
            return
        w = r.spec.wheel
        flies = r.special == "plunge"
        grown = 1.0 if flies else min(1, r.special_time / 0.2)
        front_end, long = 96, 190 if flies else 150
        for k in range(3):
            points = []
            for q in range(37):
                s = q / 36                           # 0 at the tip, 1 behind him
                a = 2 * math.pi * (1.5 * s + k / 3) - self.clock * 34
                near = math.cos(a) > 0
                if near == front:
                    wide = (2 + 38 * s ** 0.8) * grown
                    points.append((front_end - long * s, -38 + wide * math.sin(a)))
                if (near != front or q == 36) and points:
                    if len(points) > 1:
                        self.line(r.place(points), ("#FFFFFF", GOLD_LIGHT, COLORS[5])[k] if front else "#6E6440",
                                  4.2 if front else 1.8)
                    points = []
        if not front:
            return
        if flies:                                    # sparks fly off the tip
            for k in range(6):
                out = (self.clock * 6 + k / 6) % 1
                y = (1 if k % 2 else -1) * (6 + 42 * out)
                x = front_end - 8 - 60 * out
                self.line(r.place([(x, -38 + y), (x - 16, -38 + y * 1.25)]), HOT, 3 * (1 - out) + 0.4)
        x0, y0 = r.x, r.middle()[1]
        for k in range(12):                          # air rushes in from both sides
            near = (self.clock * 2.1 + k * 0.37) % 1
            side = 1 if k % 2 else -1
            x = x0 + side * (50 + (w.twist_reach - 50) * (1 - near) ** 1.3)
            y = y0 - 75 + 27 * (k % 6)
            if 4 < x < WIDTH - 4 and 4 < y < FLOOR - 4:
                self.line([(x, y), (x + side * 34 * grown * (1 - 0.6 * near), y)], ("#D5DAE2", GOLD_LIGHT)[k % 2],
                          2.4 * min(1, 4 * near, 4 * (1 - near)) + 0.2)

    def draw_breath(self, r):
        """How fast the wheel spins, or how much speed is left. Red: he will soon fall off."""
        w = r.spec.wheel
        share = r.rev or min(1, r.ride / w.speed)
        color = "#FAC775" if r.rev else GOLD_LIGHT
        if r.rev == 1 and int(self.clock * 12) % 2:
            color = "#FFFFFF"
        if r.track and r.ride < w.stick_speed * 1.25:
            color = ALARM
        y = -106 if r.track else 14            # over his head while he is on a wall
        self.line(r.place([(-28, y), (28, y)]), DARK, 7)
        if share > 0.03:
            self.line(r.place([(-27, y), (-27 + 54 * share, y)]), color, 4)

    def draw_ride(self, r):
        """Smoke and sparks behind the wheel, and speed lines during a ride."""
        fast = r.rev or min(1, r.ride / r.spec.wheel.speed)
        if r.rev or r.on_ground or r.track:
            for k in range(9, -1, -1):         # smoke that drifts off the wheel
                old = (k + self.clock * 14 % 1) / 10
                wave = math.sin((int(self.clock * 14) - k) * 2.4)
                long = 60 if r.rev else 105
                x, y = r.place([(-14 - long * old, -6 - 30 * old * (1 if r.rev else 0.4) + 3 * wave)])[0]
                self.circle(x, y, (3 + 13 * old) * (0.35 + 0.65 * fast),
                            self.blend("#D5DAE2", "#363E4B", old ** 0.7), "", 0)
            for k in range(7):
                a = math.radians(184 + 9 * k + 5 * math.sin(self.clock * 40 + k))
                long = (16 + 16 * fast) * (0.6 + 0.4 * math.sin(self.clock * 55 + 2.3 * k))
                self.line(r.place([(-5 + q * math.cos(a), -2 + q * math.sin(a)) for q in (9, 10 + long)]),
                          ("#FFB238", "#FFE3A8")[k % 2], 2)
        if r.ride > 500:
            for k, y in enumerate((-86, -62, -40, -22)):
                x = -30 - 9 * (k % 2)
                self.line(r.place([(x, y), (x - 75 * fast - 12 * math.sin(self.clock * 40 + k), y)]),
                          GOLD_LIGHT, 2.4)

    def draw_poison(self, cloud, front):
        """Puffs that turn slowly around the middle. Most are behind the robots, a few small
        ones in front, so one can still see who is inside."""
        s = cloud.spec
        old = s.stay_time - cloud.left
        size = min(1, old / 0.25) * min(1, cloud.left / 0.5)
        for k in range(5 if front else 15):
            a = k * 2.4 + self.clock * (0.5 if k % 2 else -0.4)
            out = max(0.0, min(1.0, old / 0.45 - 0.03 * k))       # they roll out one after the other
            far = s.reach * ((k + 1) / (5 if front else 15)) ** 0.5 * (1 - (1 - out) ** 3)
            wave = 1 + 0.15 * math.sin(self.clock * 2.5 + k)
            x, y = cloud.x + far * math.cos(a), cloud.y + far * math.sin(a) * 0.8
            if front:
                rise = (self.clock * 0.6 + k / 5) % 1      # bubbles that rise and burst
                self.circle(x, min(y, FLOOR - 5) - 40 * rise, 5 * (1 - rise) * size + 0.5, "",
                            NINJA_LIGHT, 1.8)
            else:
                puff = (40 - 1.1 * k) * wave * size
                self.circle(x, min(y, FLOOR - puff), puff,
                            self.blend("#8FD94A", ("#2C5A26", "#356B2A", "#28502A")[k % 3], min(1, old / 0.6)))
                if k % 3 == 1:                             # lighter wisps that curl inside
                    a = self.clock * 1.6 + k
                    self.line([(x + puff * (0.25 + 0.06 * q) * math.cos(a + 0.45 * q),
                                min(y, FLOOR - puff) + puff * (0.25 + 0.06 * q) * math.sin(a + 0.45 * q))
                               for q in range(8)], "#5C9C3A", 2.4 * size + 0.3)

    def draw_twirl(self, r, power, front):
        """Ribbons of wind that wind around the ring bot during a pirouette. They
        tip over together with her."""
        turn = self.twirled(r)
        for k, (up, wide) in enumerate(((20, 30), (46, 36), (70, 28))):
            for q in range(12):
                a = turn - q * 0.22 + k * 2.1
                if (math.sin(a) > 0) != front:
                    continue
                self.line(r.place([(wide * math.cos(v), -up + wide * 0.28 * math.sin(v))
                                   for v in (a, a - 0.22)]),
                          ("#FFFFFF", PINK_LIGHT, COLORS[3])[k], max(1, (4 - q * 0.25) * power))
        if front:                  # lines behind her show the way
            for k, x in enumerate((-20, 0, 20)):
                start = 10 + 6 * (k % 2)
                ends = start, start + 60 * power
                if r.roll_down and not r.roll_way:   # she goes down, feet first
                    ends = [-r.spec.height - y for y in ends]
                self.line(r.place([(x, y) for y in ends]), ("#FFFFFF", COLORS[3])[k % 2], 2.5)

    def draw_tornado(self, r, front):
        """The updraft of the ring bot: rings climb up a funnel around both robots.
        One half of each ring is behind them, the other half in front."""
        s = r.spec.special
        if not isinstance(s, Updraft):
            return
        fade = 0.0
        if r.special == "crouch":            # it starts to spin at her feet
            grown = min(1, r.special_time / s.ready_time)
            top, wide = r.y - 34 * grown, 16 + 44 * grown
        elif r.special == "rise":
            top, wide = r.y - 104, 60 + 1.1 * abs(r.hook_x - r.x)
        else:                                # afterwards it opens up and disappears
            over = s.cooldown - r.special_wait - s.ready_time - s.rise_time
            fade = over / 0.4
            if r.stun > 0 or not 0 <= fade < 1:
                return
            top, wide = r.y - 104 - 30 * fade, 92 + 45 * fade
        tall = r.hook_y - top
        count = max(3, int(tall / 27))
        for k in range(count):
            # Each ring climbs from the ground to the top and gets wider.
            up = (k / count + self.clock * 0.9) % 1
            if up < fade:                    # it ends at the bottom first
                continue
            size = 7 + (wide - 7) * up ** 0.75
            x = r.hook_x + 7 * math.sin(self.clock * 7 + up * 6) * (1 - 0.5 * up)
            y = r.hook_y - tall * up
            turn = self.clock * 11 + k * 2.1
            half = 0 if front else math.pi
            self.line([(x + size * math.cos(half + q * math.pi / 10),
                        y + size * 0.24 * math.sin(half + q * math.pi / 10))
                       for q in range(11)],
                      (PINK_LIGHT, COLORS[3], PINK_MID)[k % 3], (4 if front else 2.5) * (1 - fade))
            # A bright streak runs around the ring, so one sees it spin.
            if (math.sin(turn) > 0) == front:
                self.line([(x + size * math.cos(turn + q), y + size * 0.24 * math.sin(turn + q))
                           for q in (-0.3, 0, 0.3)], "#FFFFFF", 4 * (1 - fade))
        if front and r.special:              # dust flies away at the bottom
            for k in range(6):
                way = (self.clock * 3 + k / 6) % 1
                side = 1 if k % 2 else -1
                self.circle(r.hook_x + side * (10 + 46 * way), r.hook_y - 3 - 12 * way,
                            3.5 * (1 - way) + 0.5, PINK_LIGHT, "", 0)

    def draw_steam(self, r):
        """The hammer bot builds up steam and storms forward. It hisses up out of his back
        first, then stays behind as clouds. Every heavy step throws up dust."""
        way, fast = r.roll_way, min(1, abs(r.vx) / r.spec.roll.speed)
        ready = r.roll / r.spec.roll.windup_time
        gap = 0.045
        first = int(self.clock / gap)
        for k in range(12, -1, -1):                  # the oldest cloud first
            age = self.clock - (first - k) * gap
            old = age / 0.6
            if old >= 1 or ready < 1 and age > r.roll:
                continue
            wave = math.sin((first - k) * 2.4)       # every cloud is a bit different
            x = r.x - way * (42 + age * (50 + abs(r.vx) * 0.8)) + 6 * wave
            rise = 0 if r.on_ground else max(-160, min(160, r.vy * age))    # he was there
            y = r.y - rise - (50 if (first - k) % 2 else 66) - (95 - 50 * fast) * old + 6 * wave
            size = (6 + 16 * old + 3 * wave) * (0.45 + 0.25 * ready + 0.3 * fast)
            self.circle(x, y, size, self.blend("#F4F7FB", "#3A414D", old ** 0.8), "", 0)
        for y, long in ((-56, 34), (-42, 26)):       # two sharp jets right at his back
            x = r.x - way * 41
            tip = x - way * long * (0.3 * ready + fast) * (0.85 + 0.15 * math.sin(self.clock * 50 + y))
            self.poly([(x, r.y + y - 3), (tip, r.y + y - 10), (tip, r.y + y + 3), (x, r.y + y + 3)],
                      "#FFFFFF", "")
        since = self.stomp() / 0.22
        if r.on_ground and since < 1:                # dust where the foot came down
            for k in range(6):
                side = (k - 2.5) / 2.5
                self.circle(r.x + way * 14 - r.vx * self.stomp() + side * (14 + 30 * since),
                            r.y - 3 - 13 * since * (1.2 - abs(side)),
                            (8.5 - 2.5 * abs(side)) * (1 - since) * (0.6 + 0.4 * fast), STONE, "", 0)
        if fast > 0.6:                               # speed lines at full steam
            for k, y in enumerate((-82, -24, -8)):
                x = r.x - way * (44 + 9 * k)
                self.line([(x, r.y + y), (x - way * (70 * fast + 12 * math.sin(self.clock * 40 + k)),
                                          r.y + y)], BLUE_LIGHT, 2.5)

    def draw_lift(self, r):
        """Steam that his jets blow down while he flies. The clouds spread and stay behind."""
        gap, s = 0.05, r.spec.fly
        first = int(self.clock / gap)
        for k in range(9, -1, -1):                   # the oldest cloud first
            age = self.clock - (first - k) * gap
            old = age / 0.45
            if old >= 1 or age > r.spec.roll.steam_time - r.fly:
                continue
            for side in (-1, 1):
                wave = math.sin((first - k) * 2.4 + side)
                self.circle(r.x + side * (18 + 26 * old) - r.vx * age + 4 * wave,
                            r.y + 18 + (s.speed + 60) * age, 5 + 13 * old + 2 * wave,
                            self.blend("#F4F7FB", "#3A414D", old ** 0.7), "", 0)

    def draw_air_roll(self, r):
        """Wind lines behind the gun bot while he rolls through the air."""
        x, y = r.middle()
        done = 1 - r.roll / r.spec.roll.roll_time
        power = math.sin(math.pi * min(1, 0.15 + done * 0.85))
        way = r.roll_way
        for k, (dy, start, long) in enumerate(((-34, 16, 46), (-17, 34, 70), (0, 38, 92),
                                               (17, 34, 64), (34, 16, 50))):
            wave = 0.75 + 0.25 * math.sin(self.clock * 30 + k * 2)
            x1 = x - way * start
            self.line([(x1, y + dy), (x1 - way * long * power * wave, y + dy)],
                      ("#FFFFFF", RED_LIGHT)[k % 2], 2.5)
        # Two curved streaks turn with him, and a cushion of air carries him.
        for half in (0, math.pi):
            a = self.rolled(r) * r.facing + half
            self.line([(x + 47 * math.cos(a - way * q / 8), y + 47 * math.sin(a - way * q / 8))
                       for q in range(9)], RED_LIGHT, 3)
        for k in range(3):
            wide = (24 - 7 * k) * power
            shift = -way * 6 * k
            self.line([(x + shift - wide, y + 52 + 6 * k), (x + shift + wide, y + 52 + 6 * k)],
                      ("#FFFFFF", RED_LIGHT, RED_MID)[k], 2.5)

    def draw_rings(self, b):
        """A beam with three rings. Each one is as big as the beam is wide there."""
        s = b.attack
        gone = s.reach - b.left
        at = self.turned(b.x, b.y, math.degrees(math.atan2(b.way[1], b.way[0])))

        def half(way):
            return s.bullet_size + s.bullet_growth * way / s.reach
        tail = min(gone, 60)
        a, z = half(gone - tail) * 0.45, half(gone) * 0.45
        self.poly(at([(-tail, -a), (0, -z), (0, z), (-tail, a)]), PINK_MID, "")
        front = "#FF8C28" if b.charge == 1 else "#FFFFFF"
        for k, outline in ((2, COLORS[3]), (1, DAMAGE_COLORS[3]), (0, front)):
            back = 22 * k
            if back > gone:
                continue
            size = half(gone - back)
            self.poly(at([(-back + size * 0.42 * math.cos(q * math.pi / 10),
                           size * math.sin(q * math.pi / 10)) for q in range(20)]),
                      "", outline, 4 - 0.6 * k)

    def draw_bullet(self, b):
        if b.owner.spec is SQUID:
            self.draw_water_shot(b)
            return
        if isinstance(b.owner.spec.special, Thorns):
            self.draw_magic_ball(b)
            return
        if b.attack.bullet_growth:
            self.draw_rings(b)
            return
        half = b.attack.bullet_size
        long = 10 + 2 * half
        at = self.turned(b.x, b.y, math.degrees(math.atan2(b.way[1], b.way[0])))
        self.line(at([(-2.6 * long, 0), (-long, 0)]), RED_MID, half)
        drop = [(4, 0), (-2, -half), (-long + 4, -half * 0.8), (-long - 4, 0),
                (-long + 4, half * 0.8), (-2, half)]
        self.poly(at(drop), "#FF8C28" if b.charge == 1 else DAMAGE_COLORS[2], "")
        self.poly(at([(x * 0.7 - 2, y * 0.5) for x, y in drop]), "#FFFFFF", "")


if __name__ == "__main__":
    window = tk.Tk()
    game = Game(window)
    if "--watch" in sys.argv:
        game.watch_or_play()
    else:
        game.challenge(0)
    game.tick()
    window.mainloop()
