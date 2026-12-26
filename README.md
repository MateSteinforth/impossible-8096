# DOOM for the Commodore PET 8096

A Doom-style 3D shooter for the Commodore PET / CBM 8096: a 1 MHz 6502, no graphics chip, no bitmap, no custom font.
Everything on screen is made of the letters in the character ROM, on the normal 80x25 text screen.

**[▶ Watch the video on YouTube](https://youtu.be/mahm3BY9gA4)** (the whole level in under three minutes, with sound)

[![Six scenes from the game](docs/doom.png)](https://youtu.be/mahm3BY9gA4)

This is a new game written from scratch in 6502 assembly. The level, graphics and sounds are original, and it contains
no code or data from id Software's DOOM. It is a fan project and has no connection to id Software.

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
| Fire | Space | 0 |
| Open doors, press the exit switch | Return | |

Find the key, open the locked door, get past the big one and press the switch. There is one secret.

It has only been tested in VICE, not on a real 8096.

## How it works

- **Portal renderer.** The level is 29 convex sectors with their own floor and ceiling heights, joined by 33 portals.
  Sectors are drawn front to back, each clipped to the window it is seen through, so walls at any angle, stairs, ledges
  and windows all work.
- **Perspective.** Table-based 8x8 multiplication does the rotation and projection. Wall edges are placed to an eighth
  of a character with the thin line characters in the ROM.
- **Light.** Walls get darker with distance, in four steps of ROM characters.
- **Sprites.** Monsters, items and fireballs are scaled and clipped against the walls in front of them.
- **Speed.** About 6 frames a second on average, 10 in simple views and 2 to 3 in the busiest moments.

## Build it

```
python3 build.py             # writes doom.prg and doom.lbl
python3 bot.py               # plays the level from start to exit with key presses only
python3 fuzz.py 1            # random keys; checks that nothing leaves the level (the number is the seed)
python3 record.py out.mp4    # records a playthrough by bot.py (needs ffmpeg)
```

| File | What |
| --- | --- |
| `engine.s` | 3D renderer |
| `game.s` | main loop, title, movement, collisions |
| `things.s` | sprites, monsters, weapon, doors, status bar, sound |
| `level.py`, `art.py` | the map and the graphics |
| `build.py`, `asm6502.py` | tables, macros and the small assembler |
| `t.py`, `prof.py` | test driver for VICE and a profiler |

No Python packages are needed. The scripts expect VICE in `/Applications`; adjust the path in `t.py` if yours is
somewhere else.

Made with [Claude Code](https://claude.com/claude-code). The demo this grew out of is on the
[main branch](https://github.com/MateSteinforth/impossible-8096).
