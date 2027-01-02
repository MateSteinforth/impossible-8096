"""MN10200 + Ruputer LCD/Key simulator matching Aurex2, for testing doom.exf."""
import struct


class OddAccessError(Exception):
    pass


class RuputerSim:
    MEM_SIZE = 0x120000
    WIDTH = 102
    HEIGHT = 64

    def __init__(self):
        self.mem = bytearray(self.MEM_SIZE)
        self.d = [0, 0, 0, 0]
        self.a = [0, 0, 0, 0]
        self.pc = 0
        self.mdr = 0
        self.zf = 0
        self.nf = 0
        self.cf = 0
        self.vf = 0
        self.cycles = 0

        # LCD state (102x64 monochrome, 1 bit per pixel)
        self.lcd = bytearray(self.WIDTH * self.HEIGHT)
        self.lcd_x = 0
        self.lcd_y = 0
        self.lcd_inv = 0
        self.lcd_rmw = 0
        self.lcd_rmw_prev_x = 0

        # Key port (0x51): bits 0..7 = A,D,C,B,Left,Up,Right,Down
        self.key_state = 0

    def load_exf(self, path):
        with open(path, 'rb') as f:
            data = f.read()
        load_addr, entry_pc, _, _ = struct.unpack_from('<IIII', data, 0)
        body = data[0x10:]
        assert load_addr + len(body) <= self.MEM_SIZE
        self.mem[load_addr:load_addr + len(body)] = body
        self.pc = entry_pc
        self.a[3] = self.MEM_SIZE - 4
        self.write24(self.a[3], self.pc)
        return load_addr, entry_pc, len(body)

    # ---- Memory & Ports ----
    @staticmethod
    def _s8(v):
        v &= 0xff
        return v - 0x100 if v & 0x80 else v

    @staticmethod
    def _s16(v):
        v &= 0xffff
        return v - 0x10000 if v & 0x8000 else v

    @staticmethod
    def _s24(v):
        v &= 0xffffff
        return v - 0x1000000 if v & 0x800000 else v

    def _lcd_ctrl(self, val):
        if 0xb0 <= val <= 0xbf:
            self.lcd_y = (val & 0x0f) << 3
        elif 0x00 <= val <= 0x0f:
            self.lcd_x = (self.lcd_x & 0xf0) | (val & 0x0f)
        elif 0x10 <= val <= 0x1f:
            v = (val - 0x4) & 0x0f
            self.lcd_x = (self.lcd_x & 0x0f) | (v << 4)
        elif val == 0xa6:
            self.lcd_inv = 0
        elif val == 0xa7:
            self.lcd_inv = 1
        elif val == 0xe0:
            self.lcd_rmw_prev_x = self.lcd_x
            self.lcd_rmw = 1
        elif val == 0xee:
            self.lcd_x = self.lcd_rmw_prev_x
            self.lcd_rmw = 0

    def _lcd_data_w(self, val):
        x = self.lcd_x
        y = self.lcd_y
        if 0 <= x < self.WIDTH:
            for i in range(8):
                yy = y + i
                if 0 <= yy < self.HEIGHT:
                    self.lcd[yy * self.WIDTH + x] = ((val >> i) & 1) ^ self.lcd_inv
        self.lcd_x += 1

    def read8(self, addr):
        addr &= 0xffffff
        if addr == 0x51:
            v = self.key_state & 0xff
            self.key_state = 0
            return v
        if 0x14 <= addr < 0x18:
            x = self.lcd_x
            y = self.lcd_y
            c = 0
            if 0 <= x < self.WIDTH:
                for i in range(8):
                    yy = y + i
                    if 0 <= yy < self.HEIGHT and self.lcd[yy * self.WIDTH + x]:
                        c |= (1 << i)
            if self.lcd_rmw == 0:
                self.lcd_x += 1
            return c
        return self.mem[addr]

    def read16(self, addr):
        addr &= 0xffffff
        if addr & 1:
            raise OddAccessError(f'read16 at odd addr 0x{addr:06x} (pc=0x{self.pc:06x})')
        return self.mem[addr] | (self.mem[addr + 1] << 8)

    def read24(self, addr):
        addr &= 0xffffff
        if addr & 1:
            raise OddAccessError(f'read24 at odd addr 0x{addr:06x} (pc=0x{self.pc:06x})')
        return self.mem[addr] | (self.mem[addr + 1] << 8) | (self.mem[addr + 2] << 16)

    def write8(self, addr, val):
        addr &= 0xffffff
        val &= 0xff
        if 0x10 <= addr < 0x14:
            self._lcd_ctrl(val)
            return
        if 0x14 <= addr < 0x18:
            self._lcd_data_w(val)
            return
        self.mem[addr] = val

    def write16(self, addr, val):
        addr &= 0xffffff
        if addr & 1:
            raise OddAccessError(f'write16 at odd addr 0x{addr:06x} (pc=0x{self.pc:06x})')
        val &= 0xffff
        self.mem[addr] = val & 0xff
        self.mem[addr + 1] = (val >> 8) & 0xff

    def write24(self, addr, val):
        addr &= 0xffffff
        if addr & 1:
            raise OddAccessError(f'write24 at odd addr 0x{addr:06x} (pc=0x{self.pc:06x})')
        val &= 0xffffff
        self.mem[addr] = val & 0xff
        self.mem[addr + 1] = (val >> 8) & 0xff
        self.mem[addr + 2] = (val >> 16) & 0xff

    # ---- ALU helpers ----
    def _set_zn16(self, v):
        v &= 0xffff
        self.zf = 1 if v == 0 else 0
        self.nf = 1 if (v & 0x8000) else 0

    def _add16(self, a, b):
        a &= 0xffff
        b &= 0xffff
        res = a + b
        self.cf = 1 if res > 0xffff else 0
        r = res & 0xffff
        self.vf = 1 if ((~(a ^ b) & (a ^ r)) & 0x8000) else 0
        self._set_zn16(r)
        return (self.d[0] & 0) | r

    def _sub16(self, dst, src):
        # dst - src
        dst &= 0xffff
        src &= 0xffff
        res = dst - src
        self.cf = 1 if dst < src else 0
        r = res & 0xffff
        self.vf = 1 if (((dst ^ src) & (dst ^ r)) & 0x8000) else 0
        self._set_zn16(r)
        return r

    def _fetch8(self):
        v = self.mem[self.pc]
        self.pc = (self.pc + 1) & 0xffffff
        return v

    def _fetch16(self):
        v = self.mem[self.pc] | (self.mem[self.pc + 1] << 8)
        self.pc = (self.pc + 2) & 0xffffff
        return v

    def _fetch24(self):
        v = self.mem[self.pc] | (self.mem[self.pc + 1] << 8) | (self.mem[self.pc + 2] << 16)
        self.pc = (self.pc + 3) & 0xffffff
        return v

    def step(self):
        op = self._fetch8()
        self.cycles += 1
        # 0x00..0x0f: MOV Dm, (An)
        if op < 0x10:
            self.write16(self.a[op >> 2], self.d[op & 3])
        # 0x10..0x1f: MOVB Dm, (An)  [note: 0x10 + Dm<<2 + An]
        elif op < 0x20:
            self.write8(self.a[op & 3], self.d[(op >> 2) & 3])
        # 0x20..0x2f: MOV (An), Dm
        elif op < 0x30:
            v = self.read16(self.a[(op >> 2) & 3])
            self.d[op & 3] = self._s16(v) & 0xffffff
        # 0x30..0x3f: MOVBU (An), Dm
        elif op < 0x40:
            self.d[op & 3] = self.read8(self.a[(op >> 2) & 3])
        # 0x40..0x4f: MOV Dm, (d8, An)
        elif op < 0x50:
            d8 = self._s8(self._fetch8())
            self.write16(self.a[(op >> 2) & 3] + d8, self.d[op & 3])
        # 0x50..0x5f: MOV Am, (d8, An)
        elif op < 0x60:
            d8 = self._s8(self._fetch8())
            self.write24(self.a[(op >> 2) & 3] + d8, self.a[op & 3])
        # 0x60..0x6f: MOV (d8, An), Dm
        elif op < 0x70:
            d8 = self._s8(self._fetch8())
            v = self.read16(self.a[(op >> 2) & 3] + d8)
            self.d[op & 3] = self._s16(v) & 0xffffff
        # 0x70..0x7f: MOV (d8, An), Am
        elif op < 0x80:
            d8 = self._s8(self._fetch8())
            self.a[op & 3] = self.read24(self.a[(op >> 2) & 3] + d8)
        # 0x80..0x8f: MOV Dn, Dm
        elif op < 0x90:
            self.d[op & 3] = self.d[(op >> 2) & 3]
        # 0x90..0x9f: ADD Dn, Dm
        elif op < 0xa0:
            dn, dm = (op >> 2) & 3, op & 3
            r = self._add16(self.d[dm], self.d[dn])
            self.d[dm] = self._s16(r) & 0xffffff
        # 0xa0..0xaf: SUB Dn, Dm
        elif op < 0xb0:
            dn, dm = (op >> 2) & 3, op & 3
            r = self._sub16(self.d[dm], self.d[dn])
            self.d[dm] = self._s16(r) & 0xffffff
        elif 0xb0 <= op <= 0xb3:
            self.d[op & 3] = self._s16(self.d[op & 3]) & 0xffffff
        elif 0xb4 <= op <= 0xb7:
            self.d[op & 3] &= 0xffff
        elif 0xb8 <= op <= 0xbb:
            self.d[op & 3] = self._s8(self.d[op & 3]) & 0xffffff
        elif 0xbc <= op <= 0xbf:
            self.d[op & 3] &= 0xff
        elif 0xc4 <= op <= 0xc7:
            addr = self._fetch16()
            self.write8(addr, self.d[op & 3])
        elif 0xcc <= op <= 0xcf:
            addr = self._fetch16()
            self.d[op & 3] = self.read8(addr)
        elif 0xd0 <= op <= 0xd3:
            d8 = self._s8(self._fetch8())
            self.a[op & 3] = (self.a[op & 3] + d8) & 0xffffff
        elif 0xd4 <= op <= 0xd7:
            d8 = self._s8(self._fetch8())
            r = self._add16(self.d[op & 3], d8)
            self.d[op & 3] = self._s16(r) & 0xffffff
        elif 0xd8 <= op <= 0xdb:
            d8 = self._s8(self._fetch8())
            self._sub16(self.d[op & 3], d8)
        elif 0xdc <= op <= 0xdf:
            self.a[op & 3] = self._fetch16()
        elif 0xe0 <= op <= 0xea:
            d8 = self._s8(self._fetch8())
            take = False
            if op == 0xe0: take = (self.vf ^ self.nf) != 0
            elif op == 0xe1: take = ((self.vf ^ self.nf) | self.zf) == 0
            elif op == 0xe2: take = (self.vf ^ self.nf) == 0
            elif op == 0xe3: take = ((self.vf ^ self.nf) | self.zf) != 0
            elif op == 0xe4: take = self.cf != 0
            elif op == 0xe5: take = (self.cf | self.zf) == 0
            elif op == 0xe6: take = self.cf == 0
            elif op == 0xe7: take = (self.cf | self.zf) != 0
            elif op == 0xe8: take = self.zf != 0
            elif op == 0xe9: take = self.zf == 0
            elif op == 0xea: take = True
            if take:
                self.pc = (self.pc + d8) & 0xffffff
        elif op == 0xf0:
            op2 = self._fetch8()
            di = (op2 >> 4) & 3
            an = (op2 >> 2) & 3
            dm = op2 & 3
            addr = (self.a[an] + self._s24(self.d[di])) & 0xffffff
            if 0x40 <= op2 <= 0x7f:
                self.d[dm] = self._s8(self.read8(addr)) & 0xffffff
            elif 0x80 <= op2 <= 0xbf:
                self.d[dm] = self.read8(addr)
            elif 0xc0 <= op2 <= 0xff:
                self.write8(addr, self.d[dm])
            else:
                raise NotImplementedError(f'f0:{op2:02x}')
        elif op == 0xf1:
            op2 = self._fetch8()
            di = (op2 >> 4) & 3
            an = (op2 >> 2) & 3
            dm = op2 & 3
            addr = (self.a[an] + self._s24(self.d[di])) & 0xffffff
            if 0x40 <= op2 <= 0x7f:
                self.d[dm] = self._s16(self.read16(addr)) & 0xffffff
            elif 0xc0 <= op2 <= 0xff:
                self.write16(addr, self.d[dm])
            else:
                raise NotImplementedError(f'f1:{op2:02x}')
        elif op == 0xf2:
            op2 = self._fetch8()
            if op2 < 0x10:
                dm, an = (op2 >> 2) & 3, op2 & 3
                self.a[an] = (self.a[an] + self._s16(self.d[dm])) & 0xffffff
            elif op2 < 0x20:
                dm, an = (op2 >> 2) & 3, op2 & 3
                self.a[an] = (self.a[an] - self._s16(self.d[dm])) & 0xffffff
            elif 0x30 <= op2 < 0x40:
                dm, an = (op2 >> 2) & 3, op2 & 3
                self.a[an] = self.d[dm] & 0xffffff
            elif 0x70 <= op2 < 0x80:
                an, am = (op2 >> 2) & 3, op2 & 3
                self.a[am] = self.a[an]
            elif 0xf0 <= op2 <= 0xff:
                an, dm = (op2 >> 2) & 3, op2 & 3
                self.d[dm] = self.a[an] & 0xffffff
            else:
                raise NotImplementedError(f'f2:{op2:02x}')
        elif op == 0xf3:
            op2 = self._fetch8()
            dn, dm = (op2 >> 2) & 3, op2 & 3
            if op2 < 0x10:
                r = (self.d[dm] & self.d[dn]) & 0xffff
                self._set_zn16(r); self.vf = 0; self.cf = 0
                self.d[dm] = (self.d[dm] & 0xff0000) | r
            elif op2 < 0x20:
                r = (self.d[dm] | self.d[dn]) & 0xffff
                self._set_zn16(r); self.vf = 0; self.cf = 0
                self.d[dm] = (self.d[dm] & 0xff0000) | r
            elif op2 < 0x30:
                r = (self.d[dm] ^ self.d[dn]) & 0xffff
                self._set_zn16(r); self.vf = 0; self.cf = 0
                self.d[dm] = (self.d[dm] & 0xff0000) | r
            elif 0x38 <= op2 <= 0x3b:
                v = self._s16(self.d[dm])
                self.cf = v & 1
                v >>= 1
                self._set_zn16(v)
                self.d[dm] = v & 0xffffff
            elif 0x3c <= op2 <= 0x3f:
                v = self.d[dm] & 0xffff
                self.cf = v & 1
                v >>= 1
                self._set_zn16(v)
                self.d[dm] = v & 0xffff
            elif 0x40 <= op2 < 0x50:
                p = self._s16(self.d[dm]) * self._s16(self.d[dn])
                self.d[dm] = p & 0xffff
                self.mdr = (p >> 16) & 0xffff
                self._set_zn16(self.d[dm])
            elif 0x50 <= op2 < 0x60:
                p = (self.d[dm] & 0xffff) * (self.d[dn] & 0xffff)
                self.d[dm] = p & 0xffff
                self.mdr = (p >> 16) & 0xffff
                self._set_zn16(self.d[dm])
            elif 0x60 <= op2 < 0x70:
                divisor = self.d[dn] & 0xffff
                if divisor == 0:
                    raise ZeroDivisionError(f'divu by 0 at pc=0x{self.pc:06x}')
                dividend = ((self.mdr & 0xffff) << 16) | (self.d[dm] & 0xffff)
                self.d[dm] = (dividend // divisor) & 0xffff
                self.mdr = (dividend % divisor) & 0xffff
                self._set_zn16(self.d[dm])
            elif 0x90 <= op2 < 0xa0:
                self._sub16(self.d[dm], self.d[dn])
            elif (op2 & 0xf3) == 0xc0:
                self.d[(op2 >> 2) & 3] = self.mdr
            elif 0xe0 <= op2 <= 0xe3:
                self.mdr = self.d[op2 & 3] & 0xffff
            elif 0xe4 <= op2 <= 0xe7:
                r = (~self.d[op2 & 3]) & 0xffff
                self._set_zn16(r)
                self.d[op2 & 3] = r
            else:
                raise NotImplementedError(f'f3:{op2:02x}')
        elif op == 0xf4:
            op2 = self._fetch8()
            if 0x40 <= op2 <= 0x43:
                self.write16(self._fetch24(), self.d[op2 & 3])
            elif 0x44 <= op2 <= 0x47:
                self.write8(self._fetch24(), self.d[op2 & 3])
            elif 0x48 <= op2 <= 0x4b:
                self.d[op2 & 3] = self._s16(self.read16(self._fetch24())) & 0xffffff
            elif 0x4c <= op2 <= 0x4f:
                self.d[op2 & 3] = self.read8(self._fetch24())
            elif 0x70 <= op2 <= 0x73:
                self.d[op2 & 3] = self._fetch24()
            elif 0x74 <= op2 <= 0x77:
                self.a[op2 & 3] = self._fetch24()
            else:
                raise NotImplementedError(f'f4:{op2:02x}')
        elif op == 0xf5:
            op2 = self._fetch8()
            an = (op2 >> 2) & 3
            dm = op2 & 3
            if 0x50 <= op2 < 0x60:
                d8 = self._s8(self._fetch8())
                self.write24(self.a[an] + d8, self.d[dm])
            elif 0x70 <= op2 < 0x80:
                d8 = self._s8(self._fetch8())
                self.d[dm] = self.read24(self.a[an] + d8)
            else:
                raise NotImplementedError(f'f5:{op2:02x}')
        elif op == 0xf7:
            op2 = self._fetch8()
            imm = self._fetch16()
            if op2 < 0x04:
                r = (self.d[op2] & imm) & 0xffff
                self._set_zn16(r); self.vf = 0; self.cf = 0
                self.d[op2] = r
            elif 0x08 <= op2 <= 0x0b:
                self.a[op2 & 3] = (self.a[op2 & 3] + self._s16(imm)) & 0xffffff
            elif 0x0c <= op2 <= 0x0f:
                self.a[op2 & 3] = (self.a[op2 & 3] - self._s16(imm)) & 0xffffff
            elif 0x18 <= op2 <= 0x1b:
                r = self._add16(self.d[op2 & 3], imm)
                self.d[op2 & 3] = self._s16(r) & 0xffffff
            elif 0x1c <= op2 <= 0x1f:
                r = self._sub16(self.d[op2 & 3], imm)
                self.d[op2 & 3] = self._s16(r) & 0xffffff
            elif 0x40 <= op2 <= 0x43:
                r = (self.d[op2 & 3] | imm) & 0xffff
                self._set_zn16(r); self.vf = 0; self.cf = 0
                self.d[op2 & 3] = r
            elif 0x48 <= op2 <= 0x4b:
                self._sub16(self.d[op2 & 3], imm)
            elif 0x4c <= op2 <= 0x4f:
                r = (self.d[op2 & 3] ^ imm) & 0xffff
                self._set_zn16(r); self.vf = 0; self.cf = 0
                self.d[op2 & 3] = r
            else:
                raise NotImplementedError(f'f7:{op2:02x}')
        elif 0xf8 <= op <= 0xfb:
            self.d[op & 3] = self._s16(self._fetch16()) & 0xffffff
        elif op == 0xfc:
            d16 = self._s16(self._fetch16())
            self.pc = (self.pc + d16) & 0xffffff
        elif op == 0xfd:
            d16 = self._s16(self._fetch16())
            self.a[3] = (self.a[3] - 4) & 0xffffff
            self.write24(self.a[3], self.pc)
            self.pc = (self.pc + d16) & 0xffffff
        elif op == 0xfe:
            self.pc = self.read24(self.a[3])
            self.a[3] = (self.a[3] + 4) & 0xffffff
        else:
            raise NotImplementedError(f'opcode 0x{op:02x} at pc=0x{self.pc - 1:06x}')

    def run(self, max_steps=2000000):
        for _ in range(max_steps):
            self.step()

    def render_ascii(self, half_block=True):
        lines = []
        if half_block:
            for y in range(0, self.HEIGHT, 2):
                row = []
                for x in range(self.WIDTH):
                    top = self.lcd[y * self.WIDTH + x]
                    bot = self.lcd[(y + 1) * self.WIDTH + x]
                    if top and bot:
                        row.append('█')
                    elif top:
                        row.append('▀')
                    elif bot:
                        row.append('▄')
                    else:
                        row.append(' ')
                lines.append(''.join(row))
        else:
            for y in range(self.HEIGHT):
                lines.append(''.join('#' if self.lcd[y * self.WIDTH + x] else '.' for x in range(self.WIDTH)))
        return '\n'.join(lines)
