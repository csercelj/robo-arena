"""Watch the fights that were saved during training. Start it with replay.bat.

To watch older ones, drag a "brains backup" folder onto replay.bat.
"""
import sys
import tkinter as tk
from pathlib import Path

from arena import DT, FLOOR, WIDTH, Arena
from play import BLUE_LIGHT, FULL_HELP, GREEN_LIGHT, LIGHT, Game
from recording import EVENTS, FIGHTS, count_fights, load_fight, show

if len(sys.argv) > 1 and __name__ == "__main__":
    FIGHTS = Path(sys.argv[1]) / "fights"


class Replay(Game):
    result_hint = "Next learning step follows"

    def __init__(self, root):
        self.steps = sorted(FIGHTS.glob("*.npz"))
        self.step = self.fight = 0
        self.paused = False
        self.speed = 1
        super().__init__(root)
        root.title("Robo Arena - how they learned")
        self.open()

    def draw_help(self):
        y = FLOOR + 66
        self.text(WIDTH / 2, y, FULL_HELP, 14, LIGHT, tag="static")
        self.text(0, y, "Left/Right earlier or later   Up/Down other fight", 14,
                  BLUE_LIGHT, "w", tag="static")
        self.text(WIDTH, y, "Space pause   F faster   Esc quit", 14, GREEN_LIGHT, "e",
                  tag="static")

    def open(self):
        self.fights = count_fights(self.steps[self.step])
        self.fight = min(self.fight, self.fights - 1)
        self.minutes, *fight = load_fight(self.steps[self.step], self.fight)
        self.play(*fight)

    def play(self, specs, rows, events, end):
        self.rows, self.end = rows, end
        self.moments = {}
        for at, kind, x, y, robot, damage in events.tolist():
            self.moments.setdefault(int(at), []).append(
                (EVENTS[int(kind)], x, y, int(robot), damage))
        self.arena = Arena(specs)
        self.clear_effects()
        self.at = 0
        self.finished = 0.0
        show(self.arena, self.rows[0])

    def key_down(self, event):
        key = event.keysym.lower()
        if key == "escape":
            self.root.destroy()
        elif key == "space":
            self.paused = not self.paused
        elif key == "f":
            self.speed = 3 if self.speed == 1 else 1
        elif key in ("left", "right"):
            self.go(1 if key == "right" else -1)
        elif key in ("up", "down"):
            self.fight = (self.fight + (1 if key == "down" else -1)) % self.fights
            self.open()

    def go(self, change):
        # Look again for new steps, so this also works while training is running.
        self.steps = sorted(FIGHTS.glob("*.npz"))
        self.step = min(max(self.step + change, 0), len(self.steps) - 1)
        self.open()

    def update(self):
        for _ in range(0 if self.paused else self.speed):
            self.advance()

    def advance(self):
        self.clock += DT
        self.age_effects()
        if self.at < len(self.rows):
            show(self.arena, self.rows[self.at])
            self.add_effects(self.moments.get(self.at, []))
            self.at += 1
            return
        self.arena.winner = self.end
        self.finished += DT
        if self.finished > 2 and self.step < len(self.steps) - 1:
            self.go(1)

    def draw(self):
        super().draw()
        words = (f"Step {self.step + 1} of {len(self.steps)}   |   "
                 f"after {self.minutes:.1f} minutes of training   |   "
                 f"fight {self.fight + 1} of {self.fights}")
        if self.paused:
            words += "   |   paused"
        elif self.speed > 1:
            words += f"   |   {self.speed}x speed"
        self.text(WIDTH / 2, 24, words, 16, LIGHT, bold=True)


if __name__ == "__main__":
    if not any(FIGHTS.glob("*.npz")):
        raise SystemExit("No saved fights yet. Run train.bat first.")
    window = tk.Tk()
    Replay(window).tick()
    window.mainloop()
