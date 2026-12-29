# Robo Arena

A 2D fighting game with nine robots that **teach themselves to fight**. Nobody programmed their tactics: the first four fought more than 640,000 matches against each other and learned from winning and losing. The ninja, the knight, the squid and the old bot came later. The squid and the old bot are brand new, so they are still learning the basics. The spring bot is the newest one and has only just started to learn.

![Four fights between the trained robots](docs/fights.gif)

You can fight against them, let them fight each other, watch how they learned, or keep training them.

## The robots

| Robot | Style | Special moves |
|---|---|---|
| **Hammer bot** (blue) | Slow and tough | Throws a hook that pulls you in, storms forward in a steam charge, flies on his jets |
| **Blade bot** (green) | Fast and close | Slides under attacks and right through blocks, his double jump is a flip that blocks everything |
| **Gun bot** (red) | Fights from far away | A flash of light hurts you and freezes you if you look at it (a block keeps it off), rolls and sprays shots around him |
| **Ring bot** (pink) | Floats and aims all around | Tornado, and a pirouette that goes right through you and knocks you over |
| **Ninja bot** (poison green) | Quick and tricky | Throws his sais right through you and teleports to them, climbs walls, drops a cloud of poison and turns into one himself to get away |
| **Knight bot** (yellow) | Slow hits, wild rides | Spins up his wheel, races over walls and ceiling and runs his lance through you, whirls around |
| **Squid bot** (violet) | Floats on water, keeps you busy from afar | Rises on his water jets, sprays ink that glues you to the ground, traps you in a bubble, surfs on a wave |
| **Old bot** (stone gray) | Slow old wizard, overgrown with moss | His magic ball follows you, small shots gather above him and then fly at you, thorny vines burst out of his back, rolls on and on like a boulder |
| **Boxer bot** (copper) | Heavy hitter on a big steel spring | Shoots out steel balls on springs, squeezes his spring and jumps higher than anybody, slams down on his iron foot, punches so fast that flames shoot out |
| **Oven bot** (black, red lid) | New | Heavy throws a lump of coal in an arc: the longer you hold it, the higher and farther. Heavy again blows it up and throws the enemy away, but not before it glows, half a second after the throw. If he is that close himself, it costs him 4 health, less if he blocks, and he can blow it up while he blocks. On the ground it only shoves him, but in the air he rides the explosion and can do everything on the way. The next one is ready 0.8 seconds after the explosion. Just a tap lets the coal drop in front of him, so he can jump over it and blow it up below him. Both robots can hit the coal away, and it bounces off them, off the walls and off the ceiling. Sparks and fire light it, and it blows up a moment later. Stab is a quick hit, and its sparks light everything around him: oil on the ground and in the air, coal, and robots covered in oil. After that it has no sparks for 3 seconds: his head is dark, gets brighter, and blinks when they are ready. Hold special: wind full of oil, again 5 seconds after it has stopped, while he holds it but not for long, that pushes you away and sticks to you, so you catch fire easily. It blows where his body points, so he can aim it by turning in the air. He can walk, jump and blow up his coal meanwhile, and only the hook and turning to stone stop it. Through flames it becomes a flamethrower. It pushes his coal along, and the oily coal explodes bigger. Left or right twice, he slides and leaves a trail of oil, which sparks or an explosion set on fire. In the air the oil drips down to the ground. He can hit and throw while he slides, and a jump out of the slide keeps its speed and goes on dripping oil. A block lets a fifth of the fire damage through, and a robot that is burning goes on burning. A blocked explosion takes half of the shield and still pushes. He is new, so he gets more practice than the others |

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
- Hammer bot: left or right twice and hold for the steam charge, up twice and hold to fly. Both use the same steam: it lasts 2.5 seconds, and 3 seconds after it is over he has new steam. Space throws the hook. It stops everything it catches except the old bot's vines and the knight bot's whirl, and no block helps, but a flip, a whirl, vines or flames knock it away like any other shot. While he throws it he can be knocked over or carried away, but only turning to stone stops the hook.
- Blade bot: jump again in the air for the shield flip.
- Gun bot: down + left or right rolls, and he sprays shots all around by himself.
- Ring bot: any arrow twice for a pirouette.
- Ninja bot: hold and release S to throw a sai (he has two). Whoever it hits is marked for 2 seconds, and the blade glows red: the next D with it reaches farther, pushes him away, makes him bleed, and no block helps against it. Press down twice to teleport to the one you threw first (what you press on the way happens as soon as you arrive). Jump against a side wall to hold on, up and down to climb, away from the wall to let go, together with up to jump off.
- Knight bot: he can block while he drives, spins up, races, and while he charges S. The shield is down while he hits. Down spins up the wheel, down again races off (jump instead: through the air). Fast enough he runs the lance through you and rides up walls and along the ceiling, until he is out of breath. Up or down on a wall or the ceiling: he lets go. Up jumps on the ground, holding the other direction brakes.
- Squid bot: hold up to rise until the tank is empty. Hold down + left or right and let go to surf on a wave, longer makes it bigger. Up flies on it, the other direction gets off and sends it on alone. S traps you in a bubble, much longer with more charge, and then it also flies farther. Space sprays ink. She can be knocked over or held meanwhile, but only the hook and turning to stone stop the ink. Whoever is glued walks, jumps and attacks slower.
- Old bot: D hits whoever is close with his staff and summons three small shots that hover for a moment and then fly at the enemy. S shoots a magic ball that follows him, less and less the longer it flies, even if you throw it away from him: then he swings it around on a string of light. Also, the longer you hold it the bigger it is and the longer it lasts. Down + left or right curls up with a shock wave that pushes away whoever is close and knocks shots out of the air, and then he rolls like a boulder until you press down again: the arrows turn around and jump, and he rolls right through the enemy and knocks him over, harder when he is fast. Space lets thorny vines grow out of his back that lash all around, and nothing can stop that. He can use D and S meanwhile, but he can not jump; the last lash hits hardest, stuns and throws the enemy away.
- Boxer bot: he jumps with down instead of up. A tap is a normal jump. If you hold it, he squeezes his spring and jumps when you let go, the longer the higher, and with left or right also far. He can do nothing else while he holds it. Up is a quick dodge on the spot: nothing can hit him for a moment, and it also ends the squeezing. Left or right twice is a quick, ducked boxer's step, once per jump also in the air, and nothing can hit him during it. The last button you press on the way happens right after it. It also works out of a block, which goes on right after it. A step backwards leaves the shield pointing forward. He can also step while he charges S, but then the charge is gone. S shoots his steel ball far out, with a full charge it is his hardest hit, but it takes a moment until it is back. D in the air: he spins around with both arms stretched out and hits everybody around him. S in the air: he slams down and can steer with left and right, hits hurt him but do not stop him, rams whoever is below him into the ground for 1.5 seconds, even a hammer bot during his D or his hook, but the hook still goes through (a hit gets him out earlier, and a block does not help against it) and sends a wave along the ground that you can jump over, wider and stronger the higher he was, and weaker the farther away you are. If he does not land right on top of somebody, his foot is stuck for a moment. Space: his balls heat up, and then he punches so fast that flames shoot far out. Whoever they hit is stunned until the last punch throws him away. A steaming hammer bot or a riding knight bot, even behind his shield, slows down in them until he stands still. They destroy shots from the front, too. In the air he hovers meanwhile. Attacks do not stop him, but the flash of light does. He cannot turn around meanwhile, so get behind him, or block it. Afterwards he has to cool down for a moment.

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

- Every robot has its own small neural network. 15 times per second it gets 214 numbers, such as positions, speeds, health and shots, and picks its next action.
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
