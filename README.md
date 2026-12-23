# Robo Arena

A 2D fighting game with four robots that **taught themselves to fight**. Nobody programmed their tactics: they fought more than 640,000 matches against each other and learned from winning and losing.

![Four fights between the trained robots](docs/fights.gif)

You can fight against them, let them fight each other, watch how they learned, or keep training them.

## The robots

| Robot | Style | Special moves |
|---|---|---|
| **Hammer bot** (blue) | Slow and tough | Throws a hook that pulls you in, storms forward in a steam charge, flies on his jets |
| **Blade bot** (green) | Fast and close | Slides under attacks, his double jump is a flip that blocks everything |
| **Gun bot** (red) | Fights from far away | Freezes you with a flash of light, rolls and sprays shots around him |
| **Ring bot** (pink) | Floats and aims all around | Tornado, and a pirouette that goes right through you and lifts you up |

Every robot also has a quick attack, a heavy attack that can be charged, and a block.

## Play it (Windows)

1. Install [Python](https://www.python.org) 3.13 or newer.
2. Download this project (green **Code** button, then **Download ZIP**) and unpack it.
3. Double-click **setup.bat** once.
4. Double-click **play.bat**.

| Key | What it does |
|---|---|
| Arrows | Move, jump, duck |
| D / S | Quick attack / heavy attack (hold to charge) |
| A | Block |
| Space | Special move |
| Q / E | Spin in the air |
| 1 2 3 4 | Fight the hammer, blade, gun or ring bot |
| C | Change your own robot |
| B | Let both robots fight by themselves |
| Enter / Esc | Restart / quit |

**More moves**
- Down twice drops through a platform.
- Hammer bot: left or right twice and hold for the steam charge, up twice and hold to fly.
- Blade bot: jump again in the air for the shield flip.
- Gun bot: down + left or right rolls, hold D to spray shots.
- Ring bot: any arrow twice for a pirouette.

## Other things to try

| File | What it does |
|---|---|
| **watch.bat** | The trained robots fight each other |
| **replay.bat** | Saved fights from different steps of the training |
| **stats.bat** | Win rates of all robots, live while the training runs |
| **train.bat** | Continues the training, with a window that shows live fights |

Training also needs [PyTorch](https://pytorch.org/get-started/locally/). Install it into the project with `.venv\Scripts\python -m pip install torch`. A graphics card makes it faster, but it isn't required.

## How the learning works

- Every robot has its own small neural network. 15 times per second it gets 125 numbers, such as positions, speeds, health and shots, and picks its next action.
- The robots see their enemy 0.2 seconds late, so their reactions are about as fast as a human's.
- They learn with reinforcement learning (PPO) through self-play: a knockout is good, losing is bad, and running down the clock counts as bad too, so nobody runs away.
- All four learn at the same time, partly against older versions of each other, so they don't forget old tricks.

| File | What's inside |
|---|---|
| `arena.py` | The rules, and the stats of all robots |
| `play.py` | Graphics and controls |
| `brain.py` | What the robots see and how they decide |
| `fights.py`, `learner.py` | Training fights and learning |
| `recording.py`, `replay.py`, `live.py`, `stats.py` | Saving and watching fights, and win rates |
