"""Shows fights while the training runs. It opens by itself with train.bat.

The training saves a fight now and then. In between, this window lets the brains
that were saved last fight, so nobody has to watch the same fight twice.
"""
import time
import tkinter as tk
from concurrent.futures import ProcessPoolExecutor

from arena import DT, FLOOR, PAIRS, ROBOTS, WIDTH
from fights import _be_polite as be_polite
from play import BLUE_LIGHT, GREEN_LIGHT, LIGHT, Game
from recording import LIVE, fresh_fight, load_share
from replay import Replay

LONG_ENOUGH = 20      # seconds after which a newer fight may interrupt a long one
QUIET = 90            # seconds without a new fight until the training counts as over


class Live(Replay):
    result_hint = "The next fight follows"

    def __init__(self, root):
        self.steps, self.step, self.fight = [LIVE], 0, 0      # only ever one file
        self.paused, self.speed = False, 1
        self.shown = None                  # which version of the file is playing
        self.rows, self.at = [], 0
        self.shares = {}                   # how often the left robot wins, for every pair
        self.turn = 0                      # which pair fights next
        self.helper = ProcessPoolExecutor(1, initializer=be_polite)
        self.coming = None                 # the fight that the helper works on
        Game.__init__(self, root)
        root.title("Robo Arena - live from the training")
        self.open_newest()

    def draw_help(self):
        y = FLOOR + 66
        self.text(0, y, "Always new fights with the newest brains", 14, BLUE_LIGHT, "w", tag="static")
        self.text(WIDTH, y, "Closing this window does not stop the training", 14,
                  GREEN_LIGHT, "e", tag="static")

    def saved_at(self):
        try:
            return LIVE.stat().st_mtime
        except OSError:
            return None                    # nothing saved yet

    def open_newest(self):
        """Start the newest fight. Returns False if it cannot be read right now."""
        saved = self.saved_at()
        try:
            self.share = load_share(LIVE)
            self.open()
        except (OSError, ValueError, KeyError):
            return False                   # being written at this moment, try again soon
        self.shown = saved
        self.shares[self.arena.specs] = self.share
        self.prepare()
        return True

    def prepare(self):
        """Let the helper calculate the next fight, so it is ready in time."""
        if self.coming is None:
            pair = PAIRS[self.turn % len(PAIRS)]
            self.turn += 1
            self.coming = pair, self.helper.submit(fresh_fight, pair)

    def open_next(self):
        """A fight that nobody has seen yet, if possible."""
        if self.saved_at() != self.shown and self.open_newest():
            return
        if self.coming is None or not self.coming[1].done():
            self.prepare()
            return                         # not ready yet, the last picture stays
        (pair, fight), self.coming = self.coming, None
        self.prepare()
        if fight.exception() is None:
            rows, events, winner = fight.result()
            specs = tuple(ROBOTS[k] for k in pair)
            self.share = self.shares.get(specs)
            self.play(specs, rows, events, "draw" if winner < 0 else winner)

    def key_down(self, event):
        key = event.keysym.lower()
        if key == "escape":
            self.root.destroy()
        elif key == "space":
            self.paused = not self.paused

    def advance(self):
        if not len(self.rows):
            self.open_newest()
            return
        super().advance()
        waited_long = self.at * DT > LONG_ENOUGH and self.saved_at() != self.shown
        if self.finished > 2 or waited_long:
            self.open_next()

    def draw(self):
        Game.draw(self)
        middle = WIDTH / 2
        if not len(self.rows):
            self.text(middle, 24, "Waiting for the first fight...", 16, LIGHT, bold=True)
            return
        saved = self.saved_at()
        over = saved is None or time.time() - saved > QUIET
        words = f"{'Training is over' if over else 'LIVE'}   |   after {self.minutes:.1f} minutes of training"
        if self.share is not None:
            left, right = self.arena.specs
            words += f"   |   lately {left.name} wins {self.share:.0%} against {right.name}"
        if self.paused:
            words += "   |   paused"
        self.text(middle, 24, words, 16, LIGHT, bold=True)


if __name__ == "__main__":
    window = tk.Tk()
    live = Live(window)
    live.tick()
    window.mainloop()
    live.helper.shutdown(wait=False, cancel_futures=True)
