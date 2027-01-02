import { Pet8096 } from './pet8096.js?v=3';
import { CrtRenderer } from './crt-gl.js?v=3';

const START_PC = 0x0424;
const TITLE_PC = 0x0542;
const WIDTH = 384;
const HEIGHT = 176;

// PET 8096 keyboard matrix coordinates (row, bit) from inputs.py
const ACTIONS = {
  ahead:     [4, 1], // W
  back:      [2, 1], // S
  left:      [3, 0], // A
  right:     [3, 1], // D
  sideleft:  [5, 0], // Q
  sideright: [5, 1], // E
  fire:      [8, 2], // Space
  open:      [3, 4], // Return
};

const KEY_MAP = {
  KeyW: 'ahead',
  ArrowUp: 'ahead',
  Numpad8: 'ahead',
  KeyS: 'back',
  ArrowDown: 'back',
  Numpad2: 'back',
  KeyA: 'left',
  ArrowLeft: 'left',
  Numpad4: 'left',
  KeyD: 'right',
  ArrowRight: 'right',
  Numpad6: 'right',
  KeyQ: 'sideleft',
  KeyE: 'sideright',
  Space: 'fire',
  Numpad0: 'fire',
  KeyF: 'fire',
  KeyZ: 'fire',
  ControlLeft: 'fire',
  ControlRight: 'fire',
  Enter: 'open',
  NumpadEnter: 'open',
};

const canvas = document.getElementById('screen');
const crt = new CrtRenderer(canvas, WIDTH, HEIGHT);
const pixels = new Uint8Array(WIDTH * HEIGHT);
const pet = new Pet8096();

let charRom = null;
let prgBytes = null;
let speed = 1;
let audioCtx = null;
let audioNode = null;
let audioUnlocked = false;
let soundEnabled = true;

// Track active sources per action so keyboard + touch + gamepad don't clobber each other
const heldSources = {};
for (const act of Object.keys(ACTIONS)) heldSources[act] = new Set();

function syncAction(action) {
  const [row, bit] = ACTIONS[action];
  pet.setKey(row, bit, heldSources[action].size > 0);
}

function setAction(action, sourceId, down) {
  const set = heldSources[action];
  if (!set) return;
  if (down) set.add(sourceId);
  else set.delete(sourceId);
  syncAction(action);
}

function clearAllActions() {
  for (const act of Object.keys(ACTIONS)) {
    heldSources[act].clear();
    syncAction(act);
  }
}

async function initAudio() {
  if (audioCtx) {
    if (audioCtx.state === 'suspended') {
      await audioCtx.resume();
    }
    return;
  }
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC || !AC.prototype) return;
  try {
    audioCtx = new AC({ latencyHint: 'interactive' });
    if (audioCtx.audioWorklet) {
      await audioCtx.audioWorklet.addModule('./audio-worklet.js?v=3');
      audioNode = new AudioWorkletNode(audioCtx, 'pet-cb2-processor');
      audioNode.connect(audioCtx.destination);
      audioNode.port.postMessage({ type: 'mute', muted: !soundEnabled });
      audioUnlocked = true;
    }
  } catch (err) {
    console.warn('AudioWorklet unavailable:', err);
  }
}

function unlockAudioOnGesture() {
  if (!audioUnlocked) {
    initAudio();
  } else if (audioCtx && audioCtx.state === 'suspended') {
    audioCtx.resume();
  }
}

function bootGame(skipPrecalc = true) {
  clearAllActions();
  pet.loadPrg(prgBytes, START_PC);
  pet.recordSound = false;
  if (skipPrecalc) {
    // Fast-forward the ~8s table precalc (~400 frames) until .title
    for (let i = 0; i < 600; i++) {
      if (pet.runCycles(20032, TITLE_PC)) break;
    }
  }
  pet.soundEvents.length = 0;
  pet.recordSound = true;
  if (audioNode) {
    audioNode.port.postMessage({ type: 'reset' });
  }
}

function handleResize() {
  const stage = canvas.closest('.stage');
  const bezel = canvas.closest('.bezel');
  if (stage && bezel) {
    const cs = getComputedStyle(stage);
    const availW = stage.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const availH = stage.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    const aspect = 4 / 3;
    let w = availW;
    let h = w / aspect;
    if (h > availH) {
      h = availH;
      w = h * aspect;
    }
    bezel.style.width = `${Math.floor(w)}px`;
    bezel.style.height = `${Math.floor(h)}px`;
  }
  const rect = canvas.getBoundingClientRect();
  crt.resize(rect.width, rect.height);
}

// Keyboard listeners
window.addEventListener('keydown', (e) => {
  const act = KEY_MAP[e.code];
  if (!act) return;
  e.preventDefault();
  unlockAudioOnGesture();
  setAction(act, 'kbd:' + e.code, true);
});

