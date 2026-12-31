// Reads a game of tic-tac-toe from the pretend Explorer's display.

import assert from 'node:assert/strict';
import { BLACK, drawn, part, picture } from './pretend_lcd.mjs';

export const BUTTONS = { A: 16, B: 15, C: 14, X: 17, Y: 18, Z: 19 };
// The colour behind the chosen square says whether anyone can play there.
const [DARK_BLUE, GREY] = [0x0010, 0x630c];
export const [CROSS, NOUGHT] = [0xf800, 0x07e0];
export const X = '#...#. #...#. .#.#.. ..#... .#.#.. #...#. #...#. ......';
export const O = '.###.. #...#. #...#. #...#. #...#. #...#. .###.. ......';

// Where a square begins, from its number.
const corner = (square) => [80 * ((square - 1) % 3), 80 * Math.floor((square - 1) / 3)];

// The mark in each square, such as 'X.. .O. ...', and the number of the chosen one.
export function game(display) {
  const pixels = picture(display);
  const chosen = [];
  const marks = [1, 2, 3, 4, 5, 6, 7, 8, 9].map((square) => {
    const [left, top] = corner(square);
    const paper = pixels[top + 4][left + 4];
    if (paper !== BLACK) chosen.push([square, paper]);
    const shown = JSON.stringify(part(pixels, left + 20, top + 12, 48, 64));
    if (shown === JSON.stringify(drawn(X, 8, CROSS, paper))) return 'X';
    if (shown === JSON.stringify(drawn(O, 8, NOUGHT, paper))) return 'O';
    const inside = part(pixels, left + 4, top + 4, 72, 72).flat();
    assert(inside.every((colour) => colour === paper));
    return '.';
  });
  assert.equal(chosen.length, 1);
  const [[square, paper]] = chosen;
  assert.equal(paper, marks[square - 1] === '.' ? DARK_BLUE : GREY);
  return `${marks.join('').replace(/(...)(?=.)/g, '$1 ')} ${square}`;
}

// Press some buttons, without waiting for real ones.
export const press = async (type, names) => {
  for (const name of names) await type(`${BUTTONS[name]} press`);
};
export const start = async (type) => { await type('lcd-start new-explorer-game'); };

// What is on the right, as pixels.
export const message = (display) => JSON.stringify(part(picture(display), 240, 0, 80, 48));
