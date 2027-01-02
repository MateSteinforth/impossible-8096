#!/usr/bin/env python3
"""Record an animated GIF of DOOM running on the Seiko Ruputer simulator."""
import os
import struct
from ruputer_sim import RuputerSim

# Key bits on port 0x51: 0=A, 1=D(map), 2=C(use/strafe), 3=B(fire), 4=L, 5=U, 6=R, 7=D
KEY_A = 0x01
KEY_D = 0x02
KEY_C = 0x04
KEY_B = 0x08
KEY_LEFT = 0x10
KEY_UP = 0x20
KEY_RIGHT = 0x40
KEY_DOWN = 0x80


def lzw_encode(pixels, min_code_size=2):
    """Standard GIF LZW encoder for 2-bit-per-symbol (or 1-bit with min_code_size=2) data."""
    clear_code = 1 << min_code_size
    eoi_code = clear_code + 1
    next_code = eoi_code + 1
    code_size = min_code_size + 1
    table = {(i,): i for i in range(clear_code)}

    out = bytearray()
    bit_buf = 0
    bit_cnt = 0

    def emit(code):
        nonlocal bit_buf, bit_cnt
        bit_buf |= code << bit_cnt
        bit_cnt += code_size
        while bit_cnt >= 8:
            out.append(bit_buf & 0xff)
            bit_buf >>= 8
            bit_cnt -= 8

    emit(clear_code)
    cur = ()
    for p in pixels:
        nxt = cur + (p,)
        if nxt in table:
            cur = nxt
        else:
            emit(table[cur])
            if next_code < 4096:
                table[nxt] = next_code
                next_code += 1
                if next_code > (1 << code_size) and code_size < 12:
                    code_size += 1
            else:
                emit(clear_code)
                table = {(i,): i for i in range(clear_code)}
                next_code = eoi_code + 1
                code_size = min_code_size + 1
            cur = (p,)
    if cur:
        emit(table[cur])
    emit(eoi_code)
    if bit_cnt > 0:
        out.append(bit_buf & 0xff)
    return bytes(out)


def write_gif(path, frames, width, height, scale=4, delay_cs=7):
    """Write a 2-color (Ruputer LCD) animated GIF89a."""
    sw, sh = width * scale, height * scale
    # Palette: 0 = Ruputer LCD off (#c4cfb4), 1 = Ruputer LCD on (#1b2216), 2,3 = unused
    palette = bytes([
        0xc4, 0xcf, 0xb4,
        0x1b, 0x22, 0x16,
        0x00, 0x00, 0x00,
        0x00, 0x00, 0x00,
    ])

    chunks = bytearray()
    # Header + Logical Screen Descriptor (GCT present, 2-bit color = 4 entries)
    chunks += b'GIF89a'
    chunks += struct.pack('<HHBBB', sw, sh, 0x91, 0, 0)
    chunks += palette

    # Netscape 2.0 Application Extension (infinite loop)
    chunks += b'\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'

    for frame in frames:
        # Scale up nearest-neighbor
        scaled = bytearray(sw * sh)
        for y in range(height):
            row_src = frame[y * width:(y + 1) * width]
            row_scaled = bytearray(sw)
            for x in range(width):
                v = 1 if row_src[x] else 0
                if v:
                    row_scaled[x * scale:(x + 1) * scale] = b'\x01' * scale
            for sy in range(scale):
                dst_y = y * scale + sy
                scaled[dst_y * sw:(dst_y + 1) * sw] = row_scaled

        # Graphic Control Extension
        chunks += b'\x21\xf9\x04\x00' + struct.pack('<HB', delay_cs, 0) + b'\x00'

        # Image Descriptor
        chunks += struct.pack('<BHHHHB', 0x2c, 0, 0, sw, sh, 0x00)
        chunks.append(2)  # LZW minimum code size

        lzw = lzw_encode(scaled, min_code_size=2)
        for i in range(0, len(lzw), 255):
            sub = lzw[i:i + 255]
            chunks.append(len(sub))
            chunks += sub
        chunks.append(0)  # block terminator

    chunks.append(0x3b)  # GIF trailer
    with open(path, 'wb') as f:
        f.write(chunks)


def run_frame(sim, keys=0, main_loop_pc=0x4000f):
    sim.key_state = keys
    # Step off main_loop_pc first, then run until next main_loop_pc
    for _ in range(300_000):
        sim.step()
        if sim.pc == main_loop_pc:
            return bytes(sim.lcd)
    raise RuntimeError(f'Frame did not finish (pc={sim.pc:#x})')


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    exf = os.path.join(here, 'doom.exf')
    lbl = os.path.join(here, 'doom.lbl')
    out_gif = os.path.join(here, 'docs', 'doom-ruputer.gif')

    main_loop_pc = 0x4000f
    if os.path.exists(lbl):
        for line in open(lbl):
            parts = line.strip().split()
            if len(parts) >= 2 and parts[1] == 'main_loop':
                main_loop_pc = int(parts[0], 16)
                break

    sim = RuputerSim()
    sim.load_exf(exf)
    # Run init_game until first main_loop
    for _ in range(50_000):
        sim.step()
        if sim.pc == main_loop_pc:
            break

    # Scripted gameplay: look around, walk, fire, open door, enter room, toggle automap
    script = (
        [0] * 4
        + [KEY_RIGHT] * 6
        + [KEY_UP] * 8
        + [KEY_B] * 2 + [0] * 3 + [KEY_B] * 2 + [0] * 3
        + [KEY_LEFT] * 5
        + [KEY_UP] * 10
        + [KEY_RIGHT] * 6
        + [KEY_C] * 2 + [0] * 6  # open door / use
        + [KEY_UP] * 12
        + [KEY_B] * 2 + [0] * 3 + [KEY_B] * 2 + [0] * 3
        + [KEY_D] + [0] * 12     # show automap
        + [KEY_D] + [0] * 6      # back to 3D
    )

    frames = []
    for k in script:
        frames.append(run_frame(sim, k, main_loop_pc=main_loop_pc))

    write_gif(out_gif, frames, sim.WIDTH, sim.HEIGHT, scale=4, delay_cs=7)
    size_kb = os.path.getsize(out_gif) / 1024
    print(f'Recorded {len(frames)} frames to {out_gif} ({size_kb:.1f} KB)')
    print('Final view:')
    print(sim.render_ascii(half_block=True))


if __name__ == '__main__':
    main()
