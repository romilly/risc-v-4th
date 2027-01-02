// A simulated Pico 2. It has a processor, memory, flash, a serial port, a timer and pins, but only
// the parts of the real chip that Forth uses. It runs the same kernel as a real one.
//
// constants_pico.fs and timer_pico.fs explain the addresses. Section numbers refer to the
// RP2350 datasheet.

import { Pins } from './pins.js';
import { OUTSIDE, Processor, TIMER, Trap } from './processor.js';
import { Rom } from './rom.js';

const MEMORY_START = 0x20000000;
const MEMORY_SIZE = 0x82000;                   // 520 KB

// The parts of the chip. Each has its own group of registers, which are cells.
const GROUP = 0xffffc000;                      // these bits of an address say which group
const RESETS = 0x40020000;
const CLOCKS = 0x40010000;
const PIN_FUNCTIONS = 0x40028000;
const PADS = 0x40038000;
const CRYSTAL = 0x40048000;
const PLL = 0x40050000;
const USB_PLL = 0x40058000;
const CHIP_NUMBER = 0x40130000;                // a real chip has its own, but this one has 0
const SERIAL_PORT = 0x40070000;
const SPI = 0x40088000;
const I2C = 0x40090000;
const USB_MEMORY = 0x50100000;                 // nothing is ever connected to this USB
const USB = 0x50110000;
const SIO = 0xd0000000;

const SYSTEM_CLOCK_CONTROL = 0x3c;
const SYSTEM_CLOCK_SELECTED = 0x44;
const READY = 0x80000000;                      // for the crystal and the PLL

const SERIAL_DATA = 0x00;
const SERIAL_FLAGS = 0x18;
const SERIAL_INTERRUPTS = 0x38;
const NOTHING_RECEIVED = 0x10;                 // in SERIAL_FLAGS
const WHEN_RECEIVED = 0x50;                    // in SERIAL_INTERRUPTS

const TIME = 0x1b0;                            // two cells, with the low one first
const WAKE_TIME = 0x1b8;                       // the same
const TICKS_PER_MILLISECOND = 150000;
const CELL = 2 ** 32;

// No I2C device is connected. So the events say that a conversation has ended with no answer,
// and the status says that there is room for another command.
const I2C_ANSWERS = { 0x34: 0x240, 0x70: 0x02 };

// No SPI device is connected either, so only 1s come back. The status says that there is
// room to send, and that a byte has arrived.
const SPI_ANSWERS = { 0x08: 0xff, 0x0c: 0x06 };

// Devices that interrupt, as Forth sees them: 4 times their number (section 3.2).
const SERIAL_INTERRUPT = 4 * 33;
const PINS_INTERRUPT = 4 * 21;

// Kinds of trap, for loading. For storing, they are 2 more.
const NOT_ALIGNED = 4;
const NO_MEMORY = 5;
const FETCH_FROM_NOWHERE = 1;

const JUMP_TO_ITSELF = 0x6f;                   // the instruction that BYE ends with

export class Computer {
  // send(code) is called with each character that Forth sends. The storage is for the flash,
  // and is used in the same way as the browser's localStorage.
  constructor(kernel, send, storage) {
    const memory = new ArrayBuffer(MEMORY_SIZE);
    // These are different ways to see the same memory.
    this.bytes = new Uint8Array(memory);
    this.signedBytes = new Int8Array(memory);
    this.halves = new Uint16Array(memory);
    this.signedHalves = new Int16Array(memory);
    this.cells = new Int32Array(memory);
    this.bytes.set(kernel);

    this.rom = new Rom({ bytes: this.bytes, start: MEMORY_START }, storage);
    this.send = send;
    this.received = [];                        // characters that Forth has not read yet
    this.serialInterrupts = 0;
    this.systemClock = 0;
    this.wakeTime = [0xffffffff, 0xffffffff];
    this.start = performance.now();
    this.pins = new Pins(() => performance.now());
    this.isOn = true;
    this.processor = new Processor(this, MEMORY_START);
  }

  // Everything that Forth has changed, for another computer to carry on from.
  save() {
    const { processor, pins } = this;
    return {
      memory: this.bytes.slice(),
      registers: processor.x.slice(),
      control: processor.control.slice(),
      pc: processor.pc,
      pins: pins.save(),
      serialInterrupts: this.serialInterrupts,
      systemClock: this.systemClock,
      wakeTime: [...this.wakeTime],
      age: performance.now() - this.start,
    };
  }

  // Carry on from there. The flash, and the numbers that nobody can guess, stay this computer's own.
  restore(saved) {
    this.bytes.set(saved.memory);
    this.processor.x.set(saved.registers);
    this.processor.control.set(saved.control);
    this.processor.pc = saved.pc;
    this.pins.restore(saved.pins);
    this.serialInterrupts = saved.serialInterrupts;
    this.systemClock = saved.systemClock;
    this.wakeTime = [...saved.wakeTime];
    this.start = performance.now() - saved.age;
  }

  // Return whether Forth reached the place to stop, if there is one.
  run(instructions, place) {
    if (!this.isOn) return false;
    const isThere = this.processor.run(instructions, place);
    const next = this.cells[(this.processor.pc - MEMORY_START) >> 2];
    if (next === JUMP_TO_ITSELF) this.isOn = false;
    return isThere;
  }

