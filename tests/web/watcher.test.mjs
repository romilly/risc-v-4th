// Watches Forth on the simulated Pico, one word at a time.

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Connection } from '../../docs/web/connection.js';
import { SimulatedLink, simulatedSerial } from '../../docs/web/simulated_link.js';
import { Watcher } from '../../docs/web/watcher.js';

const loadKernel = async () => new Uint8Array(readFileSync(process.env.PICO_KERNEL));
const storage = { getItem: () => null, setItem() {} };

async function withWatcher(definitions, test) {
  const link = new SimulatedLink(loadKernel, storage);
  const connection = new Connection(simulatedSerial, { makeLink: () => link });
  try {
    const forth = await connection.connect();
    const watcher = await Watcher.open(link, forth);
    for (const line of definitions) assert.equal(await forth.typeLine(line), 'ok\n');
    await test(watcher, forth);
  } finally {
    await connection.disconnect();
  }
}

// Every step, as the name of the word that runs next and the data stack before it does.
async function steps(watcher, line) {
  const answer = watcher.type(line);
  const all = [];
  for (let step = await watcher.step(); step; step = await watcher.step()) {
    all.push(`${step.name} ${step.stack.join(' ')}`.trim().toLowerCase());
  }
  return [all, await answer];
}

for (const [title, definitions, line, expected, answer] of [
  ['a definition', [': square dup * ;'], '7 square .',
    ['7', 'square 7', 'dup 7', '* 7 7', 'exit 49', '. 49'], '49 ok\n'],
  ['a definition that uses another', [': square dup * ;', ': squares square swap square + ;'], '3 4 squares .',
    ['3', '4 3', 'squares 3 4', 'square 3 4', 'dup 3 4', '* 3 4 4', 'exit 3 16', 'swap 3 16', 'square 16 3', 'dup 16 3',
      '* 16 3 3', 'exit 16 9', '+ 16 9', 'exit 25', '. 25'], '25 ok\n'],
  ['a loop', [': count 2 0 do i . loop ;'], 'count',
    ['count', 'lit', 'lit 2', '(do) 2 0', 'i', '. 0', 'lit', '(+loop) 1', 'i', '. 1', 'lit', '(+loop) 1', 'exit'], '0 1 ok\n'],
  ['words with nothing to define them', [], '1 2 + .', ['1', '2 1', '+ 1 2', '. 3'], '3 ok\n'],
  ['numbers in another base', [], 'hex ff -1 decimal drop .',
    ['hex', 'ff', '-1 255', 'decimal 255 -1', 'drop 255 -1', '. 255'], '255 ok\n'],
  // A number in a definition is not put on the stack until the definition runs.
  ['a line that makes a definition', [], ': five 5 ; five .', [':', ';', 'five', 'lit', 'exit 5', '. 5'], '5 ok\n'],
  // Forth tries a name that it does not know as a number.
  ['a line with an unknown name', [], '1 frob 2', ['1', 'frob 1'], 'frob ?\n'],
  ['a mistake', [': broken drop drop ;'], '1 broken 5 .',
    ['1', 'broken 1', 'drop 1', 'drop', 'exit'], 'stack underflow\n'],
]) {
  test(`shows each word of ${title}`, async () => {
    await withWatcher(definitions, async (watcher, forth) => {
      assert.deepEqual(await steps(watcher, line), [expected, answer]);
      // Forth carries on as usual afterwards.
      assert.equal(await forth.typeLine('5 6 + . depth .'), '11 0 ok\n');
    });
  });
}

test('shows the return stack, and where each word is', async () => {
  await withWatcher([': inner 5 >r r> drop ;', ': outer inner ;'], async (watcher) => {
    const answer = watcher.type('outer');
    const all = [];
    for (let step = await watcher.step(); step; step = await watcher.step()) all.push(step);
    await answer;
    assert.deepEqual(all.map(({ name, returnStack }) => `${name.toLowerCase()} ${returnStack.length}`),
      ['outer 0', 'inner 1', 'lit 2', '>r 2', 'r> 3', 'drop 2', 'exit 2', 'exit 1']);
    assert.equal(all[4].returnStack[2], 5);
    // Only a word that was typed has no place in a definition.
    assert.equal(all[0].address, null);
    // INNER goes back to the word after it in OUTER.
    assert.equal(all[2].returnStack[1], all[1].address + 4);
  });
});

test('says which steps are numbers that were typed', async () => {
  await withWatcher([], async (watcher) => {
    const answer = watcher.type('7 negate');
    const { name, word, address, returnStack } = await watcher.step();
    assert.deepEqual({ name, word, address, returnStack }, { name: '7', word: null, address: null, returnStack: [] });
    assert.notEqual((await watcher.step()).word, null);
    assert.equal(await watcher.step(), null);
    await answer;
  });
});

test('finds the name of every word', async () => {
  await withWatcher([': a ;', ': ab ;', ': abc ;', `: ${'long'.repeat(12)} ;`], async (watcher, forth) => {
    const names = (await forth.typeLine('words')).replace(/ok\n$/, '').trim().split(/\s+/);
    assert(names.length > 170);
    for (const name of names) {
      const word = Number((await forth.typeLine(`' ${name} .`)).split(' ')[0]);
      assert.equal(watcher.nameOf(word), name);
    }
  });
});

test('shows the answer as soon as the word that writes it has run', async () => {
  await withWatcher([': two 1 . 2 . ;'], async (watcher, forth) => {
    let shown = '';
    const answer = watcher.type('two', (text) => { shown += text; });
    const seen = [];
    for (let step = await watcher.step(); step; step = await watcher.step()) seen.push(shown);
    assert.deepEqual(seen, ['', '', '', '1 ', '1 ', '1 2 ']);
    assert.equal(await answer, '1 2 ok\n');
  });
});

test('Ctrl-C stops a word that never ends', async () => {
  for (const line of [': forever begin again ;', ': forever begin key drop again ;']) {
    await withWatcher([line], async (watcher, forth) => {
      const answer = watcher.type('forever');
      for (let count = 0; count < 2; count += 1) assert(await watcher.step());
      await forth.stop();
      let count = 0;
      while (await watcher.step()) { count += 1; assert(count < 100); }
      assert.match(await answer, /stopped/);
    });
  }
});

test('can stop watching, and let the rest of the line run', async () => {
  await withWatcher([': square dup * ;'], async (watcher) => {
    const answer = watcher.type('7 square .');
    assert.equal((await watcher.step()).name, '7');
    watcher.finish();
    assert.equal(await answer, '49 ok\n');
  });
});

test('does not show a word that an interrupt runs', async () => {
  await withWatcher(['variable ticks', ': tick 1 ticks +! ;', "' tick 1 every", ': wait 20 ms ;'], async (watcher, forth) => {
    const [all] = await steps(watcher, 'wait');
    assert.deepEqual(all, ['wait', 'lit', 'ms 20', 'exit']);
    assert.equal(await forth.typeLine('ticks @ 0> .'), '-1 ok\n');
  });
});
