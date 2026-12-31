// A simulated Pico that is connected to a pretend Pimoroni Explorer, with its display and
// buttons.
//
// The display watches what Forth stores in the registers for pins. Like the real one, it
// takes a byte from the 8 data pins each time the write pin goes high.

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Connection } from '../../docs/web/connection.js';
import { SimulatedLink, simulatedSerial } from '../../docs/web/simulated_link.js';
import { PretendPad } from './pretend_pad.mjs';

const loadKernel = async () => new Uint8Array(readFileSync(process.env.PICO_KERNEL));
const example = (name) => readFileSync(new URL(`../../examples/${name}`, import.meta.url), 'utf8');
export const DISPLAY = [example('explorer-display.fs')];
export const TEXT = [...DISPLAY, example('screen-text.fs'), example('explorer-text.fs')];
// This file only includes others, in the right order.
export const GAME = [...example('explorer-all.fs').matchAll(/^include (.*)$/gm)].map(([, name]) => example(name));

const [LIGHT, SELECT, DATA_OR_COMMAND, WRITE, READ] = [26, 27, 28, 30, 31];
export const SIO = 0xd0000000;
const LEVELS = 0x04;
const [SET_HIGH, DATA_HIGH, SET_LOW, DATA_LOW] = [0x18, 0x1c, 0x20, 0x24];

export class PretendDisplay {
  constructor(computer) {
    this.pressed = null;        // the pin of the button that is down, if any
    this.looks = 0;             // how many times Forth has read the pins
    this.commands = [];         // each has its number, and the bytes that follow it
    this.pins = 0;              // a bit for each pin that is high
    this.data = 0;
    this.registers = new Map(); // the last value stored at each address
    this.count = 0;             // instructions so far
    this.fell = this.rose = this.changed = -Infinity;  // when, for the write pin and the data
    this.shortest = { cycle: Infinity, low: Infinity, high: Infinity, setup: Infinity, hold: Infinity };
    this.computer = computer;
    const { storeInDevice, loadFromSio } = computer;
    // A button connects its pin to ground.
    computer.loadFromSio = (offset) => {
      const value = loadFromSio.call(computer, offset);
      if (offset === LEVELS) this.looks += 1;
      return offset === LEVELS && this.pressed !== null ? value & ~(1 << this.pressed) : value;
    };
    computer.storeInDevice = (address, value) => {
      this.registers.set(address >>> 0, value);
      this.store((address >>> 0) - SIO, value);
      storeInDevice.call(computer, address, value);
    };
  }

  // This makes the simulated Pico much slower, so only use it to measure times.
  countInstructions() {
    const { computer } = this;
    const { fetch } = computer;
    computer.fetch = (address) => { this.count += 1; return fetch.call(computer, address); };
  }

  isHigh(pin) { return Boolean((this.pins >>> pin) & 1); }

  store(offset, bits) {
    const before = this.pins;
    if (offset === SET_HIGH) this.pins |= bits;
    if (offset === SET_LOW) this.pins &= ~bits;
    if (offset === DATA_HIGH || offset === DATA_LOW) {
      this.data = offset === DATA_HIGH ? this.data | bits : this.data & ~bits;
      this.changed = this.count;
      this.note('hold', this.rose);
    }
    const changes = before ^ this.pins;
    if ((changes >>> LIGHT) & 1) this.commands.push([this.isHigh(LIGHT) ? 'light on' : 'light off']);
    if ((changes >>> WRITE) & 1) this.writeChanged();
  }

  note(name, since) { this.shortest[name] = Math.min(this.shortest[name], this.count - since); }

  writeChanged() {
    if (!this.isHigh(WRITE)) {
      this.note('high', this.rose);
      this.fell = this.count;
      return;
    }
    this.note('cycle', this.rose);
    this.note('low', this.fell);
    this.note('setup', this.changed);
    this.rose = this.count;
    if (this.isHigh(SELECT)) return;
    assert(this.isHigh(READ));
    if (this.isHigh(DATA_OR_COMMAND)) this.commands.at(-1).push(this.data & 255);
    else this.commands.push([this.data & 255]);
  }
}

// Run a test with the display's words loaded, and the display connected.
export async function withDisplay(test, files = DISPLAY, { hasPad = false } = {}) {
  const link = new SimulatedLink(loadKernel);
  const connection = new Connection(simulatedSerial, { makeLink: () => link });
  try {
    const forth = await connection.connect();
    const type = async (line) => {
      const answer = await forth.typeLine(line);
      assert(!answer.includes('?'), answer);
      return answer.trim();
    };
    for (const line of files.join('\n').split('\n')) await type(line);
    const pad = hasPad ? new PretendPad(link.computer) : null;
    await test(type, new PretendDisplay(link.computer), forth, pad);
  } finally {
    await connection.disconnect();
  }
}

export const [WIDTH, HEIGHT] = [320, 240];
export const [WHITE, BLACK, RED, BLUE] = [0xffff, 0, 0xf800, 0x001f];

// Obey the commands, and return the colour of each pixel, or null if nothing was drawn there.
export function picture({ commands }) {
  const pixels = Array.from({ length: HEIGHT }, () => Array(WIDTH).fill(null));
  let columns; let rows;
  for (const [command, ...bytes] of commands) {
    const cells = [];
    for (let place = 0; place < bytes.length; place += 2) cells.push(bytes[place] << 8 | bytes[place + 1]);
    if (command === 0x2a) columns = cells;
    if (command === 0x2b) rows = cells;
    if (command !== 0x2c) continue;
    const [left, right] = columns;
    const [top, bottom] = rows;
    const width = right - left + 1;
    assert(right < WIDTH && bottom < HEIGHT);
    assert.equal(cells.length, width * (bottom - top + 1));
    cells.forEach((colour, place) => {
      pixels[top + Math.floor(place / width)][left + (place % width)] = colour;
    });
  }
  return pixels;
}

export const part = (pixels, left, top, width, height) => (
  pixels.slice(top, top + height).map((row) => row.slice(left, left + width)));
export const howManyDrawn = (pixels) => pixels.flat().filter((colour) => colour !== null).length;
export const all = (colour, width, height) => Array.from({ length: height }, () => Array(width).fill(colour));

// Return the pixels of a letter, when each one of its shape is SIZE pixels wide and tall.
export function drawn(shape, size, ink, paper) {
  const larger = (items) => items.flatMap((item) => Array(size).fill(item));
  return larger(shape.split(' ').map((row) => larger([...row].map((dot) => (dot === '#' ? ink : paper)))));
}
export const A = '.###.. #...#. #...#. #####. #...#. #...#. #...#. ......';
export const G = '...... ...... .####. #...#. #...#. .####. ....#. .###..';
