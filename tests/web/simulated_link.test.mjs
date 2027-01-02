import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Connection } from '../../docs/web/connection.js';
import { fetchKernel, prepare, SimulatedLink, simulatedSerial } from '../../docs/web/simulated_link.js';
import { withForth } from './qemu_link.mjs';

const loadKernel = async () => new Uint8Array(readFileSync(process.env.PICO_KERNEL));
const pause = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

// This is used in the same way as a browser's localStorage.
function pretendStorage() {
  const items = new Map();
  return { getItem: (name) => items.get(name) ?? null, setItem: (name, text) => items.set(name, text) };
}

// Run a test with a Forth on the simulated board.
async function withSimulated(test, storage = pretendStorage()) {
  const link = new SimulatedLink(loadKernel, storage);
  const connection = new Connection(simulatedSerial, { makeLink: () => link });
  try {
    await test(await connection.connect(), link, connection);
  } finally {
    await connection.disconnect();
  }
}

async function answers(conversation, lines) {
  const all = [];
  for (const line of lines) all.push(await conversation.typeLine(line));
  return all;
}

// These use every kind of instruction, and the ways that arithmetic can overflow.
const LINES = [
  '1 2 + . 3 4 - . 5 -6 * . 7 8 and . 7 8 or . 7 8 xor . 9 negate . 0 invert .',
  '-7 2 / . -7 2 mod . 7 -2 /mod . . -7 -1 2 sm/rem . . -7 -1 2 fm/mod . .',
  'hex 80000000 -1 / . 80000000 -1 mod . 1 0 / . 5 0 mod . ffffffff 0 2 um/mod u. u. decimal',
  '-1 -1 um* u. u. -1 -1 m* . . -5 7 m* . . 2147483647 dup * .',
  '-16 2/ . -16 2 rshift u. 1 31 lshift . 5 2* .',
  '-1 1 < . -1 1 u< . 3 3 = . 0 0= . -1 0< . 4 5 max . 4 5 min .',
  'create cells 1 , 2 , 3 c, 255 c, cells @ . cells 4 + @ . cells 8 + c@ . cells 9 + c@ .',
  ': loops 10 0 do i 3 = if leave then i . loop ; loops',
  'code double tos tos tos add, end-code 21 double .',
  'code bits tos tos 3 slli, tos tos 1 srai, tos tos 5 xori, end-code -9 bits .',
  '0 @', '0 0 !', 'frob', 'drop', '-1 execute', '7 .',
];

test('tells the page the digits of its chip, and changes nothing', async () => {
  await withSimulated(async (forth, link, connection) => {
    assert.equal(connection.digits, '0000');
    assert.deepEqual(await answers(forth, ['255 .', 'depth .']), ['255 ok\n', '0 ok\n']);
  });
});

test('has no I2C devices', async () => {
  await withSimulated(async (forth) => {
    assert.deepEqual(
      (await answers(forth, ['i2c-start-up', 'hex i2c-scan', 'd0 76 i2c@ .'])).map((answer) => answer.trim()),
      ['ok', 'ok', 'no device answered'],
    );
  });
});

test('has no SPI devices', async () => {
  await withSimulated(async (forth) => {
    assert.deepEqual(
      (await answers(forth, ['spi-start-up 9 spi-device', '9 spi-begin 5 spi-transfer spi-end .'])).map((answer) => answer.trim()),
      ['ok', '255 ok'],
    );
  });
});

test('keeps blocks when the board is turned off', async () => {
  const storage = pretendStorage();
  const last = async (lines) => {
    let answer;
    await withSimulated(async (forth) => { answer = (await answers(forth, lines)).at(-1).trim(); }, storage);
    return answer;
  };
  assert.equal(await last(['1 block 1023 + c@ .']), '32 ok');
  const store = ': store s" 2 load 7 ." 1 block swap move update s" 5 ." last-block block swap move update flush ;';
  assert.equal(await last([store, 'store', ': two s" 6 ." 2 block swap move update flush ;', 'two']), 'ok');
  assert.equal(await last(['1 load last-block load']), '6 7 5 ok');
  // It can be written again.
  assert.equal(await last([': new s" 8 ." 2 block swap move update flush ;', 'new', 'empty-buffers 1 load']), '8 7 ok');
});

