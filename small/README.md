# TOWER for every PET with 8K or 16K

**[▶ Watch it on three different PETs on YouTube](https://youtu.be/NXzVVTIuqw0)** (1:40, with sound, played by a bot in VICE)

[![TOWER on a PET 2001, a CBM 3032 and a CBM 8032](../docs/tower-pets.png)](https://youtu.be/NXzVVTIuqw0)

`tower8k.prg` is the [PETSCII tower](../petscii/) in 6K, for PETs with 8K or 16K: 2001, 3008, 3016, 4016, 8016; with or without
a CRTC, 50 or 60 Hz. Same towers, monsters and rules, and the same hero raced against the beam. It moves on every second
picture (30 steps a second, 25 at 50 Hz), because it works the picture out from small tables.

```
python3 build.py          # writes tower8k.prg and tower8k.lbl
xpet -model 2001 -autostartprgmode 1 -autostart tower8k.prg
```

A/D or 4/6 on the number pad walk, space or 0 jumps and starts the game.

The map of the tower is unpacked over the setup code, so the game cannot be started twice without loading it again.
Slowest step measured in VICE: about 30,700 of 33,280 cycles.

Tests: `SMALL=1 python3 test.py ...` in [`petscii/`](../petscii/).

An 8016 has 80 columns: the game sets its CRTC to 40, in the middle of the screen. For the 2001 with 4K there is [`tower4k.prg`](../tiny/).

Not tested on a real machine; the first 2001 boards may show snow, because the game writes to the
screen while the picture is drawn.
