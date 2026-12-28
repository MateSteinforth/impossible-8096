# IMPOSSIBLE/8096

A demo for the Commodore PET / CBM 8096: a 1 MHz 6502, no graphics chip, no bitmap, no custom font.
Everything on screen is made of the letters in the character ROM.

**[▶ Watch the video on YouTube](https://youtu.be/9MhxWg-Btx4)** (one minute, 60 fps, with sound)

[![Six scenes from the demo](docs/scenes.png)](https://youtu.be/9MhxWg-Btx4)

## Download

Each version is one `.prg` file. Click to download it; you need nothing else from this page.

| Version | Direct download | For |
| --- | --- | --- |
| **IMPOSSIBLE/8096** | [⬇ impossible-8096.prg](https://github.com/MateSteinforth/impossible-8096/releases/download/impossible-8096-1.0/impossible-8096.prg) | the VICE emulator, as in the video |
| **IMPOSSIBLE for the 8296** (beta) | [⬇ impossible-8296.prg](https://github.com/MateSteinforth/impossible-8096/releases/download/impossible-8296-beta1/impossible-8296.prg) | a real 8296, and the one to try first on any real machine; not yet confirmed on one. [What was changed](https://github.com/MateSteinforth/impossible-8096/tree/real-hardware#what-went-wrong-on-the-real-machine-and-what-was-done) |
| **DOOM for the PET 8096** | [⬇ doom-8096.prg](https://github.com/MateSteinforth/impossible-8096/releases/download/doom-1.0/doom-8096.prg) | the VICE emulator, not tested on a real machine |

## Also here: DOOM for the PET 8096

A playable Doom-style shooter for the same machine, with angled walls, stairs, windows, monsters, doors and a shotgun,
drawn with ROM characters on the normal text screen. It is a new game with its own level and art.

**[▶ Watch the DOOM video on YouTube](https://youtu.be/mahm3BY9gA4)** · **[Get the game and its source on the `doom` branch](https://github.com/MateSteinforth/impossible-8096/tree/doom)**

[![Six scenes from DOOM for the PET 8096](docs/doom.png)](https://youtu.be/mahm3BY9gA4)

## Run it

You need [VICE](https://vice-emu.sourceforge.io/) 3.10. The demo loops after about a minute.

```
xpet -model 8096 -autostartprgmode 1 -autostart impossible-8096.prg
```

Use this version in VICE. On [a real 8296](https://www.youtube.com/watch?v=a9rpyO2wbW4) it shows only part of each effect;
the [version for the 8296](https://github.com/MateSteinforth/impossible-8096/tree/real-hardware) is meant to fix that. Both reprogram the video chip on
every scanline, far outside its normal video timing, so try them on a real monitor at your own risk.

## What you see

| Effect | How |
| --- | --- |
| Twisting bar | every scanline is a complete frame of the 6545 video chip, with its own start address |
| Rolling chessboard world | 36 rows of letters, one chosen for each scanline |
| Three braided tubes | the same trick, with precalculated slices |
| **Real shaded 3D cube** | rotated, projected, lit and filled live: about 27 new images a second |
| Spinning, squashing ball | precalculated into the extra 64K at the start |
| Three-layer checkerboard flight | 640 pixels wide, 60 fps, streamed through the 8096 bank switch, with a moving goal |
| Kefrens bars | one row of text, rewritten 159 times a frame, 50 cycles each |

### The cube

For each new image the 6502 rotates the cube around three axes, applies perspective, drops the hidden faces, works out
the light on the visible ones, walks the edges and fills the spans. Only small tables (sine, squares, reciprocals,
perspective scale, dither characters) are precalculated. There are five brightness levels, picked from the ROM
characters whose top two pixel rows are 12, 25, 50, 75 and 100% lit.

## Build it

```
python3 build.py     # writes impossible.prg and impossible.lbl
python3 record.py    # records the video, frame by frame, through VICE's binary monitor (needs ffmpeg)
```

`build.py` holds the 6502 source and generates its tables; `asm6502.py` is the small assembler it uses. No Python
packages are needed. It reads the PET character ROM from the VICE install, so adjust the path at the top if yours is
somewhere else. `v1/` is the first version of the demo.

Made with [Claude Code](https://claude.com/claude-code).
