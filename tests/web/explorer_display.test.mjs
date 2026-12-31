// Checks the words for the Pimoroni Explorer's display, on the simulated Pico.

import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  A, all, BLACK, BLUE, drawn, G, HEIGHT, howManyDrawn, part, picture, RED, SIO, TEXT, WHITE, WIDTH, withDisplay,
} from './pretend_lcd.mjs';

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
    display.countInstructions();
    await type('lcd-start-pins 1 2 3 lcd-fill');
    const least = { cycle: 10, low: 3, high: 3, setup: 2, hold: 2 };
    for (const [name, ticks] of Object.entries(least)) {
      assert(display.shortest[name] >= ticks, `${name} is ${display.shortest[name]}`);
    }
  });
});

// --- Rectangles and text

test('fills a rectangle, and nothing else', async () => {
  await withDisplay(async (type, display) => {
    // 300 needs both of the bytes that say where the left is.
    assert.equal(await type('lcd-start-pins 7 255 0 0 lcd-colour 300 200 20 40 lcd-rectangle . depth .'), '7 0 ok');
    const pixels = picture(display);
    assert.deepEqual(part(pixels, 300, 200, 20, 40), all(RED, 20, 40));
    assert.equal(howManyDrawn(pixels), 20 * 40);
  });
});

test('draws nothing if a rectangle has no width or no height', async () => {
  await withDisplay(async (type, display) => {
    await type('lcd-start-pins');
    assert.equal(await type('7 1 10 10 0 5 lcd-rectangle 1 10 10 5 0 lcd-rectangle . depth .'), '7 0 ok');
    assert.equal(howManyDrawn(picture(display)), 0);
  });
});

test('shows text anywhere, in white on black', async () => {
  await withDisplay(async (type, display) => {
    await type(': say s" Ag" 101 53 lcd-text ;');
    assert.equal(await type('lcd-start-pins 7 say . depth .'), '7 0 ok');
    const pixels = picture(display);
    // A letter is 12 pixels wide and 16 tall, unless you choose another size.
    assert.deepEqual(part(pixels, 101, 53, 12, 16), drawn(A, 2, WHITE, BLACK));
    assert.deepEqual(part(pixels, 113, 53, 12, 16), drawn(G, 2, WHITE, BLACK));
    assert.equal(howManyDrawn(pixels), 2 * 12 * 16);
  }, TEXT);
});

test('can change the size and the colours of text', async () => {
  await withDisplay(async (type, display) => {
    await type('lcd-start-pins 255 0 0 lcd-colour lcd-ink ! 0 0 255 lcd-colour lcd-paper !');
    await type(': say s" Ag" 10 20 lcd-text ;');
    for (const size of [1, 5]) {
      display.commands = [];
      assert.equal(await type(`${size} lcd-size ! say depth .`), '0 ok');
      const pixels = picture(display);
      assert.deepEqual(part(pixels, 10, 20, 6 * size, 8 * size), drawn(A, size, RED, BLUE));
      assert.deepEqual(part(pixels, 10 + 6 * size, 20, 6 * size, 8 * size), drawn(G, size, RED, BLUE));
    }
  }, TEXT);
});

test('shows nothing for text with no characters', async () => {
  await withDisplay(async (type, display) => {
    assert.equal(await type('lcd-start-pins 0 0 10 20 lcd-text depth .'), '0 ok');
    assert.equal(howManyDrawn(picture(display)), 0);
  }, TEXT);
});

test('the example of a game fits on the display', async () => {
  await withDisplay(async (type, display) => {
    assert.equal(await type('lcd-start text-test depth .'), '0 ok');
    assert.equal(howManyDrawn(picture(display)), WIDTH * HEIGHT);
  }, TEXT);
});
