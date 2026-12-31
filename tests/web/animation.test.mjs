// Checks what an animation shows at each step, without a browser.

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Animation } from '../../docs/web/animation.js';
import { SimulatedLink } from '../../docs/web/simulated_link.js';

const loadKernel = async () => new Uint8Array(readFileSync(process.env.PICO_KERNEL));
const makeLink = () => new SimulatedLink(loadKernel, { getItem: () => null, setItem() {} });

async function withAnimation(source, test, needs = '') {
  const animation = await Animation.start({ source, needs, makeLink });
  try { await test(animation); } finally { await animation.close(); }
}

// Every step, up to the end.
async function views(animation) {
  const all = [];
  do all.push(await animation.step()); while (!all.at(-1).isFinished);
  return all;
}

const typedWord = ({ line, typed }) => (typed ? line.slice(typed.start, typed.end) : null);
const marked = ({ definitions, place }) => (place ? definitions[place.definition].steps[place.step].text.toLowerCase() : null);

test('goes through a definition', async () => {
  await withAnimation(': square dup * ;\n7 square .', async (animation) => {
    const all = await views(animation);
    assert.deepEqual(all.map((view) => [view.next?.toLowerCase(), typedWord(view), marked(view), view.stack.join(' '), view.answer]), [
      ['7', '7', null, '', ''],
      ['square', 'square', null, '7', ''],
      ['dup', 'square', 'dup', '7', ''],
      ['*', 'square', '*', '7 7', ''],
      ['exit', 'square', 'exit', '49', ''],
      ['.', '.', null, '49', ''],
      [undefined, null, null, '', '49 ok\n'],
    ]);
    const [{ line, definitions }] = all;
    assert.equal(line, '7 square .');
    assert.deepEqual(definitions.map(({ name, steps }) => [name, steps.map(({ text }) => text.toLowerCase())]),
      [['square', ['dup', '*', 'exit']]]);
  });
});

test('says where each definition will go back to', async () => {
  await withAnimation(': square dup * ;\n: cube dup square * ;\n3 cube .', async (animation) => {
    const all = await views(animation);
    const inSquare = all.find((view) => marked(view) === 'dup' && view.definitions[view.place.definition].name === 'square');
    assert.deepEqual(inSquare.returnStack, ['back to the prompt', 'back to cube']);
    // CUBE is still at SQUARE. Nothing waits before that, or after it.
    const waiting = ({ definitions, waiting }) => waiting.map((place) => marked({ definitions, place }));
    assert.deepEqual(waiting(inSquare), ['square']);
    assert.deepEqual(all.filter((view) => marked(view) === 'dup' && !waiting(view).length).length, 1);
    assert.deepEqual(waiting(all.at(-1)), []);
    assert.equal(all.at(-1).answer, '27 ok\n');
  });
});

test('shows numbers on the return stack as numbers', async () => {
  await withAnimation(': keep >r r> ;\n5 keep .', async (animation) => {
    const all = await views(animation);
    assert.deepEqual(all.find((view) => marked(view) === 'r>').returnStack, ['back to the prompt', '5']);
  });
});

test('says when EXECUTE will go back to a definition', async () => {
  await withAnimation(": square dup * ;\n: twice >r r@ execute r> execute ;\n2 ' square twice .", async (animation) => {
    const [first] = (await views(animation)).filter((view) => marked(view) === 'dup');
    assert.deepEqual(first.returnStack.filter((text) => text.startsWith('back')), ['back to the prompt', 'back to twice']);
    assert.deepEqual(first.waiting.length, 1);
  });
});

test('does not take the end of a loop for a place to go back to', async () => {
  await withAnimation(': count 2 0 do i . loop ;\ncount', async (animation) => {
    const inLoop = (await views(animation)).find((view) => marked(view) === 'i');
    assert.deepEqual(inLoop.returnStack, ['back to the prompt', 'where the loop ends', '2', '0']);
    assert.deepEqual(inLoop.waiting, []);
  });
});

test('marks a number, or some text, that belongs to the word before it', async () => {
  await withAnimation(': greet ." Hello" 5 . ;\ngreet', async (animation) => {
    const all = await views(animation);
    assert.deepEqual([...new Set(all.map(marked))], [null, 's" hello"', 'type', 'lit 5', '.', 'exit']);
    assert.equal(all.at(-1).answer, 'Hello5 ok\n');
  });
});

test('loads other words first, and lays them out too if they are in the source', async () => {
  await withAnimation(': quad double double ;\n\\ Watch this.\n4 quad .\n\n', async (animation) => {
    const all = await views(animation);
    assert.equal(all[0].line, '4 quad .');
    assert.deepEqual(all[0].definitions.map(({ name }) => name), ['double', 'quad']);
    assert.equal(all.at(-1).answer, '16 ok\n');
  }, ': double\n  dup + ;');
});

test('lays out a word once, and only words that have a list of others', async () => {
  await withAnimation('variable total\n: add total +! ;\n: add 1+ add ;\n2 add total @ .', async (animation) => {
    const [{ definitions }] = await views(animation);
    assert.deepEqual(definitions.map(({ name }) => name), ['add']);
  });
});

test('ends with what is left on the stack', async () => {
  await withAnimation('hex\n10 20', async (animation) => {
    assert.deepEqual((await views(animation)).at(-1).stack, [16, 32]);
  });
});

test('ends at a mistake, with what Forth says', async () => {
  await withAnimation(': broken drop drop ;\n1 broken', async (animation) => {
    const last = (await views(animation)).at(-1);
    assert.deepEqual([last.answer, last.stack], ['stack underflow\n', []]);
  });
});

test('can be closed in the middle of a word that never ends', async () => {
  const animation = await Animation.start({ source: ': forever begin key drop again ;\nforever', makeLink });
  for (let count = 0; count < 2; count += 1) await animation.step();
  const waiting = animation.step();          // for a key that nobody presses
  setTimeout(() => animation.close(), 20);
  assert.equal(await waiting, null);
});

for (const [source, message] of [
  ['', /nothing to watch/],
  ['\\ Only a comment', /nothing to watch/],
  [': square\n  dup * ;', /last line/],
  [': square dupp * ;\n7 square .', /line 1: [^]*dupp \?/],
  ['include gcd.fs\n1 .', /cannot include/],
  ['1 . bye', /stop Forth/],
]) {
  test(`explains what is wrong with ${JSON.stringify(source)}`, async () => {
    await assert.rejects(Animation.start({ source, makeLink }), message);
  });
}
