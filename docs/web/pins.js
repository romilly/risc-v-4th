// The simulated Pico's pins, with an LED on pin 25, and a button between pin 15 and ground.
//
// Forth uses the pins by loading and storing cells called registers. pins_pico.fs and
// pin_interrupts_pico.fs explain them. Section numbers refer to the RP2350 datasheet.

const LED = 25;
const BUTTON = 15;
const PINS = 30;

// In the group called SIO, each pin has a bit in each register (section 3.1.11).
const LEVELS = 0x04;
const SET_HIGH = 0x18;
const SET_LOW = 0x20;
const CHANGE_LEVEL = 0x28;
const MAKE_OUTPUT = 0x38;
const MAKE_INPUT = 0x40;

// In the group that says what each pin is for, there are also registers for changes. Each
// pin has 4 bits there, so 8 pins share a cell (section 9.11.1).
const CHANGES = 0x230;
const WATCHED_CHANGES = 0x248;
const NEW_CHANGES = 0x278;
const CHANGE_CELLS = 4;
const USED_BY_SIO = 5;          // what PIN-OUTPUT and PIN-INPUT store in a pin's function
const FALLING = 4;
const RISING = 8;

const PULL_UP = 8;              // in a pad: make the pin high if nothing else decides

// When a button is pressed or released, its contacts bounce for a time. These are the
// milliseconds between one change and the next.
const BOUNCES = [0, 0.5, 1, 0.7, 1.5];

export class Pins {
  // now() returns the time in milliseconds.
  constructor(now) {
    this.now = now;
    this.high = 0;                                       // a bit for each pin
    this.outputs = 0;
    this.functions = new Uint8Array(PINS);
    this.pads = new Uint8Array(PINS);
    this.changes = new Int32Array(CHANGE_CELLS);
    this.watched = new Int32Array(CHANGE_CELLS);
    this.isPressed = false;
    this.bounces = [];                                   // what the button will do, and when
    this.levels = 0;                                     // a bit for each pin
    this.version = 0;                                    // goes up when anything changes
  }

  // What Forth has set, without anyone pressing the button.
  save() {
    const { high, outputs, functions, pads, changes, watched, levels } = this;
    return structuredClone({ high, outputs, functions, pads, changes, watched, levels });
  }

  restore(saved) { Object.assign(this, structuredClone(saved)); }

  isUsed(pin) { return this.functions[pin] === USED_BY_SIO; }

  isOutput(pin) { return this.isUsed(pin) && Boolean((this.outputs >> pin) & 1); }

  // Whether the LED is on, or null if Forth is not using it.
  get led() { return this.isOutput(LED) ? Boolean((this.high >> LED) & 1) : null; }

  // Whether Forth is using the button's pin.
  get hasButton() { return this.isUsed(BUTTON) && !this.isOutput(BUTTON); }

  // Press the button, or release it.
  press(isDown) {
    let time = this.now();
    this.bounces = BOUNCES.map((delay, index) => {
      time += delay;
      return { time, isPressed: index % 2 === 0 ? isDown : !isDown };
    });
  }

  // Do whatever the button should have done by now. This comes before anything that
  // depends on it, because Forth may look at the pins at any time.
  bounce() {
    while (this.bounces.length && this.bounces[0].time <= this.now()) {
      this.isPressed = this.bounces.shift().isPressed;
      this.update();
    }
  }

  // Whether a change that Forth is watching for has happened.
  get wantsSomething() { return this.changes.some((bits, cell) => bits & this.watched[cell]); }

  level(pin) {
    if (this.isOutput(pin)) return (this.high >> pin) & 1;
    if (pin === BUTTON && this.isPressed) return 0;
    return this.pads[pin] & PULL_UP ? 1 : 0;
  }

  // Work out the level of each pin, and remember which have changed.
  update() {
    this.version += 1;
    for (let pin = 0; pin < PINS; pin += 1) {
      const level = this.level(pin);
      if (level !== ((this.levels >> pin) & 1)) {
        this.levels ^= 1 << pin;
        this.changes[pin >> 3] |= (level ? RISING : FALLING) << (4 * (pin & 7));
      }
    }
  }

  // --- The registers. Each method takes the distance from the start of the group.

  loadSio(offset) {
    this.bounce();
    return offset === LEVELS ? this.levels : 0;
  }

  storeSio(offset, bits) {
    switch (offset) {
      case SET_HIGH: this.high |= bits; break;
      case SET_LOW: this.high &= ~bits; break;
      case CHANGE_LEVEL: this.high ^= bits; break;
      case MAKE_OUTPUT: this.outputs |= bits; break;
      case MAKE_INPUT: this.outputs &= ~bits; break;
      default: return;
    }
    this.update();
  }

  loadFunction(offset) {
    this.bounce();
    if (offset < PINS * 8) return offset & 4 ? this.functions[offset >> 3] : 0;
    const changes = changeCell(offset, CHANGES);
    if (changes !== null) return this.changes[changes];
    const watched = changeCell(offset, WATCHED_CHANGES);
    if (watched !== null) return this.watched[watched];
    const both = changeCell(offset, NEW_CHANGES);
    return both === null ? 0 : this.changes[both] & this.watched[both];
  }

  storeFunction(offset, value) {
    this.bounce();
    if (offset < PINS * 8) {
      if (offset & 4) this.functions[offset >> 3] = value & 31;
      this.update();
      return;
    }
    const changes = changeCell(offset, CHANGES);
    if (changes !== null) this.changes[changes] &= ~value;       // 1 means forget this change
    const watched = changeCell(offset, WATCHED_CHANGES);
    if (watched !== null) this.watched[watched] = value;
  }

  // The first cell is not for a pin (section 9.11.3).
  loadPad(offset) { return this.pads[(offset >> 2) - 1] ?? 0; }

  storePad(offset, value) {
    const pin = (offset >> 2) - 1;
    if (pin < 0 || pin >= PINS) return;
    this.pads[pin] = value;
    this.update();
  }
}

// Which of a group of cells this is, or null if it is not one of them.
function changeCell(offset, start) {
  const cell = (offset - start) >> 2;
  return cell >= 0 && cell < CHANGE_CELLS ? cell : null;
}
