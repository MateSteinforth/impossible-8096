"""Minimal Panasonic MN10200 assembler for Ruputer (.exf), matching Aurex2."""
import struct

REGS_D = {'d0': 0, 'd1': 1, 'd2': 2, 'd3': 3}
REGS_A = {'a0': 0, 'a1': 1, 'a2': 2, 'a3': 3, 'sp': 3}


class MnAsm:
    def __init__(self, org=0x040000):
        self.org = org
        self.pc = org
        self.code = bytearray()
        self.labels = {}
        self.fixups = []  # (offset_in_code, kind, expr, base_pc)

    def label(self, name):
        self.labels[name] = self.pc

    def align(self, n=2):
        while (self.pc % n) != 0:
            self.emit8(0)

    def emit8(self, v):
        self.code.append(v & 0xff)
        self.pc += 1

    def emit16(self, v):
        self.code.extend(struct.pack('<H', v & 0xffff))
        self.pc += 2

    def emit24(self, v):
        v &= 0xffffff
        self.code.extend((v & 0xff, (v >> 8) & 0xff, (v >> 16) & 0xff))
        self.pc += 3

    def emit32(self, v):
        self.code.extend(struct.pack('<I', v & 0xffffffff))
        self.pc += 4

    def bytes(self, data):
        self.code.extend(data)
        self.pc += len(data)

    def _fix(self, kind, expr, base_pc=None):
        off = len(self.code)
        if kind == 'rel8':
            self.emit8(0)
        elif kind in ('rel16', 'abs16', 'imm16'):
            self.emit16(0)
        elif kind in ('rel24', 'abs24', 'imm24'):
            self.emit24(0)
        self.fixups.append((off, kind, expr, self.pc if base_pc is None else base_pc))

    def resolve(self):
        for off, kind, expr, base in self.fixups:
            val = self.labels[expr] if isinstance(expr, str) else expr(self.labels)
            if kind == 'rel8':
                d = val - base
                assert -128 <= d <= 127, f'rel8 out of range: {expr} ({d})'
                self.code[off] = d & 0xff
            elif kind == 'rel16':
                d = val - base
                assert -32768 <= d <= 32767, f'rel16 out of range: {expr} ({d})'
                struct.pack_into('<h', self.code, off, d)
            elif kind == 'rel24':
                d = val - base
                d &= 0xffffff
                self.code[off] = d & 0xff
                self.code[off + 1] = (d >> 8) & 0xff
                self.code[off + 2] = (d >> 16) & 0xff
            elif kind in ('abs16', 'imm16'):
                struct.pack_into('<H', self.code, off, val & 0xffff)
            elif kind in ('abs24', 'imm24'):
                val &= 0xffffff
                self.code[off] = val & 0xff
                self.code[off + 1] = (val >> 8) & 0xff
                self.code[off + 2] = (val >> 16) & 0xff

    def build_exf(self, entry_label=None):
        self.resolve()
        entry = self.labels[entry_label] if entry_label else self.org
        hdr = struct.pack('<IIII', self.org, entry, 0, 0)
        return hdr + bytes(self.code)

    # ---- Register helpers ----
    @staticmethod
    def _d(r):
        return REGS_D[r.lower()]

    @staticmethod
    def _a(r):
        return REGS_A[r.lower()]

    # ---- Data movement ----
    def mov_dd(self, dn, dm):  # Dm = Dn
        self.emit8(0x80 + (self._d(dn) << 2) + self._d(dm))

    def mov_da(self, dm, an):  # An = Dm
        self.emit8(0xf2)
        self.emit8(0x30 + (self._d(dm) << 2) + self._a(an))

    def mov_ad(self, an, dm):  # Dm = An
        self.emit8(0xf2)
        self.emit8(0xf0 + (self._a(an) << 2) + self._d(dm))

    def mov_aa(self, an, am):  # Am = An
        self.emit8(0xf2)
        self.emit8(0x70 + (self._a(an) << 2) + self._a(am))

    def mov_imm16_d(self, imm, dn):
        self.emit8(0xf8 + self._d(dn))
        if isinstance(imm, int):
            self.emit16(imm)
        else:
            self._fix('imm16', imm)

    def mov_imm16_a(self, imm, an):
        self.emit8(0xdc + self._a(an))
        if isinstance(imm, int):
            self.emit16(imm)
        else:
            self._fix('imm16', imm)

    def mov_imm24_d(self, imm, dn):
        self.emit8(0xf4)
        self.emit8(0x70 + self._d(dn))
        if isinstance(imm, int):
            self.emit24(imm)
        else:
            self._fix('imm24', imm)

    def mov_imm24_a(self, imm, an):
        self.emit8(0xf4)
        self.emit8(0x74 + self._a(an))
        if isinstance(imm, int):
            self.emit24(imm)
        else:
            self._fix('imm24', imm)

    # 16-bit load/store: (An), (d8,An), (d16,An), (Di,An), (abs24)
    def mov_ld_ind(self, an, dm):  # Dm = mem16(An)
        self.emit8(0x20 + (self._a(an) << 2) + self._d(dm))

    def mov_st_ind(self, dm, an):  # mem16(An) = Dm
        self.emit8(0x00 + (self._a(an) << 2) + self._d(dm))

    def mov_ld_d8(self, d8, an, dm):  # Dm = mem16(An+d8)
        self.emit8(0x60 + (self._a(an) << 2) + self._d(dm))
        self.emit8(d8)

    def mov_st_d8(self, dm, d8, an):  # mem16(An+d8) = Dm
        self.emit8(0x40 + (self._a(an) << 2) + self._d(dm))
        self.emit8(d8)

    def mov_ld_idx(self, di, an, dm):  # Dm = mem16(An+Di)
        self.emit8(0xf1)
        self.emit8(0x40 + (self._d(di) << 4) + (self._a(an) << 2) + self._d(dm))

    def mov_st_idx(self, dm, di, an):  # mem16(An+Di) = Dm
        self.emit8(0xf1)
        self.emit8(0xc0 + (self._d(di) << 4) + (self._a(an) << 2) + self._d(dm))

    def mov_ld_abs24(self, addr, dn):  # Dn = mem16(abs24)
        self.emit8(0xf4)
        self.emit8(0x48 + self._d(dn))
        if isinstance(addr, int):
            self.emit24(addr)
        else:
            self._fix('abs24', addr)

    def mov_st_abs24(self, dn, addr):  # mem16(abs24) = Dn
        self.emit8(0xf4)
        self.emit8(0x40 + self._d(dn))
        if isinstance(addr, int):
            self.emit24(addr)
        else:
            self._fix('abs24', addr)

    # 8-bit load/store
    def movbu_ld_ind(self, an, dm):  # Dm = u8(mem[An])
        self.emit8(0x30 + (self._a(an) << 2) + self._d(dm))

    def movb_st_ind(self, dm, an):  # mem8(An) = Dm
        self.emit8(0x10 + (self._d(dm) << 2) + self._a(an))

    def movbu_ld_idx(self, di, an, dm):  # Dm = u8(mem[An+Di])
        self.emit8(0xf0)
        self.emit8(0x80 + (self._d(di) << 4) + (self._a(an) << 2) + self._d(dm))

    def movb_ld_idx(self, di, an, dm):  # Dm = s8(mem[An+Di])
        self.emit8(0xf0)
        self.emit8(0x40 + (self._d(di) << 4) + (self._a(an) << 2) + self._d(dm))

    def movb_st_idx(self, dm, di, an):  # mem8(An+Di) = Dm
        self.emit8(0xf0)
        self.emit8(0xc0 + (self._d(di) << 4) + (self._a(an) << 2) + self._d(dm))

    def movbu_ld_abs16(self, addr, dn):
        self.emit8(0xcc + self._d(dn))
        self.emit16(addr)

    def movb_st_abs16(self, dn, addr):
        self.emit8(0xc4 + self._d(dn))
        self.emit16(addr)

    def movbu_ld_abs24(self, addr, dn):
        self.emit8(0xf4)
        self.emit8(0x4c + self._d(dn))
        if isinstance(addr, int):
            self.emit24(addr)
        else:
            self._fix('abs24', addr)

    def movb_st_abs24(self, dn, addr):
        self.emit8(0xf4)
        self.emit8(0x44 + self._d(dn))
        if isinstance(addr, int):
            self.emit24(addr)
        else:
            self._fix('abs24', addr)

    # 24-bit stack / pointer load/store
    def mov_ld_d8_a(self, d8, an, am):  # Am = mem24(An+d8)
        self.emit8(0x70 + (self._a(an) << 2) + self._a(am))
        self.emit8(d8)

    def mov_st_d8_a(self, am, d8, an):  # mem24(An+d8) = Am
        self.emit8(0x50 + (self._a(an) << 2) + self._a(am))
        self.emit8(d8)

    def movx_ld_d8(self, d8, an, dm):  # Dm = mem24(An+d8)
        self.emit8(0xf5)
        self.emit8(0x70 + (self._a(an) << 2) + self._d(dm))
        self.emit8(d8)

    def movx_st_d8(self, dm, d8, an):  # mem24(An+d8) = Dm
        self.emit8(0xf5)
        self.emit8(0x50 + (self._a(an) << 2) + self._d(dm))
        self.emit8(d8)

    # ---- Arithmetic & logic ----
    def add_dd(self, dn, dm):  # Dm += Dn
        self.emit8(0x90 + (self._d(dn) << 2) + self._d(dm))

    def sub_dd(self, dn, dm):  # Dm -= Dn
        self.emit8(0xa0 + (self._d(dn) << 2) + self._d(dm))

    def add_da(self, dm, an):  # An += Dm
        self.emit8(0xf2)
        self.emit8(0x00 + (self._d(dm) << 2) + self._a(an))

    def sub_da(self, dm, an):  # An -= Dm
        self.emit8(0xf2)
        self.emit8(0x10 + (self._d(dm) << 2) + self._a(an))

    def add_imm8_d(self, imm, dn):
        self.emit8(0xd4 + self._d(dn))
        self.emit8(imm)

    def add_imm8_a(self, imm, an):
        self.emit8(0xd0 + self._a(an))
        self.emit8(imm)

    def add_imm16_d(self, imm, dn):
        self.emit8(0xf7)
        self.emit8(0x18 + self._d(dn))
        self.emit16(imm)

    def sub_imm16_d(self, imm, dn):
        self.emit8(0xf7)
        self.emit8(0x1c + self._d(dn))
        self.emit16(imm)

    def add_imm16_a(self, imm, an):
        self.emit8(0xf7)
        self.emit8(0x08 + self._a(an))
        self.emit16(imm)

    def sub_imm16_a(self, imm, an):
        self.emit8(0xf7)
        self.emit8(0x0c + self._a(an))
        self.emit16(imm)

    def cmp_dd(self, dn, dm):  # Dm - Dn
        self.emit8(0xf3)
        self.emit8(0x90 + (self._d(dn) << 2) + self._d(dm))

    def cmp_imm8_d(self, imm, dn):
        self.emit8(0xd8 + self._d(dn))
        self.emit8(imm)

    def cmp_imm16_d(self, imm, dn):
        self.emit8(0xf7)
        self.emit8(0x48 + self._d(dn))
        self.emit16(imm)

    def and_dd(self, dn, dm):
        self.emit8(0xf3)
        self.emit8(0x00 + (self._d(dn) << 2) + self._d(dm))

    def or_dd(self, dn, dm):
        self.emit8(0xf3)
        self.emit8(0x10 + (self._d(dn) << 2) + self._d(dm))

    def xor_dd(self, dn, dm):
        self.emit8(0xf3)
        self.emit8(0x20 + (self._d(dn) << 2) + self._d(dm))

    def and_imm16_d(self, imm, dn):
        self.emit8(0xf7)
        self.emit8(0x00 + self._d(dn))
        self.emit16(imm)

    def or_imm16_d(self, imm, dn):
        self.emit8(0xf7)
        self.emit8(0x40 + self._d(dn))
        self.emit16(imm)

    def xor_imm16_d(self, imm, dn):
        self.emit8(0xf7)
        self.emit8(0x4c + self._d(dn))
        self.emit16(imm)

    def not_d(self, dn):
        self.emit8(0xf3)
        self.emit8(0xe4 + self._d(dn))

    def extx(self, dn):
        self.emit8(0xb0 + self._d(dn))

    def extxu(self, dn):
        self.emit8(0xb4 + self._d(dn))

    def extxb(self, dn):
        self.emit8(0xb8 + self._d(dn))

    def extxbu(self, dn):
        self.emit8(0xbc + self._d(dn))

    def asr(self, dn):
        self.emit8(0xf3)
        self.emit8(0x38 + self._d(dn))

    def lsr(self, dn):
        self.emit8(0xf3)
        self.emit8(0x3c + self._d(dn))

    def mul(self, dn, dm):  # Dm = (Dm*Dn)[0..15], MDR = [16..31]
        self.emit8(0xf3)
        self.emit8(0x40 + (self._d(dn) << 2) + self._d(dm))

    def mulu(self, dn, dm):
        self.emit8(0xf3)
        self.emit8(0x50 + (self._d(dn) << 2) + self._d(dm))

    def divu(self, dn, dm):  # (MDR<<16|Dm)/Dn -> Dm=quot, MDR=rem
        self.emit8(0xf3)
        self.emit8(0x60 + (self._d(dn) << 2) + self._d(dm))

    def mov_mdr_d(self, dn):
        self.emit8(0xf3)
        self.emit8(0xc0 + (self._d(dn) << 2))

    def mov_d_mdr(self, dn):
        self.emit8(0xf3)
        self.emit8(0xe0 + self._d(dn))

    # ---- Branches & calls ----
    def _br(self, op, lbl):
        self.emit8(op)
        self._fix('rel8', lbl)

    def blt(self, lbl): self._br(0xe0, lbl)
    def bgt(self, lbl): self._br(0xe1, lbl)
    def bge(self, lbl): self._br(0xe2, lbl)
    def ble(self, lbl): self._br(0xe3, lbl)
    def bcs(self, lbl): self._br(0xe4, lbl)
    def bhi(self, lbl): self._br(0xe5, lbl)
    def bcc(self, lbl): self._br(0xe6, lbl)
    def bls(self, lbl): self._br(0xe7, lbl)
    def beq(self, lbl): self._br(0xe8, lbl)
    def bne(self, lbl): self._br(0xe9, lbl)
    def bra(self, lbl): self._br(0xea, lbl)

    def jmp(self, lbl):
        self.emit8(0xfc)
        self._fix('rel16', lbl)

    def jsr(self, lbl):
        self.emit8(0xfd)
        self._fix('rel16', lbl)

    def rts(self):
        self.emit8(0xfe)
