// Plays tic-tac-toe against the Pico, on a pretend Pimoroni Explorer.
//
// This is not in explorer_game.test.mjs because Node limits the time for a whole file.

import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BUTTONS, game, message, press, start } from './game_on_screen.mjs';
import { GAME, withDisplay } from './pretend_lcd.mjs';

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
