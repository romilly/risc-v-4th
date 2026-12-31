// Checks the words for the Pimoroni Explorer's display, on the simulated Pico.
//
// The pretend display watches what Forth stores in the registers for pins. Like the real one,
// it takes a byte from the 8 data pins each time the write pin goes high.

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Connection } from '../../docs/web/connection.js';
import { SimulatedLink, simulatedSerial } from '../../docs/web/simulated_link.js';

const loadKernel = async () => new Uint8Array(readFileSync(process.env.PICO_KERNEL));
const DISPLAY = readFileSync(new URL('../../examples/explorer-display.fs', import.meta.url), 'utf8');

const [LIGHT, SELECT, DATA_OR_COMMAND, WRITE, READ] = [26, 27, 28, 30, 31];
const SIO = 0xd0000000;
const [SET_HIGH, DATA_HIGH, SET_LOW, DATA_LOW] = [0x18, 0x1c, 0x20, 0x24];

class PretendDisplay {
  constructor(computer) {
    this.commands = [];         // each has its number, and the bytes that follow it
    this.pins = 0;              // a bit for each pin that is high
    this.data = 0;
    this.registers = new Map(); // the last value stored at each address
    this.count = 0;             // instructions so far
    this.fell = this.rose = this.changed = -Infinity;  // when, for the write pin and the data
    this.shortest = { cycle: Infinity, low: Infinity, high: Infinity, setup: Infinity, hold: Infinity };
    const { fetch, storeInDevice } = computer;
    computer.fetch = (address) => { this.count += 1; return fetch.call(computer, address); };
    computer.storeInDevice = (address, value) => {
      this.registers.set(address >>> 0, value);
      this.store((address >>> 0) - SIO, value);
      storeInDevice.call(computer, address, value);
    };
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
async function withDisplay(test) {
  const link = new SimulatedLink(loadKernel);
  const connection = new Connection(simulatedSerial, { makeLink: () => link });
  try {
    const forth = await connection.connect();
    const type = async (line) => {
      const answer = await forth.typeLine(line);
      assert(!answer.includes('?'), answer);
      return answer.trim();
    };
    for (const line of DISPLAY.split('\n')) await type(line);
    await test(type, new PretendDisplay(link.computer));
  } finally {
    await connection.disconnect();
  }
}

const WHOLE_SCREEN = [[0x2a, 0, 0, 1, 0x3f], [0x2b, 0, 0, 0, 0xef]];
const PIXELS = 320 * 240;

function checkPicture(commands, high, low) {
  assert.deepEqual(commands.slice(0, 2), WHOLE_SCREEN);
  assert.equal(commands.length, 3);
  const [command, ...bytes] = commands[2];
  assert.equal(command, 0x2c);
  assert.equal(bytes.length, PIXELS * 2);
  assert(bytes.every((byte, place) => byte === (place % 2 ? low : high)));
}

test('starts the display, and makes it black before the light comes on', async () => {
  await withDisplay(async (type, display) => {
    assert.equal(await type('lcd-start depth .'), '0 ok');
    const start = display.commands.slice(0, 6);
    assert.deepEqual(start, [[1], [0x11], [0x3a, 5], [0x36, 0x70], [0x21], [0x29]]);
    assert.deepEqual(display.commands.at(-1), ['light on']);
    checkPicture(display.commands.slice(6, -1), 0, 0);
  });
});

test('uses GP32 to GP39 for data', async () => {
  await withDisplay(async (type, { registers }) => {
    await type('lcd-start-pins');
    assert.equal(registers.get(SIO + 0x3c), 0xff);
    for (let pin = 32; pin < 40; pin += 1) {
      assert.equal(registers.get(0x40028004 + 8 * pin), 5);
      assert.equal(registers.get(0x40038004 + 4 * pin), 0x52);
    }
  });
});

for (const fill of ['lcd-fill', 'lcd-fill-slowly']) {
  test(`${fill} fills the screen with a colour`, async () => {
    // The two bytes have 5 bits of red, then 6 of green, then 5 of blue.
    const colours = [['255 0 0', 0xf8, 0], ['0 255 0', 0x07, 0xe0], ['0 0 255', 0, 0x1f]];
    await withDisplay(async (type, display) => {
      await type('lcd-start-pins');
      for (const [colour, high, low] of colours) {
        display.commands = [];
        assert.equal(await type(`7 ${colour} ${fill} . depth .`), '7 0 ok');
        checkPicture(display.commands, high, low);
      }
    });
  });
}

test('does not go too fast for the display', async () => {
  // An instruction takes at least one tick, of 6.67 nanoseconds. The ST7789 datasheet says
  // that each byte needs 66 nanoseconds. The write pin must be low for 15 of them, and high
  // for 15. The data must be there for 10 before it goes high, and for 10 after.
  await withDisplay(async (type, display) => {
    await type('lcd-start-pins 1 2 3 lcd-fill');
    const least = { cycle: 10, low: 3, high: 3, setup: 2, hold: 2 };
    for (const [name, ticks] of Object.entries(least)) {
      assert(display.shortest[name] >= ticks, `${name} is ${display.shortest[name]}`);
    }
  });
});
