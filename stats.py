"""Shows the win rates live while the training runs. Start it with stats.bat.

It only reads the training log, so it can be opened and closed at any time.
"""
import csv
import math
import time
import tkinter as tk
from pathlib import Path

from play import COLORS, LIGHT

LOG = Path(__file__).with_name("brains") / "training_log_10_robots.csv"
NAMES = ["Hammer", "Blade", "Gun", "Ring", "Ninja", "Knight", "Squid", "Old", "Boxer", "Oven"]
PAIRS = [(0, 1), (0, 2), (1, 2), (0, 3), (1, 3), (2, 3),
         (0, 4), (1, 4), (2, 4), (3, 4),
         (0, 5), (1, 5), (2, 5), (3, 5), (4, 5),
         (0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (5, 6),
         (0, 7), (1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (6, 7),
         (0, 8), (1, 8), (2, 8), (3, 8), (4, 8), (5, 8), (6, 8), (7, 8),
         (0, 9), (1, 9), (2, 9), (3, 9), (4, 9), (5, 9), (6, 9), (7, 9), (8, 9)]     # the order in the log
CHOICES = (5, 10, 30)      # how many measurements to average
SMOOTH = 5                 # the lines average this many
HISTORY = 120              # measurements in the line chart, a bit more than an hour
FEW = 50                   # a measurement with fewer matches says nothing
QUIET = 420                # seconds without a new line until the training counts as over

WIDE, HIGH, EDGE = 1024, 840, 28
BACK, PANEL, GRID, MUTED = "#1B1F27", "#242A34", "#3A414E", "#A3AEBE"
WINS, LOSES, EVEN = "#3987E5", "#D95926", "#383F4B"


def read_log():
    """All measurements: (minutes, matches, win share of every pair). Skips broken lines."""
    rows = []
    try:
        with open(LOG, newline="", encoding="utf-8") as file:
            for line in list(csv.reader(file))[1:]:
                try:
                    if int(line[2]) >= FEW:
                        rows.append((float(line[0]), int(line[2]), [float(x) for x in line[5:5 + len(PAIRS)]]))
                except (ValueError, IndexError):
                    continue               # being written at this moment
    except OSError:
        pass
    return rows


def matchups(rows):
    """Table of how often the robot of the row beats the one of the column."""
    table = [[None] * len(NAMES) for _ in NAMES]
    for k, (a, b) in enumerate(PAIRS):
        known = [row[2][k] for row in rows if not math.isnan(row[2][k])]
        if known:
            table[a][b] = sum(known) / len(known)
            table[b][a] = 1 - table[a][b]
    return table


def win_rates(rows):
    """How often every robot wins against all others together."""
    rates = []
    for line in matchups(rows):
        known = [x for x in line if x is not None]
        rates.append(sum(known) / len(known) if known else None)
    return rates


def blend(start, end, share):
    parts = [(int(start[i:i + 2], 16), int(end[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a + (b - a) * share):02x}" for a, b in parts)


class Stats:
    wide, high = WIDE, HIGH

    def __init__(self, root):
        self.root = root
        self.scale = min(1, (root.winfo_screenheight() - 120) / HIGH)
        self.canvas = tk.Canvas(root, width=int(WIDE * self.scale), height=int(HIGH * self.scale),
                                bg=BACK, highlightthickness=0)
        self.canvas.pack()
        root.title("Robo Arena - win rates")
        root.resizable(False, False)
        root.bind("<Escape>", lambda e: root.destroy())
        self.start()

    def start(self):
        self.canvas.bind("<Motion>", self.hover)
        self.canvas.bind("<Leave>", lambda e: self.canvas.delete("hover"))
        self.canvas.bind("<Button-1>", self.click)
        self.count, self.buttons, self.points = CHOICES[0], [], []
        self.rows, self.changed = [], None
        self.refresh()

    def refresh(self):
        if not self.canvas.winfo_exists():
            return                         # the side of the full screen was closed
        try:
            changed = LOG.stat().st_mtime
        except OSError:
            changed = None
        if changed != self.changed:
            self.rows, self.changed = read_log(), changed
            self.draw()
        self.draw_status()
        self.root.after(2000, self.refresh)

    # ---- small helpers, so everything fits small screens ----

    def text(self, x, y, text, size=14, fill=LIGHT, anchor="w", bold=False, tag="all_stats"):
        s = self.scale
        self.canvas.create_text(x * s, y * s, text=text, fill=fill, anchor=anchor, tags=tag,
                                font=("Segoe UI", -max(8, round(size * s)), "bold" if bold else "normal"))

    def rect(self, x1, y1, x2, y2, fill, tag="all_stats"):
        s = self.scale
        self.canvas.create_rectangle(x1 * s, y1 * s, x2 * s, y2 * s, fill=fill, outline="", tags=tag)

    def line(self, points, fill, width=1, tag="all_stats", dash=None):
        self.canvas.create_line([v * self.scale for p in points for v in p], fill=fill, width=width,
                                tags=tag, dash=dash, joinstyle="round", capstyle="round")

    def dot(self, x, y, r, fill, tag="all_stats"):
        s = self.scale
        self.canvas.create_oval((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s, fill=fill,
                                outline=BACK, width=2, tags=tag)

    # ---- the picture ----

    def draw(self):
        self.canvas.delete("all_stats", "hover")
        self.text(EDGE, 30, "Win rates", 24, bold=True)
        if not self.rows:
            self.text(EDGE, 110, "Nothing measured yet. Start the training first.", 16, MUTED)
            return
        self.draw_buttons()
        self.draw_bars(96)
        self.draw_table(96)
        self.draw_history(480)

    def draw_status(self):
        self.canvas.delete("status")
        if self.changed is None:
            return
        ago = max(0, time.time() - self.changed)
        running = ago < QUIET
        when = f"{ago:.0f} s ago" if ago < 120 else time.strftime("%H:%M", time.localtime(self.changed))
        self.dot(EDGE + 6, 60, 6, "#4FE38C" if running else MUTED, "status")
        self.text(EDGE + 20, 60, f"{'Training is running' if running else 'No training right now'}"
                                 f"   Newest measurement: {when}", 14, MUTED, tag="status")

    def draw_buttons(self):
        self.buttons, x = [], self.wide - EDGE
        for count in reversed(CHOICES):
            on = count == self.count
            self.rect(x - 44, 18, x, 44, "#4A5568" if on else PANEL)
            self.text(x - 22, 31, str(count), 14, LIGHT if on else MUTED, "center", on)
            self.buttons.append((x - 44, x, count))
            x -= 50
        self.text(x - 2, 31, "Average of the newest measurements:" if self.wide == WIDE else "Average of the newest", 13,
                  MUTED, "e")

    def draw_bars(self, top):
        newest, before = self.rows[-self.count:], self.rows[-2 * self.count:-self.count]
        rates, old = win_rates(newest), win_rates(before)
        self.text(EDGE, top, "All together", 16, bold=True)
        left, long = EDGE + 74, 210
        for i, rate in enumerate(rates):
            y = top + 42 + 27 * i
            self.text(EDGE, y, NAMES[i], 16)
            self.rect(left, y - 10, left + long, y + 10, PANEL)
            if rate is None:
                continue
            self.rect(left, y - 10, left + long * rate, y + 10, COLORS[i])
            self.text(left + long + 12, y, f"{rate:.0%}", 19, bold=True)
            if old[i] is not None:
                change = round(100 * rate) - round(100 * old[i])
                sign = f"▲ {change}" if change > 0 else f"▼ {-change}" if change < 0 else "same"
                self.text(left + long + 64, y, sign, 13, MUTED)
        half = left + long / 2                      # a fair fight
        self.line([(half, top + 30), (half, top + 294)], LIGHT, 1, dash=(3, 4))
        self.text(half, top + 303, "50%", 12, MUTED, "center")
        matches = sum(row[1] for row in newest)
        self.text(EDGE, top + 320, f"{matches:,} matches. ▲▼ = points since the {self.count} before",
                  13, MUTED)

    def draw_table(self, top, left=510):
        wide, high = 48, 22
        self.text(left - 62, top, "How often the left one beats the top one", 16, bold=True)
        table = matchups(self.rows[-self.count:])
        for i, name in enumerate(NAMES):
            self.text(left + wide * i + wide / 2, top + 34, name, 14, MUTED, "center")
            self.text(left - 8, top + 64 + (high + 4) * i, name, 14, MUTED, "e")
            for k, share in enumerate(table[i]):
                x, y = left + wide * k, top + 52 + (high + 4) * i
                if i == k or share is None:
                    self.rect(x + 2, y, x + wide - 2, y + high, PANEL)
                    continue
                strong = min(1, abs(share - 0.5) / 0.35)
                self.rect(x + 2, y, x + wide - 2, y + high,
                          blend(EVEN, WINS if share > 0.5 else LOSES, strong))
                self.text(x + wide / 2, y + high / 2, f"{share:.0%}", 14, "#FFFFFF", "center", True)
        y = top + 332
        for x, color, word in ((left, WINS, "wins more"), (left + 110, EVEN, "even"),
                               (left + 180, LOSES, "loses more")):
            self.rect(x + 2, y - 6, x + 14, y + 6, color)
            self.text(x + 20, y, word, 13, MUTED)

    def draw_history(self, top):
        rows = self.rows[-(HISTORY + SMOOTH - 1):]
        curve = [(rows[k][0], win_rates(rows[max(0, k - SMOOTH + 1):k + 1]))
                 for k in range(min(SMOOTH - 1, len(rows) - 1), len(rows))]
        start, end = curve[0][0], curve[-1][0]
        self.text(EDGE, top, f"The last {max(1, round(end - start))} minutes of training", 16, bold=True)
        x = self.wide - EDGE - 707                  # legend
        for i, name in enumerate(NAMES if self.wide == WIDE else ()):
            self.rect(x + 71 * i, top - 5, x + 71 * i + 12, top + 5, COLORS[i])
            self.text(x + 71 * i + 16, top, name, 13, MUTED)
        left, right, high, low = EDGE + 40, self.wide - EDGE - 84, top + 32, self.high - 48
        known = [r for _, rates in curve for r in rates if r is not None]
        bottom = min(0.3, math.floor(min(known) * 10) / 10)
        peak = max(0.7, math.ceil(max(known) * 10) / 10)

        def place(minute, rate):
            return (left + (right - left) * (minute - start) / max(1e-6, end - start),
                    low - (low - high) * (rate - bottom) / (peak - bottom))
        for tenth in range(round(bottom * 10), round(peak * 10) + 1):
            y = place(start, tenth / 10)[1]
            self.line([(left, y), (right, y)], MUTED if tenth == 5 else GRID)
            self.text(left - 8, y, f"{tenth * 10}%", 12, MUTED, "e")
        for share in (0, 0.25, 0.5, 0.75, 1):
            ago = round((end - start) * (1 - share))
            self.text(left + (right - left) * share, low + 18, f"{ago} min ago" if ago else "now",
                      12, MUTED, "center")
        ends = []
        for i in range(len(NAMES)):
            line = [place(m, rates[i]) for m, rates in curve if rates[i] is not None]
            if len(line) > 1:
                self.line(line, COLORS[i], 2)
            if line:
                self.dot(*line[-1], 5, COLORS[i])
                ends.append([line[-1][1], i])
        ends.sort()                                 # names at the end, pushed apart
        for k in range(1, len(ends)):
            ends[k][0] = max(ends[k][0], ends[k - 1][0] + 17)
        over = max(0, ends[-1][0] - low) if ends else 0
        for y, i in ends:
            self.text(right + 14, y - over, NAMES[i], 14)
        self.points = [(place(m, 0.5)[0], m, rates) for m, rates in curve]
        self.plot = left, right, high, low, end

    # ---- mouse ----

    def click(self, event):
        x, y = event.x / self.scale, event.y / self.scale
        for left, right, count in self.buttons:
            if left <= x <= right and 18 <= y <= 44:
                self.count = count
                self.draw()

    def hover(self, event):
        """Exact numbers of the moment under the mouse."""
        self.canvas.delete("hover")
        x, y = event.x / self.scale, event.y / self.scale
        if not self.points:
            return
        left, right, high, low, end = self.plot
        if not (left - 5 <= x <= right + 5 and high <= y <= low):
            return
        px, minute, rates = min(self.points, key=lambda p: abs(p[0] - x))
        self.line([(px, high), (px, low)], LIGHT, 1, "hover")
        box = px + 12 if px < (left + right) / 2 else px - 152
        self.rect(box, high + 4, box + 140, high + 236, "#0F1218", "hover")
        ago = round(end - minute)
        self.text(box + 10, high + 18, f"{ago} min ago" if ago else "now", 13, MUTED, tag="hover")
        for k, i in enumerate(sorted(range(len(NAMES)), key=lambda i: -(rates[i] or 0))):
            row = high + 40 + 20 * k
            self.rect(box + 10, row - 5, box + 20, row + 5, COLORS[i], "hover")
            self.text(box + 28, row, NAMES[i], 13, tag="hover")
            self.text(box + 130, row, "-" if rates[i] is None else f"{rates[i]:.0%}", 13,
                      anchor="e", bold=True, tag="hover")


class Side(Stats):
    """The same numbers below each other, next to the fight in full screen."""
    wide = 620

    def __init__(self, root, wide, high):
        self.root, self.scale = root, wide / self.wide
        self.high = high / self.scale
        self.canvas = tk.Canvas(root, width=wide, height=high, bg=BACK, highlightthickness=0)
        self.canvas.pack(side="right")
        self.start()

    def draw(self):
        self.canvas.delete("all_stats", "hover")
        self.text(EDGE, 30, "Win rates", 24, bold=True)
        if not self.rows:
            self.text(EDGE, 110, "Nothing measured yet. Start the training first.", 16, MUTED)
            return
        self.draw_buttons()
        self.draw_bars(100)
        self.draw_table(460, 104)
        self.draw_history(840)


if __name__ == "__main__":
    window = tk.Tk()
    Stats(window)
    window.mainloop()
