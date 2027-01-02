// Cycle-exact Commodore PET 8096 simulator for DOOM/8096
// Ported from sim.c: 6502 CPU, 32K+64K RAM, 6545 CRTC (scanline-exact), VIA Timer 1 + CB2 sound events.

const CY = new Uint8Array([
  7,6,0,0,0,3,5,0,3,2,2,0,0,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
  6,6,0,0,3,3,5,0,4,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
  6,6,0,0,0,3,5,0,3,2,2,0,3,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
  6,6,0,0,0,3,5,0,4,2,2,0,5,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
  0,6,0,0,3,3,3,0,2,0,2,0,4,4,4,0, 2,6,0,0,4,4,4,0,2,5,2,0,0,5,0,0,
  2,6,2,0,3,3,3,0,2,2,2,0,4,4,4,0, 2,5,0,0,4,4,4,0,2,4,2,0,4,4,4,0,
  2,6,0,0,3,3,5,0,2,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
  2,6,0,0,3,3,5,0,2,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
]);

const BRANCH_FLAGS = [0x80, 0x40, 1, 2];
const CRTC_INIT = [49, 40, 41, 15, 40, 3, 25, 33, 0, 7, 0, 0, 16, 0];

export class Pet8096 {
  constructor() {
    this.ram = new Uint8Array(0x8000);
    this.scr = new Uint8Array(0x800);
    this.ext = new Uint8Array(0x10000);
    this.io = new Uint8Array(0x800);
    this.crtc = new Uint8Array(18);
    this.kb = new Uint8Array(16);

    // Double-buffered scanline capture from CRTC
    this.dy1 = new Uint8Array(600);
    this.don1 = new Uint8Array(600);
    this.cap1 = new Uint8Array(600 * 48);

    this.da0 = new Uint16Array(600);
    this.dy0 = new Uint8Array(600);
    this.don0 = new Uint8Array(600);
    this.cap0 = new Uint8Array(600 * 48);

    this.soundEvents = [];
    this.recordSound = true;
    this.reset(0x0424);
  }

  reset(pc = 0x0424) {
    this.ram.fill(0);
    this.scr.fill(0);
    this.ext.fill(0);
    this.io.fill(0);
    this.crtc.fill(0);
    this.crtc.set(CRTC_INIT);
    this.kb.fill(0);

    this.dy1.fill(0);
    this.don1.fill(0);
    this.cap1.fill(0);
    this.da0.fill(0);
    this.dy0.fill(0);
    this.don0.fill(0);
    this.cap0.fill(0);

    this.ctrl = 0;
    this.a = 0;
    this.x = 0;
    this.y = 0;
    this.s = 0xff;
    this.p = 0x34;
    this.pc = pc & 0xffff;
    this.irq = 0;
    this.idx = 0;
    this.port = 0xff;
    this.ier = 0;

    this.cyc = 0;
    this.t1 = 0;
    this.t1on = 0;
    this.t1arm = 0;

    this.nl = 0;
    this.ch = 0;
    this.yc = 0;
    this.adj = -1;
    this.ma = 0;
    this.row = 0;
    this.de = 0;
    this.line = 0;
    this.len = 0;

    this.soundEvents.length = 0;
  }

  loadPrg(bytes, startPc = 0x0424) {
    this.reset(startPc);
    const addr = bytes[0] | (bytes[1] << 8);
    for (let i = 2; i < bytes.length; i++) {
      const a = addr + (i - 2);
      if (a < 0x8000) this.ram[a] = bytes[i];
    }
  }

  setKey(row, bit, down) {
    const r = row & 15;
    if (down) this.kb[r] |= (1 << bit);
    else this.kb[r] &= ~(1 << bit);
  }