// Store a line after the mark in block 1, turn the power off and on, and type a line.
async function afterStartingWith(source, line, { inFlash = 1 } = {}) {
  const storage = pretendStorage();
  const store = `: store s" \\ start-up" 1 block swap move s" ${source}" 1 block 64 + swap move update flush ;`;
  await withSimulated((forth) => answers(forth, [store, 'store']), storage);
  const kernel = await loadKernel();
  kernel[60] = inFlash;                    // the cell after the marker in start_pico.fs
  const makeLink = () => new SimulatedLink(async () => kernel, storage);
  const connection = new Connection(simulatedSerial, { makeLink, patience: 500 });
  try {
    return (await answers(await connection.connect(), [line])).at(-1).trim();
  } finally {
    await connection.disconnect();
  }
}

test('loads block 1 when the power comes on', async () => {
  assert.equal(await afterStartingWith(': six 6 . ;', 'six'), '6 ok');
});

test('does not load block 1 if Forth is only in memory', async () => {
  assert.equal(await afterStartingWith(': six 6 . ;', 'six', { inFlash: 0 }), 'six ?');
});

test('can stop a program in block 1 that never ends', async () => {
  assert.equal(await afterStartingWith(': forever begin again ; forever', '1 .'), '1 ok');
});

test('says if the browser cannot keep a block', async () => {
  const full = { getItem: () => null, setItem: () => { throw new Error('full'); } };
  await withSimulated(async (forth) => {
    assert.equal((await answers(forth, ['1 block drop update flush'])).at(-1).trim(), 'flash error');
  }, full);
});

test('gives the same answers as QEMU', async () => {
  let expected;
  await withForth(async (forth) => { expected = await answers(forth, LINES); });
  await withSimulated(async (forth) => {
    assert.deepEqual(await answers(forth, LINES), expected);
  });
});

test("passes the standard's tests of the core words", async () => {
  const read = (name) => readFileSync(new URL(`../data/forth2012/${name}`, import.meta.url), 'utf8');
  const lines = [...read('tester.fr').split('\n'), ...read('core.fr').split('\n')];
  await withSimulated(async (forth) => {
    // One test waits for some typing.
    const typing = lines.findIndex((line) => /ACCEPT-TEST\s+\]?\s*[-}]/.test(line));
    for (const [index, line] of lines.entries()) {
      const answer = forth.typeLine(line.trimEnd());
      if (index === typing) { await pause(20); await forth.sendKeys('hello\r'); }
      assert(!(await answer).endsWith(' ?\n'), line);
    }
    assert.equal(await forth.typeLine('decimal #errors @ .'), '0 ok\n');
  });
});

test('says if an address is not a multiple of 4, as a Pico does', async () => {
  await withSimulated(async (forth) => {
    assert.equal(await forth.typeLine('here 1+ @'), 'address is not a multiple of 4\n');
    assert.equal(await forth.typeLine('5 here 2 + !'), 'address is not a multiple of 4\n');
  });
});

test('stops a program with Ctrl-C', async () => {
  await withSimulated(async (forth) => {
    await forth.typeLine(': forever begin 0 until ;');
    const answer = forth.typeLine('forever');
    await pause(30);
    await forth.stop();
    assert.match(await answer, /stopped/);
    assert.equal(await forth.typeLine('7 .'), '7 ok\n');
  });
});

