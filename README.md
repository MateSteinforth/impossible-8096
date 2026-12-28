# IMPOSSIBLE/8096

A demo for the Commodore PET / CBM 8096: a 1 MHz 6502, no graphics chip, no bitmap, no custom font.
Everything on screen is made of the letters in the character ROM.

**[▶ Watch the video on YouTube](https://youtu.be/9MhxWg-Btx4)** (one minute, 60 fps, with sound)

[![Six scenes from the demo](docs/scenes.png)](https://youtu.be/9MhxWg-Btx4)

## Download

Each version is one `.prg` file. Click to download it; you need nothing else from this page.

| Version | Direct download | For |
| --- | --- | --- |
| **IMPOSSIBLE/8096** | [⬇ impossible-8096.prg](https://github.com/MateSteinforth/impossible-8096/releases/download/impossible-8096-1.1/impossible-8096.prg) | the 8096 and 8296, real or in the VICE emulator. [Runs on a real 8096](https://imgur.com/a/yYzRL27); not yet confirmed on a real 8296 |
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

For an 8296, use `-model 8296`. The same file runs on both.

It has been [filmed on a real CBM 8096](https://imgur.com/a/yYzRL27), where all the effects show. It reprograms the video chip on every scanline, far
outside its normal video timing, so try it on a real monitor at your own risk.

### What went wrong on the real machine, and what was done

[Version 1.0](https://github.com/MateSteinforth/impossible-8096/releases/tag/impossible-8096-1.0) was made in VICE only. On [a real 8296](https://www.youtube.com/watch?v=a9rpyO2wbW4) it showed only part of each effect.
Version 1.1 fixes these problems:

| On the real 8296 | Cause | Fix |
| --- | --- | --- |
| Only a strip of the one-line effects | The vertical adjust register R5 was cleared while the adjust was running. VICE does not mind, but a UM6845R-type chip then never resets its row counter: 136 of 160 lines are lost and there is a second vsync. | R5 is always 0. R4 and R9 switch to one-line frames on effect line 0, while both counters are 0. |
| Cube torn in two | Its 38-row frame passed the vsync row, so the monitor started a new picture halfway. | The vsync row is out of reach except in the caption frame. |
| No captions under the cube | The start address changed during the first row, and a UM6845R reads it again on every scanline of that row. | It no longer changes there. |
| Rows of `@` | The 8296 uses scanline address line RA4 as a RAM address line, so rows taller than 16 lines show other memory. | No row is taller than 8 lines. |
| Chessboard without squares | The 8296 cannot invert the picture through the start address. | The demo detects an 8296 and puts inverted rows on a second screen page. |

A frame is now 336 lines instead of 333, so the demo runs at 59.5 Hz instead of 60. The captions are one row lower, and
the Kefrens bars rewrite their row 158 times instead of 159.

The chip type is a conclusion from the video, not something read off the board. To check it, the register writes of
both versions were replayed through a model of the UM6845R: the old one loses the same lines as in the video, the new
one is clean for a full loop. It is also clean in a model of the HD6845S and in VICE.

If you try it on a real machine, please [open an issue](https://github.com/MateSteinforth/impossible-8096/issues) and say how it went, if possible with the part number of
the video chip (6545 or 6845).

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
