# Robo Arena

A 2D fighting game with ten robots that **teach themselves to fight**. Nobody programmed their tactics: they fight each other again and again and learn from winning and losing. So far they have trained for about 70 hours and made more than 2 billion decisions. The oven bot is the newest one.

![Five fights between the trained robots](docs/fights.gif)

You can fight against them, let them fight each other, watch how they learned, or keep training them.

## The robots

Every robot has a quick attack (**D**), a heavy attack that can be charged (**S**), a block (**A**) and a special move (**Space**). A block keeps off 80% of the damage while its energy lasts, but a fully charged attack empties the shield at once.

| Robot | Style | Moveset |
|---|---|---|
| **Hammer bot** (blue) | Slow and tough | **Space** throws a hook that pulls you in. Left or right twice and hold: a steam charge. He takes only half the damage, and hits do not stop him. Up twice and hold: he flies on his jets with the same steam. |
| **Blade bot** (green) | Fast and close | **Space** is a slide that trips you, under attacks and right through blocks. Jump again in the air: a flip that blocks everything. |
| **Gun bot** (red) | Fights from far away | **Space** is a flash of light that turns you to stone if you look at it. Down + left or right: he rolls and sprays shots around him. |
| **Ring bot** (pink) | Floats and aims all around | **Space** is a tornado. Any arrow twice: a pirouette that goes right through you and knocks you over. |
| **Ninja bot** (poison green) | Quick and tricky | **S** throws a sai. It marks you, and the next **D** goes through your block. Down twice: he teleports to the sai. **Space** drops a cloud of poison that no block stops. He turns into one himself, and nothing can hit him. He can climb the side walls. |
| **Knight bot** (yellow) | Slow hits, wild rides | Down spins up his wheel, down again races off, also up walls and along the ceiling. When he is fast, his lance goes right through you. He can keep his shield up while he drives, races and charges **S**. **Space** is a whirl that knocks shots away, and nothing can stop it. |
| **Squid bot** (violet) | Floats on water, keeps you busy from afar | Hold up: she rises on her water jets. Hold down + left or right and let go: she surfs on a wave. **S** traps you in a bubble. **Space** sprays ink that glues you to the ground: you get slow and can not dash. |
| **Old bot** (stone gray) | Slow old wizard, overgrown with moss | **S** is a magic ball that follows you. Down + left or right: he rolls on and on like a boulder, down again stops. **Space** lets thorny vines burst out of his back. They pull you in and block shots, and nothing can stop them. |
| **Boxer bot** (copper) | Heavy hitter on a big steel spring | He jumps with down: hold it to load his spring, and he jumps higher than anybody. Up dodges, left or right twice is a quick step, and nothing can hit him meanwhile. **S** shoots out a steel ball, in the air he stomps you into the ground. **Space** punches so fast that flames shoot out. They stun you and destroy shots. |
| **Oven bot** (black, red lid) | Sets everything on fire | **S** throws coal, and **S** again blows it up once it glows. In the air the explosion carries him. Left or right twice: he slides on oil, and the sparks of **D** set it on fire. **Space** blows wind full of oil, and through fire it becomes a flamethrower. |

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

Down twice drops through a platform. In the air, holding down falls right through it.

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
