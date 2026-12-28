// A simulated computer for Forth: a processor, some memory, a serial port and a timer.
//
// The devices are at the same addresses as in the computer that QEMU pretends to be, so the
// kernel for QEMU runs here too. constants_qemu.fs and timer_qemu.fs explain them.

import { OUTSIDE, Processor, TIMER, Trap } from './processor.js';

const MEMORY_START = 0x80000000;
const MEMORY_SIZE = 0x80000;                   // 512 KB, about the same as a Pico 2

const SERIAL_PORT = 0x10000000;
const SERIAL_INTERRUPTS = 0x10000001;
const SERIAL_STATUS = 0x10000005;
const CAN_SEND = 0x60;                         // in SERIAL_STATUS, and always true here
const HAS_RECEIVED = 0x01;

const WAKE_TIME = 0x02004000;                  // two cells, with the low one first
const TIME = 0x0200bff8;                       // the same
const TICKS_PER_MILLISECOND = 10000;
const CELL = 2 ** 32;

const INTERRUPT_CONTROLLER = 0x0c000000;       // Forth sets this up once
const INTERRUPT_CLAIM = 0x0c200004;            // which device wants something?
const SERIAL_DEVICE = 10;

const POWER = 0x100000;                        // storing something here turns it off

// Kinds of trap, for loading. For storing, they are 2 more.
const NOT_ALIGNED = 4;
const NO_MEMORY = 5;
const FETCH_FROM_NOWHERE = 1;

export class Computer {
  // send(code) is called with each character that Forth sends.
  constructor(kernel, send) {
    const memory = new ArrayBuffer(MEMORY_SIZE);
    // These are different ways to see the same memory.
    this.bytes = new Uint8Array(memory);
    this.signedBytes = new Int8Array(memory);
    this.halves = new Uint16Array(memory);
    this.signedHalves = new Int16Array(memory);
    this.cells = new Int32Array(memory);
    this.bytes.set(kernel);

    this.send = send;
    this.received = [];                        // characters that Forth has not read yet
    this.serialInterrupts = 0;
    this.isClaimed = false;                    // Forth is dealing with the serial port now
    this.wakeTime = [0xffffffff, 0xffffffff];
    this.start = performance.now();
    this.isOn = true;
    this.processor = new Processor(this, MEMORY_START);
  }

  run(instructions) {
    if (this.isOn) this.processor.run(instructions);
  }

  // Whether anything can happen without more typing.
  get usesTimer() { return this.processor.wants(TIMER); }

  time() { return Math.floor((performance.now() - this.start) * TICKS_PER_MILLISECOND); }

  interrupts() {
    let waiting = 0;
    if (this.serialPortWantsSomething()) waiting |= 1 << OUTSIDE;
    const [low, high] = this.wakeTime;
    if (this.usesTimer && this.time() >= high * CELL + low) waiting |= 1 << TIMER;
    return waiting;
  }

  serialPortWantsSomething() {
    return this.received.length > 0 && Boolean(this.serialInterrupts & 1) && !this.isClaimed;
  }

  // --- Memory. KIND says how many bytes, and what to do with the sign.

  fetch(address) {
    const place = (address - MEMORY_START) | 0;
    if (place >>> 0 >= MEMORY_SIZE) throw new Trap(FETCH_FROM_NOWHERE, address);
    return this.cells[place >> 2];
  }

  load(address, kind) {
    const place = (address - MEMORY_START) | 0;
    if (place >>> 0 >= MEMORY_SIZE) return this.loadFromDevice(address >>> 0);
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
    if (place >>> 0 >= MEMORY_SIZE) this.storeInDevice(address >>> 0, value);
    else if (kind === 0) this.bytes[place] = value;
    else if (kind === 1) this.halves[aligned(place, 2, NOT_ALIGNED + 2) >> 1] = value;
    else this.cells[aligned(place, 4, NOT_ALIGNED + 2) >> 2] = value;
  }

  // --- Devices

  loadFromDevice(address) {
    switch (address) {
      case SERIAL_PORT: return this.received.shift() ?? 0;
      case SERIAL_STATUS: return CAN_SEND | (this.received.length ? HAS_RECEIVED : 0);
      case TIME: return this.time() % CELL;
      case TIME + 4: return this.time() / CELL;
      case INTERRUPT_CLAIM:
        if (!this.serialPortWantsSomething()) return 0;
        this.isClaimed = true;
        return SERIAL_DEVICE;
      default: throw new Trap(NO_MEMORY, address);
    }
  }

  storeInDevice(address, value) {
    switch (address) {
      case SERIAL_PORT: this.send(value & 255); break;
      case SERIAL_INTERRUPTS: this.serialInterrupts = value; break;
      case WAKE_TIME: this.wakeTime[0] = value >>> 0; break;
      case WAKE_TIME + 4: this.wakeTime[1] = value >>> 0; break;
      case INTERRUPT_CLAIM: this.isClaimed = false; break;
      case POWER: this.isOn = false; break;
      default:
        if (address < INTERRUPT_CONTROLLER || address > INTERRUPT_CLAIM) {
          throw new Trap(NO_MEMORY + 2, address);
        }
    }
  }
}

function aligned(place, size, cause) {
  if (place % size) throw new Trap(cause);
  return place;
}