  rd(a) {
    a &= 0xffff;
    if (a < 0x8000) return this.ram[a];
    const ctrl = this.ctrl;
    if (((ctrl & 0x20) || !(ctrl & 0x80)) && a < 0x9000) {
      return this.scr[a & 0x7ff];
    }
    if (((ctrl & 0x40) || !(ctrl & 0x80)) && a >= 0xe800 && a < 0xf000) {
      if (a === 0xe812) {
        this.irq = 0;
        return (~this.kb[this.io[0x10] & 15]) & 0xff;
      }
      if (a === 0xe84f) return this.port;
      if (a === 0xe840) return this.line < 16 ? 0xdf : 0xff;
      if (a === 0xe881) return this.idx < 18 ? this.crtc[this.idx] : 0;
      if (a === 0xe844) {
        this.t1on &= ~2;
        return (this.t1 - this.cyc - 4) & 0xff;
      }
      if (a === 0xe845) return ((this.t1 - this.cyc - 4) >> 8) & 0xff;
      if (a === 0xe84d) return (this.t1on & 2) ? 0x40 : 0;
      return this.io[a & 0x7ff];
    }
    if (ctrl & 0x80) {
      if (a < 0xc000) return this.ext[((ctrl & 4) ? 0x4000 : 0) + (a - 0x8000)];
      return this.ext[0x8000 + ((ctrl & 8) ? 0x4000 : 0) + (a - 0xc000)];
    }
    return 0x60; // RTS for unmapped ROM calls (e.g. $ffd2)
  }

  rd16(a) {
    return this.rd(a) | (this.rd((a + 1) & 0xffff) << 8);
  }

  wr(a, v) {
    a &= 0xffff;
    v &= 0xff;
    if (a < 0x8000) {
      this.ram[a] = v;
      return;
    }
    if (a === 0xfff0) {
      this.ctrl = v;
      return;
    }
    const ctrl = this.ctrl;
    if (((ctrl & 0x20) || !(ctrl & 0x80)) && a < 0x9000) {
      const o = a & 0x7ff;
      this.scr[o] = v;
      if (this.line > 0 && this.line <= 600 && this.don0[this.line - 1]) {
        const k = (o - this.da0[this.line - 1] * 2) & 0x7ff;
        if (k < 48 && this.nl - 51 + (k >> 1) > this.cyc + 4) {
          this.cap0[(this.line - 1) * 48 + k] = v;
        }
      }
      return;
    }
    if (((ctrl & 0x40) || !(ctrl & 0x80)) && a >= 0xe800 && a < 0xf000) {
      if (this.recordSound && (a === 0xe848 || a === 0xe84a || a === 0xe84b)) {
        this.soundEvents.push(this.cyc, a & 0xf, v);
      }
      if (a === 0xe84e) {
        if (v & 0x80) this.ier |= v & 0x7f;
        else this.ier &= ~v;
      }
      if (a === 0xe845) {
        this.t1 = this.cyc + 5 + (this.io[0x44] | (v << 8));
        this.t1on = 1;
        this.t1arm = 1;
        this.io[0x47] = v;
      }
      if (a === 0xe844) this.io[0x46] = v;
      if (a === 0xe846) this.io[0x44] = v;
      if (a === 0xe847) this.t1on &= ~2;
      if (a === 0xe880) {
        this.idx = v;
      } else if (a === 0xe881) {
        if (this.idx < 18) this.crtc[this.idx] = v;
      } else {
        this.io[a & 0x7ff] = v;
      }
      return;
    }
    if (ctrl & 0x80) {
      if (a < 0xc000) {
        if (!(ctrl & 1)) this.ext[((ctrl & 4) ? 0x4000 : 0) + (a - 0x8000)] = v;
      } else if (!(ctrl & 2)) {
        this.ext[0x8000 + ((ctrl & 8) ? 0x4000 : 0) + (a - 0xc000)] = v;
      }
    }
  }

