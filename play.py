"""Play Robo Arena. Start it with: python play.py
Press 1, 2, 3 or 4 to fight the hammer, blade, gun or ring bot, and C to change your
own robot. Press the same number again and the enemy stands still, so you can practice.
Press B to let both robots fight by themselves, and B again to take over.
Run watch.bat to see both trained robots fight.
"""
import math
import sys
import time
import tkinter as tk

from arena import (Action, Arena, CHARGE_WINDUP, DT, DUCK_HEIGHT, FLOOR, PLATFORMS, ROBOTS, SPIKE_WIDTH,
                   Updraft, WIDTH)

# Change the keys here. Names are tkinter key names in lower case.
# The right hand moves on the arrows, the left hand fights.
KEYS = dict(left="left", right="right", jump="up", down="down", stab="d", heavy="s",
            block="a", special="space", spin_left="q", spin_right="e")
DOUBLE_TAP = 0.3       # seconds between two presses that count as a double press
DASH_WAIT = 0.45       # seconds a double press waits until the robot is free
HELP = ["Arrows move, jump, duck   D stab/shoot   S heavy (hold)   A block   Space special   Q/E spin",
        "Fight 1 Hammer 2 Blade 3 Gun 4 Ring   C your robot   B bots only   Enter restart   Esc quit"]
# One entry per robot, in the order of ROBOTS.
COLORS = ["#4A86BF", "#27A35A", "#CF4540", "#FFC2E2"]
BLUE_DARK, BLUE_MID, BLUE_LIGHT = "#14293F", "#315F8C", "#9CC3E6"
GREEN_DARK, GREEN_MID, GREEN_LIGHT = "#0B3D24", "#1B7A43", "#7FD8A0"
RED_DARK, RED_MID, RED_LIGHT = "#451010", "#96302C", "#F5A199"
PINK_DARK, PINK_MID, PINK_LIGHT = "#4A1238", "#E07DB4", "#FFF0F8"
SHIELD = "#DCE8F5"
STONE = "#A3A7AD"
DAMAGE_COLORS = ["#6DB8FF", "#4FE38C", "#FF7F76", "#FFB0DA"]    # damage dealt by this robot
BLOCKED_COLORS = ["#86A9CC", "#7DB598", "#C79A97", "#C9A3BA"]   # the same colors, but greyish
SPIKED, SPECIAL = "#EF9F27", "#FFD166"
SIGN_TIME = 0.9            # seconds a damage number stays

MARGIN, TOP = 20, 90
VIEW_W, VIEW_H = WIDTH + 2 * MARGIN, TOP + FLOOR + 90
DARK, STEEL, LIGHT = "#15181E", "#7B8596", "#E3E7ED"
ALARM = "#F0352B"
HOT, HOT_MID, HOT_EDGE = "#F2A03D", "#C4581C", "#FFE3A8"     # glowing metal


