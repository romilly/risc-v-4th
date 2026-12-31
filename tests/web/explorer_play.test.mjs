// Plays tic-tac-toe with the buttons of a pretend Pimoroni Explorer, and a pretend pad.
//
// This is not in explorer_game.test.mjs because Node limits the time for a whole file.

import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BUTTONS, game } from './game_on_screen.mjs';
import { GAME, withDisplay } from './pretend_lcd.mjs';

// Start the game, and return a function that waits until it looks right.
function startPlaying(display, forth) {
  const running = forth.typeLine('explorer-game');
  const until = async (state) => {
    for (let tries = 0; tries < 100; tries += 1) {
      await pause(20);
      // Forth may be in the middle of drawing, and then there is no whole picture yet.
      try { if (game(display) === state) return; } catch { /* look again */ }
    }
    assert.equal(game(display), state);
  };
  // After a button is let go, wait until the game has seen that. It looks at the six buttons
  // in turn, and then the pad. So after 12 looks, it has been through all of them.
  const seesRelease = async () => {
    const enough = display.looks + 12;
    for (let tries = 0; tries < 100 && display.looks < enough; tries += 1) await pause(20);
    assert(display.looks >= enough);
  };
  return { running, until, seesRelease };
}
const pause = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

test('can be played with the buttons, until Ctrl-C', async () => {
  await withDisplay(async (type, display, forth) => {
    const { running, until, seesRelease } = startPlaying(display, forth);
    await until('... ... ... 5');
    // Holding a button down only moves once.
    display.pressed = BUTTONS.B;
    await until('... ... ... 6');
    await pause(150);
    assert.equal(game(display), '... ... ... 6');
    display.pressed = null;
    await seesRelease();
    display.pressed = BUTTONS.C;
    await until('... ..X ... 6');
    display.pressed = null;
    await forth.stop();
    assert.match(await running, /stopped/);
  }, GAME);
});

test('can be played with the pad, and the buttons still work', async () => {
  await withDisplay(async (type, display, forth, pad) => {
    const { running, until, seesRelease } = startPlaying(display, forth);
    await until('... ... ... 5');
    const steps = [['L', '... ... ... 4'], ['U', '... ... ... 1'], ['A', 'X.. ... ... 1'], ['R', 'X.. ... ... 2'],
      ['D', 'X.. ... ... 5'], ['+', '... ... ... 5']];
    for (const [button, state] of steps) {
      pad.pressed = button;
      await until(state);
      pad.pressed = null;
      await seesRelease();
    }
    display.pressed = BUTTONS.C;
    await until('... .X. ... 5');
    display.pressed = null;
    await forth.stop();
    assert.match(await running, /stopped/);
  }, GAME, { hasPad: true });
});

test('the pad says which of its buttons are down', async () => {
  await withDisplay(async (type, display, forth, pad) => {
    assert.equal(await type('20 i2c-pins i2c-start-up pad-here? .'), '-1 ok');
    assert.equal(await type('pad-buttons .'), '0 ok');
    for (const [name, word] of [['U', 'pad-up'], ['L', 'pad-left'], ['R', 'pad-right'], ['D', 'pad-down'], ['-', 'pad-minus'],
      ['+', 'pad-plus'], ['A', 'pad-a'], ['B', 'pad-b'], ['X', 'pad-x'], ['Y', 'pad-y']]) {
      pad.pressed = name;
      assert.equal(await type(`${word} pad-pressed? . pad-buttons ${word} = . depth .`), '-1 -1 0 ok', name);
    }
  }, GAME, { hasPad: true });
});

test('says so if there is no pad', async () => {
  await withDisplay(async (type) => {
    assert.equal(await type('20 i2c-pins i2c-start-up pad-here? . depth .'), '0 0 ok');
  }, GAME);
});