  chip() {
    const r = this.crtc;
    let nf = 0;
    if (this.adj >= 0) {
      if (++this.adj >= r[5]) nf = 1;
    } else if (this.yc === r[9]) {
      this.yc = 0;
      this.row += r[1];
      if (this.ch === r[4]) {
        this.ch = (this.ch + 1) & 127;
        if (r[5]) this.adj = 0;
        else nf = 1;
      } else {
        this.ch = (this.ch + 1) & 127;
      }
    } else {
      this.yc = (this.yc + 1) & 31;
    }

    if (nf) {
      this.adj = -1;
      this.ch = 0;
      this.yc = 0;
      this.ma = this.row = ((r[12] & 3) << 8) | r[13];
      this.de = 1;
    }
    if (this.ch === r[6]) this.de = 0;

    if (this.ch === r[7] && this.yc === 0 && this.adj < 1 && this.line > 16) {
      this.irq = 1;
      this.len = this.line;
      this.line = 0;
      this.dy1.set(this.dy0);
      this.don1.set(this.don0);
      this.cap1.set(this.cap0);
      this.don0.fill(0);
    }

    if (this.line < 600) {
      if (this.de && this.adj < 0) {
        const base = this.row * 2;
        const off = this.line * 48;
        for (let k = 0; k < 48; k++) {
          this.cap0[off + k] = this.scr[(base + k) & 0x7ff];
        }
      }
      this.da0[this.line] = this.row;
      this.dy0[this.line] = this.yc;
      this.don0[this.line] = (this.de && this.adj < 0) ? 1 : 0;
    }
    this.line++;
    this.nl += r[0] + 1;
  }

