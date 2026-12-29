"""Shows fights while the training runs. It opens by itself with train.bat.

It goes through all pairs of robots, one fight each, and then starts again. The
brains that were saved last fight here, so nobody has to watch the same fight twice.
"""
import time
import tkinter as tk
from concurrent.futures import ProcessPoolExecutor

from arena import FLOOR, ROBOTS, WIDTH
from fights import _be_polite as be_polite
from play import BLUE_LIGHT, FULL_HELP, GREEN_LIGHT, LIGHT, SPECIAL, Game
from recording import FOLDER, LIVE, LIVE_PAIRS, NAMES, fresh_fight
from replay import Replay
from stats import matchups, read_log

QUIET = 420           # seconds without a new fight from the training until it counts as over
LATELY = 5            # so many measurements make the win rate


class Live(Replay):
    result_hint = "The next fight follows"

    def __init__(self, root):
        self.steps, self.step, self.fight = [LIVE], 0, 0      # only ever one file
        self.paused, self.speed = False, 1
        self.rows, self.at = [], 0
        self.turn = 0                      # which pair fights next
        self.number = 0                    # and which one is on the screen
        self.level = None                  # how good a weaker enemy is
        self.brain = None                  # when the brains in this fight were saved
        self.new_brain = False             # the fight before still had older ones
        self.helper = ProcessPoolExecutor(1, initializer=be_polite)
        self.coming = None                 # the fight that the helper works on
        Game.__init__(self, root)
        root.title("Robo Arena - live from the training")
        self.prepare()

    def draw_help(self):
        y = FLOOR + 66
        self.text(WIDTH / 2, y, FULL_HELP, 14, LIGHT, tag="static")
        self.text(0, y, "Always new fights with the newest brains", 14, BLUE_LIGHT, "w", tag="static")
        self.text(WIDTH, y, "Closing this window does not stop the training", 14,
                  GREEN_LIGHT, "e", tag="static")

    def saved_at(self):
        try:
            return LIVE.stat().st_mtime
        except OSError:
            return None                    # nothing saved yet

    def brain_saved_at(self):
        times = []
        for k in LIVE_PAIRS[self.turn]:
            try:
                times.append((FOLDER / f"{NAMES[k]}.npz").stat().st_mtime)
            except OSError:
                pass                       # just being saved, or there is none yet
        return max(times, default=None)

    def prepare(self):
        """Let the helper calculate the next fight, so it is ready in time."""
        self.coming = self.turn, self.brain_saved_at(), self.helper.submit(fresh_fight, LIVE_PAIRS[self.turn])
        self.turn = (self.turn + 1) % len(LIVE_PAIRS)

    def open_next(self):
        if not self.coming[2].done():
            return                         # not ready yet, the last picture stays
        (number, brain, fight), _ = self.coming, self.prepare()
        if fight.exception() is None:
            (left, right), ((rows, events, winner), self.level) = LIVE_PAIRS[number], fight.result()
            log = read_log()[-LATELY:]
            self.number = number
            # They are all saved within a few seconds.
            self.new_brain = None not in (self.brain, brain) and brain - self.brain > 20
            self.brain = brain
            self.minutes = log[-1][0] if log else 0
            self.share = matchups(log)[left][right]
            self.play((ROBOTS[left], ROBOTS[right]), rows, events, "draw" if winner < 0 else winner)

    def key_down(self, event):
        key = event.keysym.lower()
        if key == "escape":
            self.root.destroy()
        elif key == "space":
            self.paused = not self.paused

    def advance(self):
        if len(self.rows):
            super().advance()
        if not len(self.rows) or self.finished > 2:
            self.open_next()

    def draw(self):
        Game.draw(self)
        middle = WIDTH / 2
        if not len(self.rows):
            self.text(middle, 24, "Waiting for the first fight...", 16, LIGHT, bold=True)
            return
        saved = self.saved_at()
        over = saved is None or time.time() - saved > QUIET
        words = (f"{'Training is over' if over else 'LIVE'}   |   fight {self.number + 1} of {len(LIVE_PAIRS)}"
                 f"   |   after {self.minutes:.0f} minutes")
        left, right = self.arena.specs
        if self.level is not None:
            words += f"   |   practice against an early {left.name}, level {round(100 * self.level)} of 100"
        elif self.share is not None:
            words += f"   |   lately {left.name} wins {self.share:.0%} against {right.name}"
        if self.paused:
            words += "   |   paused"
        self.text(middle, 24, words, 16, LIGHT, bold=True)
        if self.brain:
            clock = time.strftime("%H:%M", time.localtime(self.brain))
            if self.new_brain:
                self.text(middle, 50, f"NEW BRAINS!   Saved at {clock}", 20, SPECIAL, bold=True)
            else:
                self.text(middle, 48, f"Brains from {clock}", 14, LIGHT)


if __name__ == "__main__":
    window = tk.Tk()
    live = Live(window)
    live.tick()
    window.mainloop()
    live.helper.shutdown(wait=False, cancel_futures=True)