  // Whether something can happen without more typing.
  get expectsSomething() {
    return this.processor.wants(TIMER) || this.pins.bounces.length > 0;
  }

  time() { return Math.floor((performance.now() - this.start) * TICKS_PER_MILLISECOND); }

  // --- Interrupts

  interrupts() {
    this.pins.bounce();
    let waiting = 0;
    if (this.nextInterrupt() >= 0) waiting |= 1 << OUTSIDE;
    const [low, high] = this.wakeTime;
    if (this.processor.wants(TIMER) && this.time() >= high * CELL + low) waiting |= 1 << TIMER;
    return waiting;
  }

  // Which device wants something, or a negative number if none does. The serial port goes
  // first, so that Ctrl-C always works.
  nextInterrupt() {
    if (this.received.length > 0 && this.serialInterrupts & WHEN_RECEIVED) return SERIAL_INTERRUPT;
    return this.pins.wantsSomething ? PINS_INTERRUPT : READY | 0;
  }

  // --- Memory. KIND says how many bytes, and what to do with the sign.

  fetch(address) {
    const place = (address - MEMORY_START) | 0;
    if (this.rom.contains(address)) return this.rom.call(address, this.processor.x);
    if (place >>> 0 >= MEMORY_SIZE) throw new Trap(FETCH_FROM_NOWHERE, address);
    return this.cells[place >> 2];
  }

  load(address, kind) {
    const place = (address - MEMORY_START) | 0;
    if (place >>> 0 >= MEMORY_SIZE) return this.loadFromDevice(address);
    switch (kind) {
      case 0: return this.signedBytes[place];
      case 1: return this.signedHalves[aligned(place, 2, NOT_ALIGNED) >> 1];
      case 4: return this.bytes[place];
      case 5: return this.halves[aligned(place, 2, NOT_ALIGNED) >> 1];
      default: return this.cells[aligned(place, 4, NOT_ALIGNED) >> 2];
    }
  }

  store(address, value, kind) {
    const place = (address - MEMORY_START) | 0;
    if (place >>> 0 >= MEMORY_SIZE) this.storeInDevice(address, value);
    else if (kind === 0) this.bytes[place] = value;
    else if (kind === 1) this.halves[aligned(place, 2, NOT_ALIGNED + 2) >> 1] = value;
    else this.cells[aligned(place, 4, NOT_ALIGNED + 2) >> 2] = value;
  }

  // --- The other parts of the chip

  loadFromDevice(address) {
    if (this.rom.contains(address)) return this.rom.load(address);
    const offset = address & ~GROUP;
    switch ((address & GROUP) >>> 0) {
      case SIO: return this.loadFromSio(offset);
      case PIN_FUNCTIONS: return this.pins.loadFunction(offset);
      case PADS: return this.pins.loadPad(offset);
      case SERIAL_PORT: return this.loadFromSerialPort(offset);
      // These are ready at once, so that Forth does not have to wait.
      case RESETS: return -1;
      case CRYSTAL: case PLL: case USB_PLL: return READY;
      case USB_MEMORY: case USB: case CHIP_NUMBER: return 0;
      case I2C: return I2C_ANSWERS[offset] ?? 0;
      case SPI: return SPI_ANSWERS[offset] ?? 0;
      case CLOCKS: return offset === SYSTEM_CLOCK_SELECTED ? 1 << this.systemClock : 0;
      default: throw new Trap(NO_MEMORY, address);
    }
  }

  storeInDevice(address, value) {
    const offset = address & ~GROUP;
    switch ((address & GROUP) >>> 0) {
      case SIO: this.storeInSio(offset, value); break;
      case PIN_FUNCTIONS: this.pins.storeFunction(offset, value); break;
      case PADS: this.pins.storePad(offset, value); break;
      case SERIAL_PORT:
        if (offset === SERIAL_DATA) this.send(value & 255);
        if (offset === SERIAL_INTERRUPTS) this.serialInterrupts = value;
        break;
      case RESETS: case CRYSTAL: case PLL: case USB_PLL: case USB_MEMORY: case USB: case I2C: case SPI: break;
      case CLOCKS:
        if (offset === SYSTEM_CLOCK_CONTROL) this.systemClock = value & 1;
        break;
      default: throw new Trap(NO_MEMORY + 2, address);
    }
  }

  loadFromSerialPort(offset) {
    if (offset === SERIAL_DATA) return this.received.shift() ?? 0;
    return offset === SERIAL_FLAGS && this.received.length === 0 ? NOTHING_RECEIVED : 0;
  }

  // SIO has the timer as well as the pins.
  loadFromSio(offset) {
    switch (offset) {
      case TIME: return this.time() % CELL;
      case TIME + 4: return this.time() / CELL;
      default: return this.pins.loadSio(offset);
    }
  }

  storeInSio(offset, value) {
    switch (offset) {
      case WAKE_TIME: this.wakeTime[0] = value >>> 0; break;
      case WAKE_TIME + 4: this.wakeTime[1] = value >>> 0; break;
      default: this.pins.storeSio(offset, value);
    }
  }
}

function aligned(place, size, cause) {
  if (place % size) throw new Trap(cause);
  return place;
}
