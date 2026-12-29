# Robo Arena

A 2D fighting game with ten robots that **teach themselves to fight**. Nobody programmed their tactics: they fight each other again and again and learn from winning and losing. So far they have trained for about 70 hours and made more than 2 billion decisions. The oven bot is the newest one.

![Five fights between the trained robots](docs/fights.gif)

You can fight against them, let them fight each other, watch how they learned, or keep training them.

## The robots

| Robot | Style | Special moves |
|---|---|---|
| **Hammer bot** (blue) | Slow and tough | Throws a hook that pulls you in, storms forward in a steam charge, flies on his jets |
| **Blade bot** (green) | Fast and close | Slides under attacks and right through blocks, his double jump is a flip that blocks everything |
| **Gun bot** (red) | Fights from far away | A flash of light turns you to stone, rolls and sprays shots around him |
| **Ring bot** (pink) | Floats and aims all around | Tornado, and a pirouette that goes right through you and knocks you over |
| **Ninja bot** (poison green) | Quick and tricky | Throws his sais right through you and teleports to them, climbs walls, drops a cloud of poison and turns into one himself to get away |
| **Knight bot** (yellow) | Slow hits, wild rides | Spins up his wheel, races over walls and ceiling and runs his lance through you, whirls around |
| **Squid bot** (violet) | Floats on water, keeps you busy from afar | Rises on his water jets, sprays ink that glues you to the ground, traps you in a bubble, surfs on a wave |
| **Old bot** (stone gray) | Slow old wizard, overgrown with moss | His magic ball follows you, small shots gather above him and then fly at you, thorny vines burst out of his back, rolls on and on like a boulder |
| **Boxer bot** (copper) | Heavy hitter on a big steel spring | Shoots out steel balls on springs, squeezes his spring and jumps higher than anybody, slams down on his iron foot, punches so fast that flames shoot out |
| **Oven bot** (black, red lid) | Sets everything on fire | Throws coal and blows it up, rides on his own explosions, slides on oil, blows wind full of oil that turns into a flamethrower |

Every robot also has a quick attack, a heavy attack that can be charged, and a block. A block keeps off 80% of the damage while its energy lasts. A fully charged attack empties the shield at once, and it takes over a second to come back.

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
| 1 2 3 4 5 6 7 8 9 | Fight the hammer, blade, gun, ring, ninja, knight, squid, old or boxer bot, and 0 the oven bot. Again: he stands still to practice, once more: he blocks |
| C | Change your own robot |
| B | Let both robots fight by themselves |
| F11 | Full screen and back, also in the other windows with fights |
| V | In full screen: win rates next to the fight, or only the fight |
| Enter / Esc | Restart / quit |

**More moves**
- Down twice drops through a platform. In the air, holding down falls right through it.
- Hammer bot: left or right twice and hold for the steam charge, up twice and hold to fly. Space throws the hook.
- Blade bot: jump again in the air for the shield flip.
- Gun bot: down + left or right rolls, and he sprays shots all around by himself.
- Ring bot: any arrow twice for a pirouette.
- Ninja bot: hold and release S to throw a sai, down twice teleports to it. Whoever it hits is marked, and the next D hits him harder. Jump against a side wall to climb it. Space drops the poison cloud.
- Knight bot: down spins up the wheel, down again races off, also up walls and along the ceiling. Fast enough, he runs his lance through you. Space is the whirl.
- Squid bot: hold up to rise. Hold down + left or right and let go to surf on a wave. S traps you in a bubble, Space sprays ink.
- Old bot: D summons three small shots, S throws the magic ball, longer makes it bigger. Down + left or right rolls like a boulder until you press down again. Space lets the vines grow.
- Boxer bot: he jumps with down instead of up, and the longer you hold it, the higher. Up dodges on the spot, left or right twice is a quick step. S shoots his steel ball, in the air it slams him down on his foot. Space is the row of flaming punches.
- Oven bot: S throws coal, longer throws it farther, and S again blows it up as soon as it glows. Left or right twice slides on oil. Hold Space to blow oily wind. The sparks of D set oil on fire, and wind through fire is a flamethrower.

## Other things to try

| File | What it does |
|---|---|
| **watch.bat** | The trained robots fight each other |
| **replay.bat** | Saved fights from different steps of the training |
| **stats.bat** | Win rates of all robots, live while the training runs |
| **train.bat** | Continues the training, with a window that shows live fights |
| **phone.bat** | Shows the live window on your phone in the same Wi-Fi, only for watching (Windows) |

Training also needs [PyTorch](https://pytorch.org/get-started/locally/). Install it into the project with `.venv\Scripts\python -m pip install torch`. A graphics card makes it faster, but it isn't required.

## How the learning works

- Every robot has its own small neural network. 15 times per second it gets 279 numbers, such as positions, speeds, health and shots, and picks its next action.
- The robots see their enemy 0.2 seconds late, so their reactions are about as fast as a human's.
- They learn with reinforcement learning (PPO) through self-play: a knockout is good, losing is bad, and running down the clock counts as bad too, so nobody runs away.
- All of them learn at the same time, partly against older versions of each other, so they don't forget old tricks.

| File | What's inside |
|---|---|
| `arena.py` | The rules, and the stats of all robots |
| `play.py` | Graphics and controls |
| `brain.py` | What the robots see and how they decide |
| `fights.py`, `learner.py` | Training fights and learning |
| `recording.py`, `replay.py`, `live.py`, `stats.py` | Saving and watching fights, and win rates |
| `phone.py` | Sends pictures of the live window to a phone |
