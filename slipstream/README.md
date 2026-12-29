# SLIPSTREAM

An anti-gravity racer for the PET 8096, on the racing-the-beam display of the demo: 96 scanlines, each showing one of 47 rows
of characters. Three laps against three rivals, with curves, hills, boost pads and a shield.

**[▶ Watch the video on YouTube](https://youtu.be/eNZR5IM5SoI)** (two minutes, with sound, played by a bot in VICE)

[![SLIPSTREAM, an anti-gravity racer](../docs/slipstream.png)](https://youtu.be/eNZR5IM5SoI)

```
python3 build.py          # writes slipstream.prg and slipstream.lbl
xpet -model 8096 -autostartprgmode 1 -autostart slipstream.prg
```

| Keys (numbers on the keypad) | |
| --- | --- |
| W, 8, 0 or space | thrust (space also starts the game) |
| S or 2 | brake |
| A/D or 4/6 | steer |

Curves push you outwards. Walls and rivals cost shield; without shield the ship stops for about two seconds of repairs. Pads give top speed.

## How it fits

One game step every two frames: 29.8 a second. Measured in VICE:

| | Cycles |
| --- | --- |
| Gap between two pictures | 11342 |
| Changing the screen, most seen while racing (has to fit into one gap) | 10606 |
| Left over per step after the game logic, least seen in a race | 445 |

- Track: 34 rows, each for a fixed distance, so only the edges have to be redrawn.
- Road edges and stars are placed to half a dot, one pixel of the 640 across a full PET line. The ROM has a character for every
  position of the outline; the border towards the grey track may be a pixel or two off. Everything else uses the 160 dots.
- Hills: only the scanline table changes, it picks which scanlines show which distance.
- Rushing bands: whole scanlines inverted by address line 12 of the video chip. The dithered track is its own inverse and stays grey.
  An 8296 does not invert them, so the bands are missing there.
- Skyline: two sets of 5 rows, drawn in the background and swapped. Stars: 2 rows.
- The extra 64K holds the unpacked tables: track edges, rivals, skyline and ship pictures.

## Tests (need VICE)

```
python3 test.py fuzz 1    # random driving; every scanline is compared with a model of the picture (the number is the seed)
python3 test.py rules     # wreck, clock, boost, places
python3 test.py race 0    # a bot drives three laps; 0 = middle of the track, 1 = goes for the pads
```

The tests feed the controls in behind the keyboard scan, so the keys themselves are not covered. The fuzz test jumps along the track
now and then; the first three steps after a jump redraw everything and are left out of its timing check.

Not tested on a real machine. It follows the rules in `../build.py` that got the demo running on a real 8096, and its writes to the video
chip give a steady picture in models of the UM6845R and HD6845S. It reprograms the video chip on every scanline, so try it on a real monitor at your own risk.
