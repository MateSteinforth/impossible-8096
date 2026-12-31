# TOWER for every PET with 32K or more

**[▶ Watch it on three different PETs on YouTube](https://youtu.be/NXzVVTIuqw0)** (1:40, with sound, played by a bot in VICE)

[![TOWER on a PET 2001, a CBM 3032 and a CBM 8032](../docs/tower-pets.png)](https://youtu.be/NXzVVTIuqw0)

`tower.prg` holds two games, looks which PET it is on and unpacks the right one:

| Machine | Game |
| --- | --- |
| 80 columns with a CRTC: 8032, 8096, 8296, SuperPET | [the racing-the-beam version](../tower/) |
| 40 columns, with or without a CRTC: 3032, 4032, a 2001 with 32K | [the PETSCII version](../petscii/) |
| less than 32K | a message. Use [`tower8k.prg`](../small/) for 8K and 16K, [`tower4k.prg`](../tiny/) for 4K |

50 and 60 Hz machines both work.

```
python3 build.py          # packs ../tower/tower.prg and ../petscii/petscii.prg into tower.prg
xpet -model 3032 -autostartprgmode 1 -autostart tower.prg
```

A/D or 4/6 on the number pad walk, space or 0 jumps and starts the game.

## How it looks

- RAM: can `$7FFF` be written?
- CRTC: register 14 can be written and read back. Without a CRTC nothing answers.
- 80 columns: `$8400` is memory of its own. With 40 columns it is a mirror of `$8000`.

The chosen game is moved to the top of memory and unpacked from there to `$0401`, by a small unpacker in the cassette buffers.
The packer checks that the output never catches up with the input.

Tested in VICE on the 3032, 3032B, 4032, 4032B, 8032, 8096, 8296, SuperPET and a 2001 with 32K, and with the CRTC set as the 60 Hz ROMs do.
Not tested on real machines.
