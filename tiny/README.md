# TOWER for the 4K PET 2001-4

`tower4k.prg` is the whole [PETSCII tower](../petscii/) in 3K, the memory that a PET 2001-4 has free: three towers, five monsters, lives,
points, high score, sound, and the hero raced against the beam. 30 steps a second.

```
python3 build.py          # writes tower4k.prg and tower4k.lbl
xpet -model 2001 -ramsize 4 -autostartprgmode 1 -autostart tower4k.prg
```

A/D or 4/6 on the number pad walk, space or 0 jumps and starts the game.

It also runs on larger 40-column PETs without a CRTC, but [`tower8k.prg`](../small/) looks better there.

## How it fits

The program and its tables take 3K, the buffers lie in the cassette buffers, on the stack page and in the zero page.

- One sine table of 33 bytes gives the joints between the stones, the edges of the platforms and the places of the monsters.
  The [8K version](../small/) has 2K of tables for that.
- Edges move in steps of two pixels, and of four while he is in the air. The tower is 19 rows high instead of 23.
- The hero's characters lie on the stack page, and the interrupt pulls them with the stack pointer. All four are written while the
  beam is between two lines.
- Timer 1 is set once. Without a CRTC a picture is always 16,640 cycles long, so it never has to be set again.

Slowest step measured in VICE: about 32,400 of 33,280 cycles.

## Tests (need VICE)

```
python3 test.py fuzz 1      # random keys, every picture on the screen compared with the model in build.py
python3 test.py timing 16   # the race with the timer 16 cycles late. it works from -20 to 20
python3 test.py tear 1      # is the picture always drawn ahead of the beam?
python3 test.py rules 0     # hits, points, game over, high score
python3 test.py climb 0     # a bot climbs tower 0, 1 or 2
```

The tests set the controls in memory, not through the keyboard. Not tested on a real machine; the first 2001 boards may show snow,
because the tower is drawn while the screen is on.