  runCycles(maxCycles, stopPc = -1) {
    const end = this.cyc + maxCycles;
    const ram = this.ram;
    while (this.cyc < end) {
      if (this.pc === stopPc) return true;
      while (this.cyc >= this.nl) this.chip();

      if (this.t1arm && this.cyc >= this.t1) {
        this.t1on |= 2;
        if (this.io[0x4b] & 0x40) {
          this.t1 += (this.io[0x46] | (this.io[0x47] << 8)) + 2;
        } else {
          this.t1arm = 0;
        }
      }

      if ((this.irq || ((this.ier & 0x40) && (this.t1on & 2))) && !(this.p & 4)) {
        ram[0x100 + this.s] = (this.pc >> 8) & 0xff; this.s = (this.s - 1) & 0xff;
        ram[0x100 + this.s] = this.pc & 0xff; this.s = (this.s - 1) & 0xff;
        ram[0x100 + this.s] = (this.p & ~0x10) | 0x20; this.s = (this.s - 1) & 0xff;
        this.p |= 4;
        this.cyc += 7;
        if (this.ctrl & 0x80) {
          this.pc = this.rd16(0xfffe);
        } else {
          ram[0x100 + this.s] = this.a; this.s = (this.s - 1) & 0xff;
          ram[0x100 + this.s] = this.x; this.s = (this.s - 1) & 0xff;
          ram[0x100 + this.s] = this.y; this.s = (this.s - 1) & 0xff;
          this.pc = this.rd16(0x90);
          this.cyc += 29;
        }
      }

      const pc = this.pc;
      const op = this.rd(pc);
      let c = CY[op];
      if (!c) throw new Error(`Bad opcode 0x${op.toString(16)} at 0x${pc.toString(16)}`);
      this.pc = (pc + 1) & 0xffff;

      const lo = op & 3;
      const md = (op >> 2) & 7;
      const hi = op >> 5;
      const store = (lo === 1 && hi === 4) || (lo === 2 && hi === 4) || (lo === 0 && hi === 4);
      let ea = 0;
      let px = 0;

      if (lo === 1) {
        let v, b;
        switch (md) {
          case 0:
            v = (this.rd(this.pc) + this.x) & 0xff;
            this.pc = (this.pc + 1) & 0xffff;
            ea = ram[v] | (ram[(v + 1) & 0xff] << 8);
            break;
          case 1:
            ea = this.rd(this.pc);
            this.pc = (this.pc + 1) & 0xffff;
            break;
          case 2:
            ea = this.pc;
            this.pc = (this.pc + 1) & 0xffff;
            break;
          case 3:
            ea = this.rd16(this.pc);
            this.pc = (this.pc + 2) & 0xffff;
            break;
          case 4:
            v = this.rd(this.pc);
            this.pc = (this.pc + 1) & 0xffff;
            b = ram[v] | (ram[(v + 1) & 0xff] << 8);
            ea = (b + this.y) & 0xffff;
            px = ((b ^ ea) >> 8) & 1;
            break;
          case 5:
            ea = (this.rd(this.pc) + this.x) & 0xff;
            this.pc = (this.pc + 1) & 0xffff;
            break;
          case 6:
            b = this.rd16(this.pc);
            this.pc = (this.pc + 2) & 0xffff;
            ea = (b + this.y) & 0xffff;
            px = ((b ^ ea) >> 8) & 1;
            break;
          default:
            b = this.rd16(this.pc);
            this.pc = (this.pc + 2) & 0xffff;
            ea = (b + this.x) & 0xffff;
            px = ((b ^ ea) >> 8) & 1;
            break;
        }
        if (px && !store) c++;
        switch (hi) {
          case 0: this.a |= this.rd(ea); this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2); break;
          case 1: this.a &= this.rd(ea); this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2); break;
          case 2: this.a ^= this.rd(ea); this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2); break;
          case 3: {
            const val = this.rd(ea);
            const cy = this.p & 1;
            const r = this.a + val + cy;
            this.p = (this.p & ~0x41) | (r > 255 ? 1 : 0) | (((this.a ^ r) & (val ^ r) & 0x80) ? 0x40 : 0);
            this.a = r & 0xff;
            this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2);
            break;
          }
          case 4: this.wr(ea, this.a); break;
          case 5: this.a = this.rd(ea); this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2); break;
          case 6: {
            const d = this.a - this.rd(ea);
            this.p = (this.p & ~1) | (d >= 0 ? 1 : 0);
            const d8 = d & 0xff;
            this.p = (this.p & 0x7d) | (d8 & 0x80) | (d8 ? 0 : 2);
            break;
          }
          default: {
            const val = (~this.rd(ea)) & 0xff;
            const cy = this.p & 1;
            const r = this.a + val + cy;
            this.p = (this.p & ~0x41) | (r > 255 ? 1 : 0) | (((this.a ^ r) & (val ^ r) & 0x80) ? 0x40 : 0);
            this.a = r & 0xff;
            this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2);
            break;
          }
        }
      } else if ((op & 0x1f) === 0x10) {
        const t = (this.p & BRANCH_FLAGS[op >> 6]) ? 1 : 0;
        let d = this.rd(this.pc);
        this.pc = (this.pc + 1) & 0xffff;
        if (d & 0x80) d -= 256;
        if (t === ((op >> 5) & 1)) {
          c++;
          const b = this.pc;
          this.pc = (this.pc + d) & 0xffff;
          if ((b ^ this.pc) >> 8) c++;
        }
      } else if (lo === 2 && (md === 1 || md === 3 || md === 5 || md === 7 || (md === 0 && hi === 5))) {
        const yy = (hi === 4 || hi === 5);
        const r = yy ? this.y : this.x;
        let b;
        switch (md) {
          case 0: ea = this.pc; this.pc = (this.pc + 1) & 0xffff; break;
          case 1: ea = this.rd(this.pc); this.pc = (this.pc + 1) & 0xffff; break;
          case 3: ea = this.rd16(this.pc); this.pc = (this.pc + 2) & 0xffff; break;
          case 5: ea = (this.rd(this.pc) + r) & 0xff; this.pc = (this.pc + 1) & 0xffff; break;
          default:
            b = this.rd16(this.pc);
            this.pc = (this.pc + 2) & 0xffff;
            ea = (b + r) & 0xffff;
            px = ((b ^ ea) >> 8) & 1;
            break;
        }
        if (hi === 4) {
          this.wr(ea, this.x);
        } else if (hi === 5) {
          this.x = this.rd(ea);
          this.p = (this.p & 0x7d) | (this.x & 0x80) | (this.x ? 0 : 2);
          if (px) c++;
        } else {
          let v = this.rd(ea);
          const cy = this.p & 1;
          switch (hi) {
            case 0: this.p = (this.p & ~1) | (v >> 7); v = (v << 1) & 0xff; break;
            case 1: this.p = (this.p & ~1) | (v >> 7); v = ((v << 1) | cy) & 0xff; break;
            case 2: this.p = (this.p & ~1) | (v & 1); v = v >> 1; break;
            case 3: this.p = (this.p & ~1) | (v & 1); v = (v >> 1) | (cy << 7); break;
            case 6: v = (v - 1) & 0xff; break;
            default: v = (v + 1) & 0xff; break;
          }
          this.p = (this.p & 0x7d) | (v & 0x80) | (v ? 0 : 2);
          this.wr(ea, v);
        }
      } else if (lo === 0 && hi >= 4 && (md === 0 || md === 1 || md === 3 || md === 5 || md === 7)) {
        let b;
        switch (md) {
          case 0: ea = this.pc; this.pc = (this.pc + 1) & 0xffff; break;
          case 1: ea = this.rd(this.pc); this.pc = (this.pc + 1) & 0xffff; break;
          case 3: ea = this.rd16(this.pc); this.pc = (this.pc + 2) & 0xffff; break;
          case 5: ea = (this.rd(this.pc) + this.x) & 0xff; this.pc = (this.pc + 1) & 0xffff; break;
          default:
            b = this.rd16(this.pc);
            this.pc = (this.pc + 2) & 0xffff;
            ea = (b + this.x) & 0xffff;
            px = ((b ^ ea) >> 8) & 1;
            break;
        }
        if (hi === 4) {
          this.wr(ea, this.y);
        } else if (hi === 5) {
          this.y = this.rd(ea);
          this.p = (this.p & 0x7d) | (this.y & 0x80) | (this.y ? 0 : 2);
          if (px) c++;
        } else {
          const d = (hi === 6 ? this.y : this.x) - this.rd(ea);
          this.p = (this.p & ~1) | (d >= 0 ? 1 : 0);
          const d8 = d & 0xff;
          this.p = (this.p & 0x7d) | (d8 & 0x80) | (d8 ? 0 : 2);
        }
      } else {
        switch (op) {
          case 0x24:
          case 0x2c: {
            if (op === 0x24) {
              ea = this.rd(this.pc);
              this.pc = (this.pc + 1) & 0xffff;
            } else {
              ea = this.rd16(this.pc);
              this.pc = (this.pc + 2) & 0xffff;
            }
            const v = this.rd(ea);
            this.p = (this.p & 0x3d) | (v & 0xc0) | ((v & this.a) ? 0 : 2);
            break;
          }
          case 0x4c:
            this.pc = this.rd16(this.pc);
            break;
          case 0x6c:
            this.pc = this.rd16(this.rd16(this.pc));
            break;
          case 0x20: {
            ea = this.rd16(this.pc);
            const b = (this.pc + 1) & 0xffff;
            ram[0x100 + this.s] = (b >> 8) & 0xff; this.s = (this.s - 1) & 0xff;
            ram[0x100 + this.s] = b & 0xff; this.s = (this.s - 1) & 0xff;
            this.pc = ea;
            break;
          }
          case 0x60:
          case 0x40: {
            if (op === 0x40) {
              this.s = (this.s + 1) & 0xff;
              this.p = ram[0x100 + this.s];
            }
            this.s = (this.s + 1) & 0xff;
            const l = ram[0x100 + this.s];
            this.s = (this.s + 1) & 0xff;
            const h = ram[0x100 + this.s];
            this.pc = ((l | (h << 8)) + (op === 0x60 ? 1 : 0)) & 0xffff;
            break;
          }
          case 0x08: ram[0x100 + this.s] = this.p | 0x30; this.s = (this.s - 1) & 0xff; break;
          case 0x28: this.s = (this.s + 1) & 0xff; this.p = ram[0x100 + this.s]; break;
          case 0x48: ram[0x100 + this.s] = this.a; this.s = (this.s - 1) & 0xff; break;
          case 0x68:
            this.s = (this.s + 1) & 0xff;
            this.a = ram[0x100 + this.s];
            this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2);
            break;
          case 0x18: this.p &= ~1; break;
          case 0x38: this.p |= 1; break;
          case 0x58: this.p &= ~4; break;
          case 0x78: this.p |= 4; break;
          case 0xb8: this.p &= ~0x40; break;
          case 0xd8: this.p &= ~8; break;
          case 0x88: this.y = (this.y - 1) & 0xff; this.p = (this.p & 0x7d) | (this.y & 0x80) | (this.y ? 0 : 2); break;
          case 0xa8: this.y = this.a; this.p = (this.p & 0x7d) | (this.y & 0x80) | (this.y ? 0 : 2); break;
          case 0xc8: this.y = (this.y + 1) & 0xff; this.p = (this.p & 0x7d) | (this.y & 0x80) | (this.y ? 0 : 2); break;
          case 0xe8: this.x = (this.x + 1) & 0xff; this.p = (this.p & 0x7d) | (this.x & 0x80) | (this.x ? 0 : 2); break;
          case 0xca: this.x = (this.x - 1) & 0xff; this.p = (this.p & 0x7d) | (this.x & 0x80) | (this.x ? 0 : 2); break;
          case 0x8a: this.a = this.x; this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2); break;
          case 0x98: this.a = this.y; this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2); break;
          case 0xaa: this.x = this.a; this.p = (this.p & 0x7d) | (this.x & 0x80) | (this.x ? 0 : 2); break;
          case 0x9a: this.s = this.x; break;
          case 0xba: this.x = this.s; this.p = (this.p & 0x7d) | (this.x & 0x80) | (this.x ? 0 : 2); break;
          case 0xea: break;
          case 0x0a:
            this.p = (this.p & ~1) | (this.a >> 7);
            this.a = (this.a << 1) & 0xff;
            this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2);
            break;
          case 0x4a:
            this.p = (this.p & ~1) | (this.a & 1);
            this.a >>= 1;
            this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2);
            break;
          case 0x2a: {
            const v = this.p & 1;
            this.p = (this.p & ~1) | (this.a >> 7);
            this.a = ((this.a << 1) | v) & 0xff;
            this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2);
            break;
          }
          case 0x6a: {
            const v = this.p & 1;
            this.p = (this.p & ~1) | (this.a & 1);
            this.a = (this.a >> 1) | (v << 7);
            this.p = (this.p & 0x7d) | (this.a & 0x80) | (this.a ? 0 : 2);
            break;
          }
          default:
            this.pc = pc;
            throw new Error(`Unsupported opcode 0x${op.toString(16)} at 0x${pc.toString(16)}`);
        }
      }
      this.cyc += c;
    }
    return false;
  }

  // Render the last complete CRTC frame (384 x height grayscale 0/255)
  renderBeam(out, charRom, height = 176) {
    if (this.len <= 0) return false;
    // Find start of main active display (skipping short post-vsync tail + vertical blank)
    let first = 0;
    let run = 0;
    for (let l = 0; l < this.len; l++) {
      if (this.don1[l]) {
        run++;
        if (run >= 16) {
          first = l - run + 1;
          break;
        }
      } else {
        run = 0;
      }
    }
    const lines = Math.min(height, Math.max(0, this.len - first));
    for (let y = 0; y < lines; y++) {
      const l = first + y;
      const rowOff = y * 384;
      if (!this.don1[l]) {
        out.fill(0, rowOff, rowOff + 384);
        continue;
      }
      const py = this.dy1[l] & 7;
      const capOff = l * 48;
      for (let k = 0; k < 48; k++) {
        const ch = this.cap1[capOff + k];
        const inv = (ch & 0x80) ? 0xff : 0x00;
        const bits = charRom[((ch & 0x7f) << 3) | py] ^ inv;
        const pxOff = rowOff + (k << 3);
        out[pxOff]     = (bits & 0x80) ? 255 : 0;
        out[pxOff + 1] = (bits & 0x40) ? 255 : 0;
        out[pxOff + 2] = (bits & 0x20) ? 255 : 0;
        out[pxOff + 3] = (bits & 0x10) ? 255 : 0;
        out[pxOff + 4] = (bits & 0x08) ? 255 : 0;
        out[pxOff + 5] = (bits & 0x04) ? 255 : 0;
        out[pxOff + 6] = (bits & 0x02) ? 255 : 0;
        out[pxOff + 7] = (bits & 0x01) ? 255 : 0;
      }
    }
    if (lines < height) {
      out.fill(0, lines * 384);
    }
    return true;
  }
}
