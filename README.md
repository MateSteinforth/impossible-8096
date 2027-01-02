# DOOM for the Seiko Ruputer (MN10200 / Aurex2)

A native **Seiko Ruputer** (MN10200, 102×64 monochrome LCD) port of DOOM from this repo, built for [Aurex2](https://github.com/matching/Aurex2).

![DOOM on the Seiko Ruputer](docs/doom-ruputer.gif)

- **Executable:** `doom.exf` (11,200 bytes, `load=0x040000`, `entry=0x040000`)
- **Build:** `python3 build_ruputer.py` (uses `asm_mn10200.py` and `level.py`)
- **Simulate / Record:** `python3 ruputer_sim.py` / `python3 record_ruputer.py` (~102k cycles/frame, ~36 FPS at 3.6864 MHz)

| Action | Ruputer Key |
| --- | --- |
| Walk | Up / Down |
| Turn | Left / Right |
| Sidestep | Hold **C** + Left / Right |
| Fire | **B** |
| Use / Open door | **C** |
| Toggle automap | **D** |
| Restart (on game over / win) | **A** / **B** |

---

# DOOM for the Commodore PET 8096

A Doom-style 3D shooter for the Commodore PET / CBM 8096: a 1 MHz 6502, no graphics chip, no bitmap, no custom font.
Everything on screen is made of the letters in the character ROM. The view is 48x18 characters, and it runs at up to
25 pictures a second.

**[▶ Watch the video on YouTube](https://youtu.be/w-Fevyut1A4)** (the whole level in two minutes, with sound; it still shows the walls and the gun of the version before)

[![Six scenes from the game](docs/doom.png)](https://youtu.be/w-Fevyut1A4)

[The first version](https://youtu.be/mahm3BY9gA4) had 80 columns, but only 6 pictures a second.

This is a new game written from scratch in 6502 assembly. The level, graphics and sounds are original, and it contains
no code or data from id Software's DOOM. The head in the status bar is set by hand from ROM characters, too. It is a fan project and has no connection to id Software.

## Run it

You need [VICE](https://vice-emu.sourceforge.io/) 3.10.

```
xpet -model 8096 -autostartprgmode 1 -autostart doom.prg
```

| Action | Letter keys | Number pad |
| --- | --- | --- |
| Walk | W / S | 8 / 2 |
| Turn | A / D | 4 / 6 |
| Sidestep | Q / E | |
| Fire, open doors, press the exit switch | Space | 0 |
| Open doors, press the exit switch | Return | |

Doors, monsters and items carry their names (DOOR, KEY DOOR, EXIT, GUARD, IMP, BOSS, MED, SHELL, ARMOR, KEY), or just the first
letter when they are far away. Find the key, open the locked door, get past the big one and press the switch. There is one secret.

It has only been tested in VICE, not on a real 8096.

### Joysticks

Atari-style sticks on the user port work in both common wirings, the ones
[Stupid PET Tricks](https://www.bit-zeal.com/) describes. The game finds out by itself which one it is: start with the fire button.

| Wiring | VICE | |
| --- | --- | --- |
| One stick (as for Space Invaders) | `-userportdevice 25 -extrajoydev1 1` | up/down walk, left/right turn |
| Two sticks | `-userportdevice 4 -extrajoydev1 1 -extrajoydev2 2` | the stick that starts the game walks and turns, the other one sidesteps |

The numbers after `-extrajoydev` say what moves the stick: 1 is the number pad of your keyboard, 2 and 3 are the key sets from the
settings of VICE, 4 and up are real joysticks.

## How it works

- **Portal renderer.** The level is 29 convex sectors with their own floor and ceiling heights, joined by 33 portals.
  Sectors are drawn front to back, each clipped to the window it is seen through, so walls at any angle, stairs, ledges
  and windows all work.
- **Perspective without arithmetic.** Across a flat wall, 1/distance is `(cos a + x sin a) / d`. A table holds the
  logarithm of the upper part for 191 angles and 48 columns, so a column costs one lookup, and a second one turns the
  logarithm into the place of the edge, to an eighth of a character. All corners of the level are kept turned by each of
  64 angles; only the player's own position is turned while playing. The tables fill most of the 64K that make a PET an 8096.
- **Outlines and sun.** Walls are drawn as outlines, to an eighth of a character, and so are the openings in them. Only walls that face
  the sun are solid, always the same side of the level, which also tells where you are looking. Tiles, bricks and panels show up right in
  front of a wall, horizontal lines are always a door. Every end of a wall is a vertical line, and long walls have one in the middle, too:
  the two ends as seen by the player, added up, lie in the same column as the middle, so this needs no more corners.
- **Slanted lines.** On the screen the edge of a wall is a straight line, and its slope follows from the angle and the distance. Where it
  is steep, the program changes the table of edge characters in the loop for just this wall, so that strokes like `/` and flat lines join up
  to one line without gaps. There is a table for each of four slopes and two directions.
- **Sprites.** Items, fireballs and everything close are scaled from one picture. Imps, guards and the boss have a picture of their own
  for each height from 2 to 8 rows, because horns, eyes and helmets get lost when a small picture is made by leaving out rows.
  A search finds the proportions that ROM characters can show best at each size.
- **Two characters in one cell.** The head of the nearest monster gets twice the rows: between the fourth and the fifth line of a row, in
  the 51 cycles from behind the beam to before it comes back, an interrupt replaces its characters, so the upper and the lower half of a
  cell come from different ones. Only cells that can really be seen take part. This costs 0.1 to 0.2 pictures a second.
- **The gun** works the same way: its lower three rows have two characters to a cell, which makes the slanted edges of the barrels twice as
  fine. The code that draws and changes it is written at the start, for five pictures on two pages: at rest, swaying to both sides, shot
  and kicked back.
- **Racing the beam.** The screen memory of 2K holds two pages of 48x18 characters for the view and a status bar of 48x6. The view
  takes 144 of the 392 lines of a video frame. Once the beam has passed line 92, the next picture can be started on the page that is
  still being shown: clearing it is faster than the beam and never overtakes it. A new page counts if it is ready before the frame
  begins, not before the vertical sync 104 lines earlier.
- **Finer status bar.** Below the view the video chip is told to begin another picture, with rows of four lines instead of eight.
  They show only the upper half of each character: twice as many rows, and about 180 different pieces to build the numbers and the
  head from. The head looks around, fires, gets hurt and dies. All of this takes five short interrupts per video frame and costs
  less than one percent of the speed; the head of a monster needs up to three more, and the gun three. The third picture in every frame is an
  empty one that VICE needs to find the right place for the others.
- **DOOM, WOOD, MOOD.** The logo melts from one word into the next, column by column. It starts at once and runs in the interrupt
  while the tables are still being calculated.
- **Generated code.** Clearing the view and drawing the gun are long rows of `STA`, written into the extra memory at the start.
  The loops that draw the columns for the second page are made from those for the first one.
- **Less detail when it gets late.** If pictures are late again and again, walls behind openings are drawn in every other column and
  copied to the next one, for 16 pictures at a time. Walls seen directly stay sharp, and along steep edges the copied columns are put right
  afterwards, so that lines still join up. Never while the player stands still.
- **Speed.** About 23 pictures a second on average over the whole level. 83% take two video frames (25 a second, the upper limit),
  nearly all others three (16.7). About 60% of the pictures have some coarser walls. Tables and code take about eight seconds to
  set up after loading.

## Build it

```
python3 build.py             # writes doom.prg and doom.lbl
python3 bot.py               # plays the level from start to exit with key presses only
python3 fuzz.py 1            # random keys; checks that nothing leaves the level (the number is the seed)
python3 record.py out.mp4    # records a playthrough by bot.py (needs ffmpeg)
python3 inputs.py            # every key and both kinds of joysticks, in the simulator
python3 hudtest.py           # every number and face in the status bar, in the simulator
python3 scene.py out.png     # imp, guard and boss at five distances, as the beam shows them (needs ffmpeg)
python3 tune.py              # searches the proportions of the monsters again (needs a C compiler)
python3 bench.py             # where the cycles go, over a whole playthrough in the simulator
SIM=1 python3 bot.py         # bot.py and fuzz.py also run in the simulator, much faster than in VICE
```

| File | What |
| --- | --- |
| `engine.s` | 3D renderer |
| `columns.py` | generates the loops that draw the wall columns |
| `game.s` | main loop, title, movement, collisions |
| `start.s` | writes the code for the gun, for clearing and for copying at the start |
| `things.s` | sprites, monsters, weapon, doors, status bar, sound |
| `logo.s`, `words.py` | the melting logo and its letters |
| `hud.py`, `faces.py` | the numbers and heads of the status bar |
| `level.py`, `art.py` | the map and the graphics |
| `gun.py` | the gun and its flash |
| `monsters.py`, `tune.py`, `tune.c` | the monsters in all sizes, and the search for their proportions |
| `pack.py` | packs the graphics for the load image |
| `build.py`, `asm6502.py` | tables, macros and the small assembler |
| `t.py`, `prof.py` | test driver for VICE and a profiler |
| `sim.c`, `sim.py` | cycle-exact simulator of the parts of an 8096 the game uses; with the video chip line by line; also finds pictures torn by the beam and heads changed at the wrong moment (needs a C compiler) |
| `bench.py`, `poses.py` | cycles per phase, per routine and for a fixed set of views |

No Python packages are needed. The scripts expect VICE in `/Applications`; adjust the path in `t.py` if yours is
somewhere else.

Made with [Claude Code](https://claude.com/claude-code). The demo this grew out of is on the
[main branch](https://github.com/MateSteinforth/impossible-8096).
