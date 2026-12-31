// Plays tic-tac-toe on a pretend Pimoroni Explorer.

import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BUTTONS, game, O, X } from './game_on_screen.mjs';
import { GAME, part, picture, WHITE, withDisplay } from './pretend_lcd.mjs';

// Press some buttons, without waiting for real ones.
const press = async (type, names) => {
  for (const name of names) await type(`${BUTTONS[name]} press`);
};
const start = async (type) => { await type('lcd-start new-explorer-game'); };

test('begins with an empty board, and the middle chosen', async () => {
  await withDisplay(async (type, display) => {
    await start(type);
    assert.equal(await type('depth .'), '0 ok');
    assert.equal(game(display), '... ... ... 5');
    // The lines of the grid are white.
    assert.equal(picture(display)[10][79], WHITE);
    assert.equal(picture(display)[79][10], WHITE);
  }, GAME);
});

test('moves round the board, and from each edge to the other', async () => {
  await withDisplay(async (type, display) => {
    await start(type);
    for (const [buttons, square] of [['A', 4], ['A', 6], ['B', 4], ['X', 1], ['X', 7], ['Y', 1], ['BY', 5], ['Y', 8]]) {
      await press(type, buttons);
      assert.equal(game(display), `... ... ... ${square}`);
    }
    assert.equal(await type('depth .'), '0 ok');
  }, GAME);
});

test('plays in the chosen square, unless it is taken', async () => {
  await withDisplay(async (type, display) => {
    await start(type);
    await press(type, 'C');
    assert.equal(game(display), '... .X. ... 5');
    await press(type, 'C');
    assert.equal(game(display), '... .X. ... 5');
    await press(type, 'AXC');
    assert.equal(game(display), 'O.. .X. ... 1');
    // Going back to a square that is taken makes it grey again, and leaving it does not.
    await press(type, 'YB');
    assert.equal(game(display), 'O.. .X. ... 5');
    await press(type, 'CB');
    assert.equal(game(display), 'O.. .X. ... 6');
    assert.equal(await type('depth .'), '0 ok');
  }, GAME);
});

// What is on the right, as pixels.
const message = (display) => JSON.stringify(part(picture(display), 240, 0, 80, 48));

test('says whose turn it is, and who has won', async () => {
  await withDisplay(async (type, display) => {
    // Draw what it should say, in the same place.
    const expected = async (first, second) => {
      display.commands = [];
      await type('0 240 0 80 48 lcd-rectangle 0 lcd-paper ! 2 lcd-size ! 255 255 255 lcd-colour lcd-ink !');
      await type(`: say s" ${first}" 244 8 lcd-text s" ${second}" 244 28 lcd-text ; say`);
      const shown = message(display);
      display.commands = [];
      return shown;
    };
    await type('lcd-start');
    const [xToPlay, oToPlay] = [await expected('X to', 'play'), await expected('O to', 'play')];
    const [xWins, nobodyWins] = [await expected('X', 'wins'), await expected('Nobody', 'wins')];
    await start(type);
    assert.equal(message(display), xToPlay);
    await press(type, 'C');
    assert.equal(message(display), oToPlay);
    await type('new-explorer-game');
    for (const square of [1, 4, 2, 5, 3]) await type(`${square} choose ${BUTTONS.C} press`);
    assert.equal(game(display), 'XXX OO. ... 3');
    assert.equal(message(display), xWins);
    // Nobody can play now, until someone presses Z.
    await press(type, 'YBC');
    assert.equal(game(display), 'XXX OO. ... 4');
    await press(type, 'Z');
    assert.equal(game(display), '... ... ... 5');
    assert.equal(message(display), xToPlay);
    for (const square of [1, 2, 3, 5, 4, 6, 8, 7, 9]) await type(`${square} choose ${BUTTONS.C} press`);
    assert.equal(message(display), nobodyWins);
  }, GAME);
});

test('the Pico can play against one person', async () => {
  await withDisplay(async (type, display) => {
    await type('one-player');
    await start(type);
    const xToPlay = message(display);
    await press(type, 'C');
    assert.equal(game(display), 'O.. .X. ... 5');
    assert.equal(message(display), xToPlay);
    // It does not play when its opponent cannot, or after the end.
    await press(type, 'C');
    assert.equal(game(display), 'O.. .X. ... 5');
    for (const square of [9, 2, 4, 7]) await type(`${square} choose ${BUTTONS.C} press`);
    assert.equal(game(display), 'OXO XXO XOX 7');
    assert.equal(await type('depth .'), '0 ok');
  }, GAME);
});
