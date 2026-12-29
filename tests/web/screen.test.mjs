import test from 'node:test';
import assert from 'node:assert/strict';
import { addText } from '../../docs/web/screen.js';

// The little of a web page that addText needs.
function fakeScreen() {
  const pieces = [];
  return {
    get lastChild() { return pieces.at(-1) ?? null; },
    append(piece) { pieces.push({ ...piece, remove() { pieces.pop(); } }); },
    get text() { return pieces.map((piece) => piece.textContent).join(''); },
  };
}

function shown(...texts) {
  const screen = fakeScreen();
  for (const text of texts) addText(screen, text, (textContent) => ({ textContent }));
  return screen.text;
}

test('text is added as it is', () => {
  assert.equal(shown('one ', 'two\n'), 'one two\n');
});

test('backspace removes the character before it', () => {
  assert.equal(shown('cat\b \bn'), 'can');
});

test('backspace reaches text that came earlier', () => {
  assert.equal(shown('ca', 't', '\b', ' ', '\b', '\b', 'up'), 'cup');
});

test('backspace stays on its own line', () => {
  assert.equal(shown('ok\n', '\b\bx'), 'ok\nx');
  assert.equal(shown('\bx'), 'x');
});