test('keeps time, and runs a word at intervals while nobody types', async () => {
  await withSimulated(async (forth) => {
    const start = performance.now();
    await forth.typeLine('200 ms');
    const taken = performance.now() - start;
    assert(taken >= 199 && taken < 1000, `${taken} ms`);
    await forth.typeLine('variable ticks : tick 1 ticks +! ;');
    await forth.typeLine("' tick 20 every");
    await pause(300);
    const count = parseInt(await forth.typeLine('timer-off ticks @ .'), 10);
    // There is time for 15, but a busy computer can miss some.
    assert(count >= 5 && count <= 16, `${count} ticks`);
  });
});

test('does nothing while it waits for a line', async () => {
  await withSimulated(async (forth, link) => {
    await forth.typeLine('1 .');
    await pause(20);
    const before = link.computer.processor.count;
    await pause(50);
    assert.equal(link.computer.processor.count, before);
  });
});

test('lights the LED on pin 25', async () => {
  await withSimulated(async (forth, link) => {
    const { pins } = link.computer;
    assert.equal(pins.led, null);              // nothing uses it yet
    await forth.typeLine('25 constant led led pin-output');
    assert.equal(pins.led, false);
    await forth.typeLine('led pin-high');
    assert.equal(pins.led, true);
    assert.equal(await forth.typeLine('led pin-read .'), '-1 ok\n');
    await forth.typeLine('led pin-toggle');
    assert.equal(pins.led, false);
    await forth.typeLine('led pin-high 24 pin-low led pin-low');
    assert.equal(pins.led, false);
  });
});

test('tells the page when a pin changes, even while a program runs', async () => {
  await withSimulated(async (forth, link, connection) => {
    const seen = [];
    connection.onChange(() => { seen.push(link.computer.pins.led); });
    await forth.typeLine('25 pin-output 25 pin-high 60 ms 25 pin-low 60 ms 25 pin-high');
    assert.deepEqual(seen.filter((led, i) => led !== null && led !== seen[i - 1]), [true, false, true]);
  });
});

test('has a button on pin 15, which makes it low', async () => {
  await withSimulated(async (forth, link) => {
    assert.equal(link.computer.pins.hasButton, false);
    await forth.typeLine('15 pin-input');
    assert.equal(link.computer.pins.hasButton, true);
    assert.equal(await forth.typeLine('15 pin-read .'), '-1 ok\n');
    link.press(true);
    await pause(20);
    assert.equal(await forth.typeLine('15 pin-read .'), '0 ok\n');
    link.press(false);
    await pause(20);
    assert.equal(await forth.typeLine('15 pin-read .'), '-1 ok\n');
  });
});

test('runs a word when the button is pressed, and the button bounces', async () => {
  await withSimulated(async (forth, link) => {
    const lines = ['15 constant button button pin-input', 'variable presses variable good',
      ': count-press 1 presses +! 10 ms button pin-read 0= button forget-changes if 1 good +! then ;',
      ': count 1 presses +! ;', "' count button when-pin-falls"];
    for (const line of lines) assert.equal(await forth.typeLine(line), 'ok\n');
    link.press(true);
    await pause(40);
    assert(parseInt(await forth.typeLine('presses @ .'), 10) > 1);
    link.press(false);
    await pause(40);
    await forth.typeLine("' count-press button when-pin-falls");
    for (const isDown of [true, false, true, false]) { link.press(isDown); await pause(60); }
    assert.equal(await forth.typeLine('good @ .'), '2 ok\n');
  });
});

test('stops after bye', async () => {
  await withSimulated(async (forth, link, connection) => {
    await assert.rejects(forth.typeLine('bye'));
    assert.equal(connection.state, 'disconnected');
  });
});

test('the serial port uses GP0 and GP1, and leaves GP4 and GP5 for I2C', () => (
  withSimulated(async (conversation) => {
    assert.deepEqual(await answers(conversation, [
      // The offsets are from the RP2350 datasheet. 2 connects a pin to a serial port.
      'hex pin-functions 4 + @ . pin-functions c + @ .',
      'pads 4 + @ . pads 8 + @ .',
      'pin-functions 24 + @ 2 = . pin-functions 2c + @ 2 = .',
    ]), ['2 2 ok\n', '52 5A ok\n', '0 0 ok\n']);
  })));

