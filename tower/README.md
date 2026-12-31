# TOWER

A rotating tower climber for the PET 8096, on the racing-the-beam display of the demo: 144 scanlines, each showing one of
47 rows of characters. Jump from platform to platform up to floor 14, and over the monsters that circle the tower.

**[▶ Watch the video on YouTube](https://youtu.be/5UswcwBmwF0)** (50 seconds, with sound, played by a bot in VICE)

[![TOWER, a rotating tower climber](../docs/tower.png)](https://youtu.be/5UswcwBmwF0)

This is the version for 80-column PETs with a CRTC (8032, 8096, 8296, SuperPET). [`universal/`](../universal/) has one file for every PET from 32K up,
[`small/`](../small/) one for 8K and 16K, [`tiny/`](../tiny/) one for 4K, and there is a [video of all of them](https://youtu.be/NXzVVTIuqw0).

```
python3 build.py          # writes tower.prg and tower.lbl
xpet -model 8096 -autostartprgmode 1 -autostart tower.prg
```

A/D or 4/6 walk, space or 0 jumps and starts the game. You can jump up through platforms.

| Points | |
| --- | --- |
| New floor | 100 |
| Jump over a monster | 50 |
| Top of the tower | 1000 |

Three lives; after a hit you blink and are safe for two and a half seconds. There are three towers, the monsters get faster, then the
third tower repeats its speed. The high score lasts until the machine is switched off or reset.

## How it fits

One game step every two frames: 29.8 a second. Worst cases measured in VICE:

| | Cycles |
| --- | --- |
| Gap between two pictures | 8839 |
| Changing the screen (has to fit into one gap) | 8721 |
| Left over per step, after the game logic | 719 |

Rows: 4 bricks, 10 platforms, 16 hero, 12 for two monsters, 4 stars, 1 water = all 47. Stars only appear on scanlines that
show a starred copy of a brick row. The water is the scanline table read backwards. The extra 64K is still unused.

## Tests (need VICE)

```
python3 test.py fuzz 1    # random keys; every scanline is compared with a model of the picture (the number is the seed)
python3 test.py rules     # hits, points, game over, high score
python3 test.py climb 0   # a bot climbs tower 0, 1 or 2 with key presses only
```

Not tested on a real machine. It reprograms the video chip on every scanline, so try it on a real monitor at your own risk.
