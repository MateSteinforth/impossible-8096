# IMPOSSIBLE/8096

A demo for the Commodore PET / CBM 8096: a 1 MHz 6502, no graphics chip, no bitmap, no custom font.
Everything on screen is made of the letters in the character ROM.

**[▶ Watch the video on YouTube](https://youtu.be/9MhxWg-Btx4)** (one minute, 60 fps, with sound)

[![Six scenes from the demo](docs/scenes.png)](https://youtu.be/9MhxWg-Btx4)

## Download

Each one is a single `.prg` file. Click to download it; you need nothing else from this page.

| Demo or game | Direct download | For |
| --- | --- | --- |
| **IMPOSSIBLE/8096** | [⬇ impossible-8096.prg](https://github.com/MateSteinforth/impossible-8096/releases/download/impossible-8096-1.1/impossible-8096.prg) | a real 8096 ([see it running](https://imgur.com/a/yYzRL27)) and the VICE emulator |
| **DOOM for the PET 8096** | [⬇ doom.prg](https://github.com/MateSteinforth/impossible-8096/raw/doom/doom.prg) | the VICE emulator, not tested on a real machine |
| **SLIPSTREAM** | [⬇ slipstream.prg](https://github.com/MateSteinforth/impossible-8096/raw/slipstream/slipstream/slipstream.prg) | the VICE emulator, not tested on a real machine |
| **TOWER** for 32K and up | [⬇ tower.prg](https://github.com/MateSteinforth/impossible-8096/raw/tower/universal/tower.prg) | 3032, 4032, 8032, 8096, 8296, SuperPET in the VICE emulator, not tested on a real machine |
| **TOWER** for 8K and 16K | [⬇ tower8k.prg](https://github.com/MateSteinforth/impossible-8096/raw/tower/small/tower8k.prg) | 2001, 3008, 3016, 4016, 8016 in the VICE emulator, not tested on a real machine |
| **TOWER** for 4K | [⬇ tower4k.prg](https://github.com/MateSteinforth/impossible-8096/raw/tower/tiny/tower4k.prg) | 2001-4 in the VICE emulator, not tested on a real machine |

## Also here: DOOM for the PET 8096

A playable Doom-style shooter for the same machine, with angled walls, stairs, windows, monsters, doors and a shotgun,
drawn with ROM characters. It is a new game with its own level and art. It runs at about 23 pictures a second on average (the
[first version](https://youtu.be/mahm3BY9gA4) at 6), has names on doors, monsters and items, and can be played with a joystick.
Walls are outlines, and only the ones that face the sun are solid. The head of the nearest monster and the gun have twice the rows of the
rest, because their characters are replaced in the middle of a row, right behind the beam.
The status bar with its big numbers and the head uses a trick from the demo: below the view the video chip starts another picture
with rows half as high.

**[▶ Watch the DOOM video on YouTube](https://youtu.be/w-Fevyut1A4)** (two minutes, with sound; it still shows the walls and the gun of the version before) · **[Get the game and its source on the `doom` branch](https://github.com/MateSteinforth/impossible-8096/tree/doom)**

[![Six scenes from DOOM for the PET 8096](docs/doom.png)](https://youtu.be/w-Fevyut1A4)

## Also here: SLIPSTREAM, an anti-gravity racer

Three laps against three rivals, with curves, hills, boost pads and a shield. Like the demo, it reprograms the video chip on every
scanline, which gives a picture of 160 x 96 dots; the game runs at about 30 steps a second.

**[▶ Watch the video on YouTube](https://youtu.be/eNZR5IM5SoI)** · **[Get the game and its source on the `slipstream` branch](https://github.com/MateSteinforth/impossible-8096/tree/slipstream/slipstream)**

[![SLIPSTREAM, an anti-gravity racer](docs/slipstream.png)](https://youtu.be/eNZR5IM5SoI)

## Also here: TOWER, for every PET

Climb three rotating towers and jump over the monsters. The other programs here need an 8096; this one runs on every PET, from the first
2001 with 4K to the 8296, at 50 and 60 Hz.

**[▶ Watch it on three different PETs on YouTube](https://youtu.be/NXzVVTIuqw0)** (1:40, with sound) · **[Get the game and its source on the `tower` branch](https://github.com/MateSteinforth/impossible-8096/tree/tower/universal)**

[![TOWER on a PET 2001, a CBM 3032 and a CBM 8032](docs/tower-pets.png)](https://youtu.be/NXzVVTIuqw0)

| PET | Picture | Steps a second at 60 Hz | Source |
| --- | --- | --- | --- |
| 8032, 8096, 8296, SuperPET | the video chip is reprogrammed on every scanline: 160 x 144 dots, shading, turning stars, water | 30 | [tower](https://github.com/MateSteinforth/impossible-8096/tree/tower/tower) |
| 3032, 4032, 2001 with 32K | whole characters, and a hero in full resolution who is raced against the beam | 60 | [petscii](https://github.com/MateSteinforth/impossible-8096/tree/tower/petscii) |
| 2001, 3008, 3016, 4016, 8016 | the same picture in a 6K program | 30 | [small](https://github.com/MateSteinforth/impossible-8096/tree/tower/small) |
| 2001-4 | nearly the same picture in a 3K program, for a machine with 4K | 30 | [tiny](https://github.com/MateSteinforth/impossible-8096/tree/tower/tiny) |

`tower.prg` holds the first two and picks the right one for the machine it is on. The 8032 version also has [its own video](https://youtu.be/5UswcwBmwF0).

## Run it

You need [VICE](https://vice-emu.sourceforge.io/) 3.10. The demo loops after about a minute.

```
xpet -model 8096 -autostartprgmode 1 -autostart impossible-8096.prg
```

Run it in the folder with the `.prg` file. If the terminal does not find `xpet`, give both with their full path; on a Mac for example
`/Applications/vice-arm64-gtk3-3.10/bin/xpet -model 8096 -autostartprgmode 1 -autostart ~/Downloads/impossible-8096.prg`.

The games start the same way, with their own file name. For TOWER use the `-model` you want to see, such as `2001` (with `tower8k.prg`, or with `-ramsize 4` and `tower4k.prg`), `3032` or `8032`.

It also [runs on a real CBM 8096](https://imgur.com/a/yYzRL27). It reprograms the video chip on every scanline, far outside its normal video
timing, so try it on a real monitor at your own risk.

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