// A pretend fetch. Each answer is for one try. A stalled one ends only when the signal says so.
function pretendFetch(...answers) {
  const tries = [];
  const stalled = (signal) => new Promise((resolve, reject) => {
    signal.addEventListener('abort', () => reject(signal.reason));
  });
  const fetch = async (url, { signal, cache }) => {
    const answer = answers[tries.length];
    tries.push(cache);
    if (answer === 'stalls') return stalled(signal);
    if (answer === 'stalls halfway') return { ok: true, arrayBuffer: () => stalled(signal) };
    if (answer === 'missing') return { ok: false };
    return { ok: true, arrayBuffer: async () => Uint8Array.from(answer).buffer };
  };
  return { fetch, tries };
}

// Node ends when only a signal's timer is left, so keep it waiting.
async function kernelFrom(...answers) {
  const { fetch, tries } = pretendFetch(...answers);
  const wait = setInterval(() => {}, 1000);
  try {
    return { kernel: await fetchKernel({ fetch, patience: [20, 20] }), tries };
  } finally {
    clearInterval(wait);
  }
}

test('loads the kernel again if the download stalls, without using what the browser kept', async () => {
  for (const problem of ['stalls', 'stalls halfway', 'missing']) {
    const { kernel, tries } = await kernelFrom(problem, [1, 2, 3]);
    assert.deepEqual([...kernel], [1, 2, 3]);
    assert.deepEqual(tries, ['default', 'reload']);
  }
});

test('says so if the kernel does not load the second time', async () => {
  await assert.rejects(kernelFrom('stalls', 'stalls'), /The simulated Pico did not load/);
  await assert.rejects(kernelFrom('missing', 'missing'), /The simulated Pico did not load/);
});

// Starting takes 14 million instructions, which is seconds on a tablet. So Forth starts once, and the rest are copies.
test('starts Forth only once, and each simulated Pico is separate', async () => {
  let loads = 0;
  const load = async () => { loads += 1; return loadKernel(); };
  await prepare(load);
  const open = async () => {
    const link = new SimulatedLink(load, pretendStorage());
    return new Connection(simulatedSerial, { makeLink: () => link }).connect().then((forth) => ({ forth, link }));
  };
  const [first, second] = [await open(), await open()];
  assert.equal(loads, 1);
  await first.forth.typeLine(': six 6 . ; 25 pin-output 25 pin-high');
  assert.equal(await first.forth.typeLine('six'), '6 ok\n');
  assert.match(await second.forth.typeLine('six'), /six \?/);
  assert.deepEqual([first.link.pins.led, second.link.pins.led], [true, null]);
  const ticks = await second.forth.typeLine('timer 20 ms timer swap - ticks-per-millisecond / .');
  assert(parseInt(ticks, 10) >= 20, ticks);
  await Promise.all([first.link.close(), second.link.close()]);
});

test('random numbers are different on each simulated Pico', async () => {
  const numbers = [];
  for (let i = 0; i < 2; i += 1) {
    await withSimulated(async (forth) => { numbers.push(await forth.typeLine('1000000000 random .')); });
  }
  assert.notEqual(numbers[0], numbers[1]);
});

test('lets the page carry on while Forth starts', async () => {
  let turns = 0;
  const page = setInterval(() => { turns += 1; }, 1);
  await prepare(async () => loadKernel());
  clearInterval(page);
  assert(turns >= 2, `${turns} turns`);
});

test('tries to start again after a download that failed', async () => {
  let loads = 0;
  const load = async () => {
    loads += 1;
    if (loads === 1) throw new Error('no download');
    return loadKernel();
  };
  await assert.rejects(new SimulatedLink(load, pretendStorage()).open(), /no download/);
  const link = new SimulatedLink(load, pretendStorage());
  await link.open();
  await link.close();
  assert.equal(loads, 2);
});