class Game:
    result_hint = "Press Enter for a rematch"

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

        # Shrink to fit small screens.
        self.scale = min(1, (root.winfo_screenwidth() - 40) / VIEW_W,
                         (root.winfo_screenheight() - 120) / VIEW_H)
        self.canvas = tk.Canvas(root, width=int(VIEW_W * self.scale),
                                height=int(VIEW_H * self.scale),
                                bg="#1B1F27", highlightthickness=0)
        self.canvas.pack()
        root.title("Robo Arena")
        root.resizable(False, False)
        root.bind("<KeyPress>", self.key_down)
        root.bind("<KeyRelease>", lambda e: self.keys.discard(e.keysym.lower()))
        root.bind("<FocusOut>", lambda e: self.keys.clear())
        self.draw_background()
        self.canvas.scan_mark(0, 0)

    # ---- keyboard and game loop ----

    def key_down(self, event):
        key = event.keysym.lower()
        if key == "escape":
            self.root.destroy()
        elif key == "return":
            self.restart()
        elif key not in self.keys:
            if key in ("1", "2", "3", "4"):
                self.challenge(int(key) - 1)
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
        """You fight this robot. Choosing him again makes him stand still, or fight."""
        if self.you is None:                         # watching, or just started
            mine = 0 if enemy == 1 else 1
            still = False
        else:
            mine, before = self.kind(self.you), self.kind(1 - self.you)
            still = enemy == before and self.pilots[1 - self.you] is not None
            if mine == enemy:                        # you cannot fight yourself: swap
                mine = before
        self.start(mine, enemy, still)

    def change_robot(self):
        """You become the next robot that is not fighting right now."""
        if self.you is None:
            return
        mine, enemy = self.kind(self.you), self.kind(1 - self.you)
        others = [k % len(ROBOTS) for k in range(mine + 1, mine + len(ROBOTS))]
        self.start(next(k for k in others if k != enemy), enemy,
                   self.pilots[1 - self.you] is None)

    def start(self, mine, enemy, still):
        self.arena = Arena(tuple(ROBOTS[k] for k in sorted((mine, enemy))))
        self.watching = False
        self.you = 0 if mine < enemy else 1
        self.pilots = [None, None]
        self.root.title("Robo Arena")
        if not still:
            self.load_pilot(1 - self.you)
        self.restart()

    def watch_or_play(self):
        """Let both trained robots fight, one match after the other, or take over."""
        self.root.title("Robo Arena")
        self.watching = not self.watching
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
            return Action()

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
        self.canvas.scan_dragto(0, round(power * self.scale), gain=1)

    def update(self):
        self.arena.step([self.action(0), self.action(1)])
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

    def age_effects(self):
        for effect in self.sparks + self.signs:
            effect[-1] += DT
        self.sparks = [s for s in self.sparks if s[-1] < 0.25]
        self.signs = [s for s in self.signs if s[-1] < SIGN_TIME]

    def add_effects(self, events):
        for kind, x, y, i, damage in events:
            shield = kind == "block" and not damage  # only the flip of the blade bot
            if kind != "cancel":
                self.sparks.append(["shield" if shield else kind, x, y, 0.0])
            robot = self.arena.robots[i]
            above = robot.y - 2 * robot.half_size()[1] - 22
            if damage:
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
                    "lift": "Lifted!", "float": "Whoosh!", "bounce": "Blocked!"}.get(kind)
            if shield:
                word = "Deflected!"
            if word:
                self.signs.append([word, robot.x, above - 26, 16, SPECIAL, 0.0])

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
        self.rect(0, 0, WIDTH, FLOOR, "#2B313C", tag=t)
        cols, rows = 16, 6
        pw, ph = WIDTH / cols, FLOOR / rows
        for i in range(cols):
            for j in range(rows):
                x, y = i * pw, j * ph
                self.rect(x + 2, y + 2, x + pw - 2, y + ph - 2, "#313844", tag=t)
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
        self.text(0, FLOOR + 59, HELP[0], 14, LIGHT, "w", tag=t)
        self.text(0, FLOOR + 79, "Platform: down twice drops through   Hammer: left/right twice + hold charges, up twice + hold flies   Gun: down + left/right rolls, D sprays   Ring: any arrow twice dashes", 12, "#8C97A9", "w", tag=t)
        self.text(WIDTH, FLOOR + 59, HELP[1], 14, "#B9C1CE", "e", tag=t)
        self.text(WIDTH, FLOOR + 79, "Same number again: he stands still for practice", 12, "#8C97A9", "e", tag=t)

    def draw(self):
        self.canvas.delete("live")
        self.draw_hud()
        for robot in self.arena.robots:
            if robot.special == "flash":
                self.draw_light(robot)               # behind the robots
            self.draw_tornado(robot, front=False)
            if robot.fly:
                self.draw_lift(robot)
            if robot.rushing:
                self.draw_steam(robot)
            elif robot.roll and robot.spec.roll.low and not robot.on_ground:
                self.draw_air_roll(robot)
        for player, robot in enumerate(self.arena.robots):
            color = COLORS[self.kind(player)]
            paint = (self.draw_hammer, self.draw_blade, self.draw_gunner,
                     self.draw_ringer)[self.kind(player)]
            # Blink while the spikes cannot hurt again.
            if robot.spike_timer > 0 and int(robot.spike_timer * 20) % 2:
                color = "#FFFFFF"
            elif robot.stone > 0:                    # like Medusa's victims
                color = STONE
            elif robot.stun > 0 or robot.down_timer > 0:
                # The ring bot is light already, so she turns darker instead.
                color = "#FF6F91" if self.kind(player) == 3 else "#F7C1C1"
            paint(robot, color)
            if robot.charge is not None:
                self.draw_charge(robot)
            if robot.blocking:
                f = robot.facing
                x = robot.x + f * (robot.spec.width / 2 + 12)
                self.line([(x - 8 * f, robot.y - 90), (x, robot.y - 68),
                           (x, robot.y - 24), (x - 8 * f, robot.y - 4)], SHIELD, 6)
                self.draw_block_sign(robot)
        for robot in self.arena.robots:
            self.draw_tornado(robot, front=True)
        for bullet in self.arena.bullets:
            self.draw_bullet(bullet)
        for kind, x, y, age in self.sparks:
            color = {"hit": "#FAC775", "block": SHIELD, "spike": "#F09595",
                     "fall": "#B9C1CE", "jump": GREEN_LIGHT, "break": SPECIAL,
                     "hook": SPECIAL, "trip": SPECIAL, "flash": "#FFFFFF",
                     "lift": PINK_LIGHT, "shield": "#FFFFFF", "float": PINK_LIGHT, "bounce": SHIELD}[kind]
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
        state += [self.you] + [pilot is None for pilot in self.pilots]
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
                name += " (stands still)"
            self.text(edge, -66, name, 17, anchor=anchor, bold=True,
                      tag="hud")
            self.text(edge + (bar if i == 0 else -bar), -66,
                      f"{math.ceil(robot.health)} / {robot.spec.health}", 14, "#B9C1CE",
                      "e" if i == 0 else "w", tag="hud")
            bars = [(-52, 16, robot.health / robot.spec.health, color),
                    (-31, 5, robot.guard, "#E24B4A" if robot.guard_broken else SHIELD),
                    (-22, 5, 1 - robot.special_wait / special.cooldown,
                     "#A9873F" if robot.special_wait else SPECIAL)]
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

    def draw_charge(self, r):
        """A small bar below the robot that fills up and blinks when full."""
        w, y = 28, r.y + 11
        full = r.charge == 1 and int(self.clock * 12) % 2
        self.rect(r.x - w, y, r.x + w, y + 6, DARK)
        self.rect(r.x - w, y, r.x - w + 2 * w * r.charge, y + 6,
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
        return r.attack_time is not None and r.attack is r.spec.stab

    STOMPS = 10            # how quickly he moves his legs while storming forward

    def stomp(self):
        """Seconds since the storming hammer bot last put a foot down."""
        return (self.clock * self.STOMPS - math.pi / 2) % math.pi / self.STOMPS

    def stride(self, r, stand, step, speed):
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
        turn = self.clock * speed
        return tuple((step * math.sin(turn + p), max(0, 5 * math.cos(turn + p)))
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
        if not r.roll:
            return 0.0
        return (1 - r.roll / r.spec.roll.roll_time) * 2 * math.pi * r.roll_way * r.facing

    @staticmethod
    def twirled(r):
        """How far the ring bot has turned in a pirouette. She tips over first."""
        done = 1 - r.roll / r.spec.roll.roll_time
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

        def bolt(x, y, size=1.6, fill=BLUE_LIGHT, at=at):
            x, y = at([(x, y)])[0]
            self.circle(x, y, size, fill, BLUE_DARK, 1)

        # Legs: steel pistons with a knee joint and flat metal feet.
        for (foot, lift), hip, fill in zip(self.stride(r, 9, 11, 13), (-11, 1),
                                           (mid, color)):
            knee = ((hip + foot) / 2 + 6, -13 - lift / 2)
            leg = at([(hip, -22), knee, (foot - 4, -5 - lift)])
            self.line(leg, BLUE_DARK, 8)
            self.line(leg, STEEL, 4)
            bolt(*knee, 3, fill)
            self.poly(at([(foot - 9, -6 - lift), (foot + 8, -6 - lift),
                          (foot + 13, -2 - lift), (foot + 13, -lift), (foot - 9, -lift)]),
                      fill, BLUE_DARK, 1.5)

        # Antenna: sways while moving, and its lamp grows with the charge.
        sway = 2 * math.sin(self.clock * 5) - r.facing * r.vx / 90
        tip = (-23 + sway, -99)
        antenna = at([(-3, -86), (-5, -96), (-12 + sway / 2, -103), (-19 + sway, -103), tip])
        self.line(antenna, BLUE_DARK, 5)
        self.line(antenna, STEEL, 2)
        x, y = at([tip])[0]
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
            bolt(x, -32)
        for x in (-10, -4, 2):
            self.line(at([(x, -24), (x, -19)]), BLUE_DARK, 2)

        # Two swiveling jets on his sides.
        for x, y in at([(-23, -38), (14, -38)]):
            if r.jets_on:
                self.draw_flame(x, y + 4, 1.8 if r.fly else 1.0)
            self.circle(x, y, 5.5, STEEL, BLUE_DARK, 2)
            self.circle(x, y, 2, DARK)

        # Head: a flat-sided helmet with one tiny round lamp for an eye.
        self.poly(at([(-19, -60), (-21, -76), (-14, -86), (3, -88), (12, -81), (14, -62)]),
                  head, BLUE_DARK)
        self.line(at([(-20, -75), (-5, -75)]), BLUE_DARK, 1.5)
        x, y = at([(5, -81.5)])[0]
        self.circle(x, y, 2.8, "#FAC775", DARK, 1.5)

        # Lower jaw: one big plate over the face. Its teeth are cut from the
        # same metal, and it opens around the hinge while charging. The hook
        # comes from behind it, so the jaw drops wide open for that.
        gape = 9 * (r.charge or 0)
        if r.special:
            gape = 30 * min(1, r.special_time / 0.12) if r.special == "aim" else 30
            self.poly(at([(-8, -64), (-2, -71), (13, -74), (14, -60), (2, -52)]), DARK, "")
            self.draw_hook(r)
        opening = self.turned(-14, -64, gape)
        teeth = [(5 + k * 10.5 + d, y) for k in range(3) for d, y in ((0, -4), (5, -13))]
        self.poly(at(opening([(-6, -3), (-3, -6), (2, -6)] + teeth
                             + [(36.5, -4), (36, 4), (31, 9), (0, 9), (-6, 4)])),
                  head, BLUE_DARK, 1.5)
        self.line(at(opening([(9, 3), (32, 3)])), BLUE_DARK, 1.5)
        bolt(-14, -63, 3.5, STEEL)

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

        for (foot, lift), hip, fill in zip(self.stride(r, 13, 15, 18), (-3, 3),
                                           (GREEN_MID, color)):
            knee = ((hip + foot) / 2 + 3, -17 - lift / 2)
            leg = at([(hip, -32), knee, (foot, -4 - lift)])
            self.line(leg, GREEN_DARK, 10)
            self.line(leg, fill, 6)
            self.poly(at([(foot - 5, -5 - lift), (foot + 5, -5 - lift),
                          (foot + 9, -lift), (foot - 5, -lift)]), GREEN_DARK, "")

        self.poly(at([(-7, -62), (7, -62), (6, -30), (-6, -30)]), color, GREEN_DARK)
        for y in (-41, -36):
            self.line(at([(-5, y), (5, y)]), GREEN_DARK, 1.5)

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
        arm = self.turned(lunge, -52, arm_angle)
        hand_x, hand_y = arm([(23, 0)])[0]
        sword = self.turned(hand_x, hand_y, sword_angle)
        self.poly(at_arm(sword([(-1, 4), (8, 8), (18, 10.5), (28, 10), (38, 6), (48, -3),
                            (37, 0), (27, 3), (17, 3), (8, 1), (-1, -3)])),
                  self.weapon_color(r), DARK, 1.5)
        self.line(at_arm(sword([(-8, -1), (0, 0)])), DARK, 5)
        self.line(at_arm(sword([(0, -7), (0, 8)])), "#FAC775", 3)
        limb = at_arm(arm([(0, 0), (21, 0)]))
        self.line(limb, GREEN_DARK, 8)
        self.line(limb, GREEN_LIGHT, 4)
        x, y = at_arm([(0, -52)])[0]
        self.circle(x, y, 5, color, GREEN_DARK, 1.5)

    def draw_gunner(self, r, color):
        """Big round helmet, thin bent body, long legs and a ray gun."""
        at, at_arm = self.crouched(r)

        def limb(points, width, fill, at=at):
            self.line(at(points), RED_DARK, width + 4)
            self.line(at(points), fill, width)

        for (foot, lift), way, fill in zip(self.stride(r, 12, 14, 15), (-1, 1),
                                           (RED_MID, color)):
            knee = (foot * 0.7 + 3 * way, -16 - lift / 2)
            limb([(0, -31), ((foot * 0.4 + knee[0]) / 2 + way, -25), knee, (foot, -4 - lift)],
                 5, fill)
            self.poly(at([(foot - 5, -5 - lift), (foot + 5, -5 - lift),
                          (foot + 9, -lift), (foot - 5, -lift)]), RED_DARK, "")

        # The body bends backwards like in the sketch.
        limb([(1, -62), (-4, -57), (-6, -51), (-4, -43), (-1, -36), (0, -30)], 7, color)
        for x, y in ((-6, -51), (-4, -44), (-1, -37)):
            self.line(at([(x - 3, y), (x + 3, y)]), RED_DARK, 1.5)

        # Head: a glass visor in front, the rest is painted metal.
        x, y = at([(1, -73)])[0]
        self.circle(x, y, 14, color, RED_DARK, 2)
        rim = [(1 + 14 * math.cos(math.radians(a)), -73 + 14 * math.sin(math.radians(a)))
               for a in range(-58, 59, 12)]
        curve = [(8.5 - 4 * math.cos(math.radians(a)), -73 + 12 * math.sin(math.radians(a)))
                 for a in range(80, -81, -20)]
        # Placed around the middle of the head, so it stays round while ducking.
        spin = self.rolled(r) * r.facing + r.angle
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
        self.line(on_head([(-7, -79), (-3, -83)]), RED_LIGHT, 2)

        # Ray gun: a drop with cooling ribs. It kicks back with every shot.
        kick = 0
        if r.attack_phase in ("active", "recover"):
            since = r.attack_time - r.attack.windup_time
            kick = max(0, 1 - since / 0.18) * (5 + 6 * r.attack_charge)
        elif r.attack_phase == "windup":
            kick = 2 * r.attack_time / r.attack.windup_time
        gun = self.turned(17 - kick, -57, -1.6 * kick)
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

    def draw_ringer(self, r, color):
        """Dome head, a dress-shaped body and no legs: she floats on rings of wind."""
        at, at_arm = self.crouched(r)
        bob = 0 if r.stun > 0 or r.down_timer > 0 else 2 * math.sin(self.clock * 4)
        # She leans into her movement, so the wind trails behind.
        lean = max(-1, min(1, r.facing * r.vx / 300)) * (0 if r.stun > 0 or r.roll else 1)

        def body(points):
            return at([(x - (y + 30) * 0.10 * lean, y + bob) for x, y in points])

        def ring(x, y, wide, high):
            return [(x + wide * math.cos(k * math.pi / 8), y + high * math.sin(k * math.pi / 8))
                    for k in range(16)]

        # Wind: three rings that shrink towards the ground. Stronger while gliding.
        push = 1.25 if r.jets_on or not r.on_ground else 1.0
        for k, (y, wide) in enumerate(((-20, 12), (-11, 8), (-4, 4.5))):
            sway = (1.5 + k) * math.sin(self.clock * 9 - k * 1.3)
            x = sway - 5 * lean * (k + 1)
            self.poly(at(ring(x, y + bob * (1 - k / 3), wide * push, 3.4 - 0.6 * k)),
                      "", (PINK_LIGHT, color, PINK_MID)[k], 3)

        # Body: narrow at the neck, wide at the hem. The hem flies up in a pirouette.
        twirl = math.sin(math.pi * r.roll / r.spec.roll.roll_time) if r.roll else 0
        if twirl:
            self.draw_twirl(r, twirl, front=False)
        out, up = 9 * twirl, 5 * twirl
        self.poly(body([(-4, -61), (5, -61), (18 + out, -28 - up), (-17 - out, -26 - up)]),
                  color, PINK_DARK)
        self.poly(body([(-15 - out * 0.8, -31 - up), (16.5 + out * 0.8, -32.5 - up),
                        (18 + out, -28 - up), (-17 - out, -26 - up)]), PINK_MID, PINK_DARK, 1.5)
        self.line(body([(-3, -57), (-10, -34)]), PINK_LIGHT, 1.5)

        # Head: a big round dome, a little pointed in front.
        self.poly(body([(-14, -60), (15, -60.5), (19, -63), (19.5, -67), (17.5, -73), (14, -79),
                        (9, -84), (3, -87), (-4, -88), (-10, -86.5), (-15, -82.5), (-18, -76),
                        (-18.5, -69), (-17, -63)]), color, PINK_DARK)
        self.line(body([(-13.5, -77), (-11, -81), (-7, -83.5)]), PINK_LIGHT, 2.5)

        # Face: a round lamp as an eye and a straight, dark mouth. It never moves.
        x, y = body([(7, -76)])[0]
        self.circle(x, y, 2.8, "#FFFFFF", PINK_DARK, 1.8)
        self.poly(body([(2.5, -69.5), (18.7, -69.5), (19.5, -67), (19.1, -65), (2.5, -65)]),
                  PINK_DARK, "")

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
            return at_arm([(3 + (x - 3 - kick) * c - (y + 43) * s,
                            -43 + (x - 3 - kick) * s + (y + 43) * c + bob * 0.5)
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
            if old >= 1 or age > s.fly_time - r.fly:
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
