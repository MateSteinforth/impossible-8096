# PETSCII tower (prototype)

The tower for 32K, 40-column PETs, made for those without a CRTC (3032): everything is made of whole characters, except the
hero, who is raced against the beam.
The hero stands still on the screen; the tower turns and scrolls around him by single pixels, 60 steps a second.
Monsters, lives, points and three towers as in [TOWER](../tower/): 100 for a new floor, 50 for a jump over a monster, 1000 at the top.

```
python3 build.py          # writes petscii.prg and petscii.lbl
xpet -model 3032 -autostartprgmode 1 -autostart petscii.prg
python3 tables.py out.png # mock-ups from the picture model (needs ffmpeg)
```

A/D or 4/6 on the number pad walk, space or 0 jumps and starts the game (graphics keyboard).

## How it works

Right after the retrace the picture composed during the last frame is copied to the screen from top to bottom, ahead of
the beam. Edges and lines are characters that exist at all 8 pixel positions. Floors are 32 lines apart, so when the hero
stands, all platforms sit on the character grid and are exact; in the air their corners are the nearest block character.

The hero is the 16 x 16 sprite of the CRTC version. A timer interrupt changes the four characters he covers on each of his
16 scanlines, to those whose pixel row comes closest to the sprite. He never moves on the screen, so this always happens
at the same place. The timer may be up to 18 cycles off either way. A 4032 with a CRTC is detected and gets a loop for its
scanlines of 50 cycles instead of 64.

Worst step measured in VICE: about 14,300 of 16,640 cycles.

## Tests (need VICE)

```
python3 test.py fuzz 1 [4032]    # random keys, screen memory and the hero's scanlines compared with tables.py
python3 test.py timing 0 [4032]  # how far the timer of the race may be off
python3 test.py rules 0 [4032]   # hits, points, game over, high score
python3 test.py climb 0 [4032]   # a bot climbs tower 0, 1 or 2
```

The tests set the controls in memory, not through the keyboard. Not tested on a real machine.
