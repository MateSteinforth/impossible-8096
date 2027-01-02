// VIA 6522 CB2 Shift Register synthesizer (1 MHz CPU clock)
// Replays (cyc, reg & 0xf, val) events for $e848 (T2L-L), $e84a (SR), $e84b (ACR)

class PetCb2Processor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.t2cl = 0;
    this.sr = 0;
    this.acr = 0x40;
    this.muted = false;

    this.cyc = 0;
    this.baseCyc = -1;
    this.cycPerSample = 1000000 / sampleRate;

    this.queue = []; // flat [cyc, reg, val, ...]
    this.qIdx = 0;

    this.shiftTimer = 0;
    this.bit = 0;
    this.dcPrev = 0;
    this.dcOut = 0;

    this.port.onmessage = (e) => {
      const msg = e.data;
      if (!msg) return;
      if (msg.type === 'mute') {
        this.muted = !!msg.muted;
      } else if (msg.type === 'reset') {
        this.queue.length = 0;
        this.qIdx = 0;
        this.baseCyc = -1;
        this.cyc = 0;
        this.sr = 0;
        this.acr = 0x40;
        this.t2cl = 0;
      } else if (msg.type === 'events' && msg.data) {
        const arr = msg.data;
        if (this.baseCyc < 0 && arr.length >= 3) {
          this.baseCyc = arr[0];
          this.cyc = arr[0];
        }
        for (let i = 0; i < arr.length; i++) {
          this.queue.push(arr[i]);
        }
        // Prevent unbounded lag if tab was backgrounded
        if (this.queue.length - this.qIdx > 12000) {
          this.qIdx = this.queue.length - 6000;
          this.cyc = this.queue[this.qIdx];
        }
      }
    };
  }

  applyReg(reg, val) {
    if (reg === 0x08) {
      this.t2cl = val & 0xff;
    } else if (reg === 0x0a) {
      this.sr = val & 0xff;
    } else if (reg === 0x0b) {
      this.acr = val & 0xff;
    }
  }

  process(_inputs, outputs) {
    const out = outputs[0]?.[0];
    if (!out) return true;

    if (this.qIdx >= this.queue.length && (this.acr & 0x1c) !== 0x10) {
      out.fill(0);
      return true;
    }

    const freeRun = (this.acr & 0x1c) === 0x10; // SR mode 4: free-running under T2
    const period = (this.t2cl + 2) * 2; // cycles per shift bit

    for (let i = 0; i < out.length; i++) {
      const targetCyc = this.cyc + this.cycPerSample;

      while (this.qIdx + 2 < this.queue.length && this.queue[this.qIdx] <= targetCyc) {
        this.applyReg(this.queue[this.qIdx + 1], this.queue[this.qIdx + 2]);
        this.qIdx += 3;
      }

      if (freeRun && this.sr !== 0 && this.sr !== 0xff) {
        this.shiftTimer += this.cycPerSample;
        if (this.shiftTimer >= period) {
          const steps = (this.shiftTimer / period) | 0;
          this.shiftTimer -= steps * period;
          const rot = steps & 7;
          if (rot) {
            this.sr = ((this.sr << rot) | (this.sr >> (8 - rot))) & 0xff;
          }
        }
        this.bit = (this.sr >> 7) & 1;
      } else {
        this.bit = freeRun ? (this.sr & 1) : 0;
      }

      // DC-blocking filter
      const raw = this.bit ? 0.25 : -0.25;
      this.dcOut = raw - this.dcPrev + 0.995 * this.dcOut;
      this.dcPrev = raw;

      out[i] = this.muted ? 0 : this.dcOut;
      this.cyc = targetCyc;
    }

    // Compact consumed queue
    if (this.qIdx > 3000) {
      this.queue = this.queue.slice(this.qIdx);
      this.qIdx = 0;
    }

    return true;
  }
}

registerProcessor('pet-cb2-processor', PetCb2Processor);