window.addEventListener('keyup', (e) => {
  const act = KEY_MAP[e.code];
  if (!act) return;
  e.preventDefault();
  setAction(act, 'kbd:' + e.code, false);
});

window.addEventListener('blur', clearAllActions);

// Multi-touch / pointer buttons
document.querySelectorAll('[data-act]').forEach((btn) => {
  const act = btn.dataset.act;
  const down = (e) => {
    e.preventDefault();
    unlockAudioOnGesture();
    btn.classList.add('active');
    try { btn.setPointerCapture(e.pointerId); } catch {}
    setAction(act, 'ptr:' + e.pointerId, true);
  };
  const up = (e) => {
    e.preventDefault();
    btn.classList.remove('active');
    setAction(act, 'ptr:' + e.pointerId, false);
  };
  btn.addEventListener('pointerdown', down);
  btn.addEventListener('pointerup', up);
  btn.addEventListener('pointercancel', up);
  btn.addEventListener('contextmenu', (e) => e.preventDefault());
});

// Toolbar buttons
const btnSound = document.getElementById('btn-sound');
const btnCrt = document.getElementById('btn-crt');
const btnSpeed = document.getElementById('btn-speed');
const btnReset = document.getElementById('btn-reset');
const btnFull = document.getElementById('btn-full');

btnSound.addEventListener('click', async () => {
  soundEnabled = !soundEnabled;
  await initAudio();
  if (audioNode) {
    audioNode.port.postMessage({ type: 'mute', muted: !soundEnabled });
  }
  btnSound.textContent = soundEnabled ? 'Sound: ON' : 'Sound: OFF';
  btnSound.classList.toggle('on', soundEnabled);
});

btnCrt.addEventListener('click', () => {
  crt.crtEnabled = !crt.crtEnabled;
  btnCrt.textContent = crt.crtEnabled ? 'CRT: ON' : 'CRT: OFF';
  btnCrt.classList.toggle('on', crt.crtEnabled);
});

btnSpeed.addEventListener('click', () => {
  speed = speed === 1 ? 2 : 1;
  btnSpeed.textContent = speed === 2 ? 'CPU: 2×' : 'CPU: 1×';
  btnSpeed.classList.toggle('on', speed === 2);
});

btnReset.addEventListener('click', () => {
  unlockAudioOnGesture();
  bootGame(true);
});

btnFull.addEventListener('click', () => {
  const el = document.documentElement;
  if (!document.fullscreenElement) {
    el.requestFullscreen?.().catch(() => {});
  } else {
    document.exitFullscreen?.().catch(() => {});
  }
});

// Gamepad polling
function pollGamepad() {
  const pads = navigator.getGamepads ? navigator.getGamepads() : null;
  if (!pads) return;
  let gp = null;
  for (let i = 0; i < pads.length; i++) {
    if (pads[i] && pads[i].connected) { gp = pads[i]; break; }
  }
  if (!gp) return;
  const axX = gp.axes[0] || 0;
  const axY = gp.axes[1] || 0;
  const ax2X = gp.axes[2] || 0;
  const b = (i) => !!(gp.buttons[i] && gp.buttons[i].pressed);

  setAction('ahead', 'gp', axY < -0.35 || b(12));
  setAction('back', 'gp', axY > 0.35 || b(13));
  setAction('left', 'gp', axX < -0.35 || b(14));
  setAction('right', 'gp', axX > 0.35 || b(15));
  setAction('sideleft', 'gp', b(4) || ax2X < -0.4);
  setAction('sideright', 'gp', b(5) || ax2X > 0.4);
  setAction('fire', 'gp', b(0) || b(2) || b(7));
  setAction('open', 'gp', b(1) || b(3) || b(9));
}

let lastTime = 0;
function frame(now) {
  if (!lastTime) lastTime = now;
  const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
  lastTime = now;

  pollGamepad();

  const cycles = Math.round(dt * 1000000 * speed);
  pet.runCycles(cycles);

  if (pet.soundEvents.length > 0) {
    if (audioNode && audioCtx && audioCtx.state === 'running') {
      const ev = new Int32Array(pet.soundEvents);
      audioNode.port.postMessage({ type: 'events', data: ev }, [ev.buffer]);
    }
    pet.soundEvents.length = 0;
  }

  pet.renderBeam(pixels, charRom, HEIGHT);
  crt.draw(pixels);

  requestAnimationFrame(frame);
}

async function main() {
  const [prgRes, romRes] = await Promise.all([
    fetch('./doom.prg'),
    fetch('./characters-2.901447-10.bin'),
  ]);
  prgBytes = new Uint8Array(await prgRes.arrayBuffer());
  charRom = new Uint8Array(await romRes.arrayBuffer());

  bootGame(true);
  handleResize();
  window.addEventListener('resize', handleResize);
  requestAnimationFrame(frame);
}

main();
