// A pretend Qw/ST Pad, on the simulated Pico's first I2C controller.
//
// It does what the real one did on 31 December 2026: after its power comes on, it does not
// answer a read until it has been sent the number of a register. The registers of the
// controller are in the RP2350 datasheet, section 12.2.17.

const I2C = 0x40090000;
const [DEVICE, DATA, EVENTS, FORGET_NO_ANSWER, FORGET_ENDED, STATUS, REASON] = [0x04, 0x10, 0x34, 0x54, 0x60, 0x70, 0x80];
const [READ, LAST] = [0x100, 0x200];                             // in a command
const [ARRIVED, NO_ANSWER, ENDED] = [0x04, 0x40, 0x200];         // events
const PAD = 0x21;

// The bit of each button, as in Pimoroni's qwstpad.py. The bit is 0 while it is down.
const BITS = { U: 1, L: 2, R: 3, D: 4, '-': 5, '+': 11, B: 12, Y: 13, A: 14, X: 15 };

export class PretendPad {
  constructor(computer) {
    this.pressed = null;         // the name of the button that is down, if any
    this.isAwake = false;
    this.device = 0;
    this.register = 0;
    this.received = [];
    this.events = 0;
    const { loadFromDevice, storeInDevice } = computer;
    const offsetOf = (address) => (address >>> 0) - I2C;
    const isI2c = (offset) => offset >= 0 && offset < 0x100;
    computer.loadFromDevice = (address) => {
      const offset = offsetOf(address);
      return isI2c(offset) ? this.load(offset) : loadFromDevice.call(computer, address);
    };
    computer.storeInDevice = (address, value) => {
      const offset = offsetOf(address);
      if (isI2c(offset)) this.store(offset, value); else storeInDevice.call(computer, address, value);
    };
  }

  load(offset) {
    if (offset === DATA) return this.received.shift() ?? 0;
    if (offset === EVENTS) return this.events | (this.received.length ? ARRIVED : 0);
    if (offset === FORGET_NO_ANSWER) this.events &= ~NO_ANSWER;
    if (offset === FORGET_ENDED) this.events &= ~ENDED;
    if (offset === STATUS) return 6;                              // there is room for a command
    if (offset === REASON) return this.events & NO_ANSWER ? 1 : 0;
    return 0;
  }

  store(offset, value) {
    if (offset === DEVICE) { this.device = value; this.isFirst = true; }
    if (offset === DATA) this.obey(value);
  }

  obey(command) {
    const isRead = Boolean(command & READ);
    if (this.isFirst) this.answers = this.device === PAD && (this.isAwake || !isRead);
    if (!this.answers) this.events |= NO_ANSWER | ENDED;
    else if (isRead) this.received.push(this.buttons()[this.register++ & 1]);
    else if (this.isFirst) { this.register = command & 255; this.isAwake = true; }
    if (this.answers && command & LAST) this.events |= ENDED;
    this.isFirst = false;
  }

  // Registers 0 and 1. Nothing here uses the others.
  buttons() {
    const bits = this.pressed ? 0xffff & ~(1 << BITS[this.pressed]) : 0xffff;
    return [bits & 255, bits >> 8];
  }
}
