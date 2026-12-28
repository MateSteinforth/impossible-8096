# IMPOSSIBLE/8096

A demo for the Commodore PET / CBM 8096: a 1 MHz 6502, no graphics chip, no bitmap, no custom font.
Everything on screen is made of the letters in the character ROM.

**[▶ Watch the video on YouTube](https://youtu.be/9MhxWg-Btx4)** (one minute, 60 fps, with sound)

[![Six scenes from the demo](docs/scenes.png)](https://youtu.be/9MhxWg-Btx4)

## Also here: DOOM for the PET 8096

A playable Doom-style shooter for the same machine, with angled walls, stairs, windows, monsters, doors and a shotgun,
drawn with ROM characters on the normal text screen. It is a new game with its own level and art.

**[▶ Watch the DOOM video on YouTube](https://youtu.be/mahm3BY9gA4)** · **[Get the game and its source on the `doom` branch](https://github.com/MateSteinforth/impossible-8096/tree/doom)**

[![Six scenes from DOOM for the PET 8096](docs/doom.png)](https://youtu.be/mahm3BY9gA4)

## Run it

You need [VICE](https://vice-emu.sourceforge.io/) 3.10. The demo loops after about a minute.

```
xpet -model 8096 -autostartprgmode 1 -autostart impossible.prg
```

It is developed in VICE. The first version was [tried on a real 8296](https://www.youtube.com/watch?v=a9rpyO2wbW4) and
showed only part of each effect. This version is changed to fix that, but **has not been confirmed on real hardware
yet**. It reprograms the video chip on every scanline, far outside its normal video timing, so try it on a real monitor
at your own risk.

### What went wrong on the real machine

- **One-line effects:** the vertical adjust register was cleared while the adjust was running. VICE does not mind, but a
  UM6845R-type chip then never resets its row counter: 136 of 160 lines are lost and there is a second vsync.
- **Cube:** its 38-row frame passed the vsync row, so the monitor started a new picture halfway.
- **Rows of `@`:** the 8296 uses scanline address line RA4 as a RAM address line, so rows taller than 16 lines show other
  memory.
- **Chessboard:** the 8296 cannot invert the picture through the start address, so the squares were missing.

The rules that avoid all this are at the top of `build.py`.

## What you see

| Effect | How |
| --- | --- |
| Twisting bar | every scanline is a complete frame of the 6545 video chip, with its own start address |
| Rolling chessboard world | 36 rows of letters, one chosen for each scanline |
| Three braided tubes | the same trick, with precalculated slices |
| **Real shaded 3D cube** | rotated, projected, lit and filled live: about 27 new images a second |
| Spinning, squashing ball | precalculated into the extra 64K at the start |
| Three-layer checkerboard flight | 640 pixels wide, 60 fps, streamed through the 8096 bank switch, with a moving goal |
| Kefrens bars | one row of text, rewritten 158 times a frame, 50 cycles each |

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
