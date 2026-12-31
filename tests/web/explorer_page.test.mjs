// Checks the page about the Pimoroni Explorer, by running its examples on a pretend one.

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { GAME, withDisplay } from './pretend_lcd.mjs';

const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), 'utf8');
const PAGE = read('docs/explorer.md');

test('the examples work, and the page says what Forth answers', async () => {
  const [, ...parts] = PAGE.split('```forth\n');
  assert(parts.length > 0);
  await withDisplay(async (type) => {
    await type('lcd-start');
    for (const part of parts) {
      const [code, text] = part.split('\n```');
      for (const line of code.split('\n')) {
        const answer = await type(line);
        // Only a real board can say how long something takes.
        if (answer !== 'ok' && !answer.includes('ticks')) assert(text.includes(`\`${answer}\``), answer);
      }
    }
    assert.equal(await type('depth .'), '0 ok');
  }, GAME);
});

test('a browser can load each of the files that the page links to', () => {
  const names = new Set([...PAGE.matchAll(/blob\/main\/examples\/([\w-]+\.fs)/g)].map(([, name]) => name));
  assert(names.has('explorer-game.fs'));
  for (const name of names) assert.doesNotMatch(read(`examples/${name}`), /^\s*include\s/im, name);
});
