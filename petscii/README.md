# PETSCII tower

**[▶ Watch it on three different PETs on YouTube](https://youtu.be/NXzVVTIuqw0)** (1:40, with sound, played by a bot in VICE)

[![TOWER on a PET 2001, a CBM 3032 and a CBM 8032](../docs/tower-pets.png)](https://youtu.be/NXzVVTIuqw0)

The tower for 40-column PETs with 32K, with or without a CRTC, 50 or 60 Hz. To play, take [`tower.prg`](../universal/), which
contains it; for 8K and 16K there is a [small version](../small/), for 4K a [tiny one](../tiny/). Everything is made of whole characters, except the
hero, who is raced against the beam.
The hero stands still on the screen; the tower turns and scrolls around him by single pixels, 60 steps a second.
Monsters, lives, points and three towers as in [TOWER](../tower/): 100 for a new floor, 50 for a jump over a monster, 1000 at the top.

```
python3 build.py          # writes petscii.prg and petscii.lbl
xpet -model 3032 -autostartprgmode 1 -autostart petscii.prg
python3 tables.py out.png # mock-ups from the picture model (needs ffmpeg)
```

A/D or 4/6 on the number pad walk, space or 0 jumps and starts the game. Graphics and business keyboards both work.

## How it works

Right after the retrace the picture composed during the last frame is copied to the screen from top to bottom, ahead of
the beam. Edges and lines are characters that exist at all 8 pixel positions. Floors are 32 lines apart, so when the hero
stands, all platforms sit on the character grid and are exact; in the air their corners are the nearest block character.

The hero is the 16 x 16 sprite of the CRTC version. A timer interrupt changes the four characters he covers on each of his
16 scanlines, to those whose pixel row comes closest to the sprite. He never moves on the screen, so this always happens
at the same place. The timer may be up to 18 cycles off either way. A CRTC (4032) is detected and gets a loop for its
scanlines of 50 cycles instead of 64, with a window of about 10 cycles. The game measures whether the ROM runs it at 50 or 60 Hz
and sets the CRTC registers itself. At 50 Hz the game runs at 50 steps a second.

Worst step measured in VICE: about 14,300 of 16,640 cycles.

## Tests (need VICE)

```
python3 test.py fuzz 1 3032      # random keys, screen memory and the hero's scanlines compared with tables.py
python3 test.py timing 0 3032    # how far the timer of the race may be off
python3 test.py rules 0 3032     # hits, points, game over, high score
python3 test.py climb 0 3032     # a bot climbs tower 0, 1 or 2
SMALL=1 python3 test.py fuzz 1 2001   # the same tests for ../small; also: tear
```

The last word is the machine: `3032`, `3032B`, `2001+32` (with 32K), `4032`, `4032B`, `8032+16` (an 8016), and for a CRTC `-60`, `-text` or `-60text`
behind it, which sets the CRTC as the 60 Hz or text mode ROMs do.

The tests set the controls in memory, not through the keyboard. Not tested on a real machine.
