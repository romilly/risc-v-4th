// A connection to a Forth on a simulated Pico. It is used in the same way as SerialLink.

import { Computer } from './computer.js';

const READY = 0x11;             // Forth sends this when it is ready for a line
const TURN = 8;                 // milliseconds to run for, before the page has a turn
const REST = 4;                 // milliseconds between turns, while Forth waits for the timer or the button
const INSTRUCTIONS = 20000;     // to run before looking at the clock

// The browser's list of ports has a simulated one too, which is always there.
export const simulatedSerial = { getPorts: async () => ['simulated'] };

// A download can stall, and a browser would wait for ever. So give up after a while, and try
// once more, without what the browser kept. Patience is in milliseconds, for each try.
export async function fetchKernel({ fetch = globalThis.fetch, patience = [8000, 20000] } = {}) {
  for (const [number, time] of patience.entries()) {
    try {
      const response = await fetch(new URL('kernel.bin', import.meta.url),
        { signal: AbortSignal.timeout(time), cache: number ? 'reload' : 'default' });
      if (response.ok) return new Uint8Array(await response.arrayBuffer());
    } catch {
      // Try again, or say so below.
    }
  }
  throw new Error('The simulated Pico did not load. Try again, or reload this page.');
}

const usualKernel = () => fetchKernel();

// Forth compiles itself when it starts, which takes seconds on a tablet. So start it once for
// each way to load a kernel, and give every simulated Pico a copy. Rest between turns, so that
// the page can carry on. A page can call this early, before anyone needs a simulated Pico.
const started = new Map();
const LONG_TURN = 30;           // milliseconds

export function prepare(loadKernel = usualKernel) {
  if (!started.has(loadKernel)) {
    const starting = startForth(loadKernel);
    started.set(loadKernel, starting);
    starting.catch(() => started.delete(loadKernel));       // so that the next one tries again
  }
  return started.get(loadKernel);
}

async function startForth(loadKernel) {
  const kernel = await loadKernel();
  let isReady = false;
  const noFlash = { getItem: () => null, setItem() {} };
  const computer = new Computer(kernel, (code) => { isReady ||= code === READY; }, noFlash);
  while (!isReady) {
    const end = performance.now() + LONG_TURN;
    while (!isReady && performance.now() < end) computer.run(INSTRUCTIONS);
    await new Promise((resolve) => { setTimeout(resolve, 0); });
  }
  return { kernel, saved: computer.save() };
}

// Forth looks at block 1 when it starts, because it may be a program to run. This is where
// rom.js keeps it.
const BLOCK_1 = 'risc-v-4th flash 512';

// Some browsers do not let a page keep anything. Then the flash is forgotten with the page.
function browserStorage() {
  try {
    localStorage.getItem('');
    return localStorage;
  } catch {
    const items = new Map();
    return { getItem: (name) => items.get(name), setItem: (name, text) => items.set(name, text) };
  }
}

export class SimulatedLink {
  constructor(loadKernel = usualKernel, storage = browserStorage()) {
    this.loadKernel = loadKernel;
    this.storage = storage;
    this.onData = () => {};     // called with the bytes that Forth sends
    this.onLost = () => {};     // called if Forth stops, after BYE
    this.onPins = () => {};     // called when a pin has changed
    this.pinsVersion = 0;
    this.sent = [];
    this.isReady = false;       // Forth is waiting for a line
    this.timer = null;          // for the next turn
    this.isClosed = false;
    this.isHeld = false;        // someone else is running Forth, a little at a time
  }

  async open() {
    const { kernel, saved } = await prepare(this.loadKernel);
    this.computer = new Computer(kernel, (code) => {
      this.sent.push(code);
      this.isReady = code === READY;
    }, this.storage);
    if (!this.storage.getItem(BLOCK_1)) {
      this.computer.restore(saved);
      this.isReady = true;
      return;
    }
    // Forth says its name before anyone is listening, as on a real board that was just
    // plugged in. Then it may start a program that never ends, so only wait for its first
    // prompt.
    while (!this.sent.includes(READY)) this.computer.run(INSTRUCTIONS);
    this.sent = [];
  }

  async send(text) {
    this.computer.received.push(...new TextEncoder().encode(text));
    this.isReady = false;
    this.nextTurn(0);
  }

  // The pins, for drawing the LED and the button.
  get pins() { return this.computer?.pins ?? null; }

  press(isDown) {
    this.pins.press(isDown);
    this.nextTurn(0);
  }

  // Whether Forth has nothing to do until something interrupts it.
  get isWaiting() { return this.isReady && this.computer.processor.allowsInterrupts; }

  // Stop taking turns, so that a Watcher can run Forth instead.
  hold() {
    this.isHeld = true;
    clearTimeout(this.timer);
    this.timer = null;
  }

  release() {
    this.isHeld = false;
    this.nextTurn(0);
  }

  nextTurn(delay) {
    if (this.isHeld || this.isClosed) return;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.takeTurn(), delay);
  }

  // Run for a short time, so that the page can still show things and notice clicks.
  takeTurn() {
    const { computer } = this;
    const end = performance.now() + TURN;
    do computer.run(INSTRUCTIONS); while (!this.isWaiting && computer.isOn && performance.now() < end);
    // There may be another turn to stop, if this data makes someone close the link.
    if (!computer.isOn) this.timer = null;
    else if (!this.isWaiting) this.nextTurn(0);
    else if (computer.expectsSomething) this.nextTurn(REST);
    else this.timer = null;     // nothing can happen until someone types
    this.deliver();
  }

  // Pass on what Forth has sent, and say if anything else has changed.
  deliver() {
    const { computer } = this;
    const data = new Uint8Array(this.sent);
    this.sent = [];
    if (data.length) this.onData(data);
    if (this.pinsVersion !== this.pins.version) {
      this.pinsVersion = this.pins.version;
      this.onPins();
    }
    if (!computer.isOn) this.onLost();
  }

  async close() {
    this.isClosed = true;
    clearTimeout(this.timer);
    this.timer = null;
  }
}
