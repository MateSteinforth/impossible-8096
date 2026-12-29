# TOWER (prototype)

A rotating tower climber for the PET 8096, on the racing-the-beam display of the demo: 160 scanlines, each showing one of
47 rows of characters. It measures whether a game fits; there are no enemies, sound or goal yet, and the extra 64K is unused.

```
python3 build.py          # writes tower.prg and tower.lbl
xpet -model 8096 -autostartprgmode 1 -autostart tower.prg
python3 test.py climb     # a bot climbs to the top (needs VICE)
python3 test.py fuzz 1    # random input, compares the screen with a model (the number is the seed)
```

A/D or 4/6 walk, space or 0 jumps. You can jump up through platforms.

Status line: DRAW = cycles spent changing the screen, FREE = cycles left over per game step, each with its worst value so far.

| Measured in VICE | Cycles |
| --- | --- |
| Gap between two pictures | about 8070 |
| Drawing, usual / worst (jumping through a platform) | 5250 / 7953 |
| Left per game step (2 frames), worst | about 1000 |

Rows used: 33 of 47 (4 bricks, 12 platforms, 16 hero, 1 water). Not tested on a real machine.
