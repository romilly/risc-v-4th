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
    assert.deepEqual(inLoop.returnStack, ['back to the prompt', 'where the loop ends', 'limit 2', 'count 0']);
    assert.deepEqual(inLoop.waiting, []);
  });
});

test('marks a number, or some text, that belongs to the word before it', async () => {
  await withAnimation(': greet ." Hello" 5 . ;\ngreet', async (animation) => {
    const all = await views(animation);
    // The text is one step, although Forth has several words for it.
    assert.deepEqual(all.map(marked), [null, 's" hello"', 'type', 'lit 5', '.', 'exit', null]);
    assert.deepEqual([all[1].next.toLowerCase(), all[1].jump, all[2].stack.length], ['s" hello"', null, 2]);
    assert.equal(all.at(-1).answer, 'Hello5 ok\n');
  });
});

const arrowsOf = async (source) => {
  let arrows;
  await withAnimation(source, async (animation) => {
    const { definitions: [{ steps, arrows: found }] } = await animation.step();
    // No step shows an address, because an arrow says where it goes.
    for (const { text } of steps) assert.doesNotMatch(text, /[0-9A-F]{8}/);
    arrows = found.map(({ from, to, lane }) => `${steps[from].text} ${from} to ${to} in ${lane}`.toLowerCase());
  });
  return arrows;
};

test('has an arrow for each branch', async () => {
  assert.deepEqual(await arrowsOf(': sign 0< if -1 else 1 then ;\n5 sign .'), ['0branch 1 to 4 in 1', 'branch 3 to 5 in 0']);
  assert.deepEqual(await arrowsOf(': down begin 1- dup 0= until ;\n2 down'), ['0branch 3 to 0 in 0']);
  assert.deepEqual(await arrowsOf(': plain dup * ;\n2 plain'), []);
});

test('has an arrow for each loop, and to its end if the program can leave it', async () => {
  assert.deepEqual(await arrowsOf(': count 3 0 do i . loop ;\ncount'), ['(+loop) 6 to 3 in 0']);
  assert.deepEqual(await arrowsOf(': count 3 0 do leave loop ;\ncount'), ['leave 3 to 6 in 1', '(+loop) 5 to 3 in 0']);
});

test('keeps arrows that overlap apart', async () => {
  await withAnimation(': grid 2 0 do 2 0 do i j + 2 > if leave then loop loop ;\ngrid', async (animation) => {
    const { definitions: [{ arrows }] } = await animation.step();
    const ends = ({ from, to }) => [Math.min(from, to), Math.max(from, to)];
    for (const one of arrows) {
      for (const other of arrows) {
        const [[low, high], [otherLow, otherHigh]] = [ends(one), ends(other)];
        if (one !== other && one.lane === other.lane) assert(high < otherLow || otherHigh < low);
      }
    }
    // The outer loop goes round the outside.
    assert.equal(Math.max(...arrows.map(({ lane }) => lane)), arrows.at(-1).lane);
  });
});

for (const source of [
  ': sign 0< if -1 else 1 then ;\n5 sign -5 sign . .',
  ': down begin dup . 1- dup 0= until drop ;\n3 down',
  ': below begin dup 3 < while 1+ repeat ;\n1 below .',
  ': count 3 0 do i . loop ;\ncount',
  ': back 0 6 do i . -2 +loop ;\nback',
  ': odd 5 0 do i . 3 +loop ;\nodd',
  ': some 5 0 ?do i 2 = if leave then i . 2 +loop ;\nsome',
  ': none 0 0 ?do i . loop ;\nnone',
  ': grid 2 0 do 2 0 do i j + . loop loop ;\ngrid',
  ': edge -2147483647 2147483646 do i . loop ;\nedge',
  ': pick-one case 1 of 10 endof 2 of 20 endof 30 swap endcase ;\n2 pick-one 5 pick-one . .',
]) {
  test(`says which way each branch will go in ${source.split('\n')[0]}`, async () => {
    await withAnimation(source, async (animation) => {
      const all = await views(animation);
      const jumps = all.filter(({ jump }) => jump);
      assert(jumps.length > 0);
      for (const view of jumps) {
        const { place: { step }, jump } = view;
        const after = all[all.indexOf(view) + 1].place.step;
        assert.equal(after, jump.willJump ? jump.to : step + 1, `${marked(view)} ${view.stack}`);
      }
      // Every other step goes on to the one after it, or leaves the definition.
      for (const [index, view] of all.entries()) {
        const after = all[index + 1]?.place;
        if (view.place && !view.jump && after) assert.equal(after.step, view.place.step + 1, marked(view));
      }
    });
  });
}

test('explains each branch in words', async () => {
  const notes = async (source) => {
    let all;
    await withAnimation(source, async (animation) => { all = await views(animation); });
    return all.filter(({ note }) => note).map((view) => `${marked(view)}: ${view.note}`);
  };
  assert.deepEqual(await notes(': sign 0< if -1 else 1 then ;\n5 sign -5 sign'), [
    '0branch: The top of the stack is 0, so it will jump.',
    '0branch: The top of the stack is not 0, so it will not jump.',
    'branch: It always jumps.',
  ]);
  assert.deepEqual(await notes(': count 2 0 do i drop loop ;\ncount'), [
    '(+loop): The count will be 1, so it will go round again.',
    '(+loop): The count will be 2, so the loop ends.',
  ]);
  assert.deepEqual(await notes(': once 9 0 do leave loop ;\nonce'), ['leave: It jumps to the end of the loop.']);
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

test('shows the LED, once the code uses it', async () => {
  await withAnimation('25 pin-high', async (animation) => {
    assert.equal(animation.pins.led, null);
  });
  await withAnimation('25 pin-output\n25 pin-high 25 pin-low', async (animation) => {
    const seen = [];
    for (;;) {
      const { next } = await animation.step();
      seen.push([next && next.toLowerCase(), animation.pins.led]);
      if (next === null) break;
    }
    assert.deepEqual(seen, [['25', false], ['pin-high', false], ['25', true], ['pin-low', true], [null, false]]);
  });
});

test('says when the LED changes', async () => {
  await withAnimation('25 pin-output\n25 pin-high', async (animation) => {
    let changes = 0;
    animation.onPins = () => { changes += 1; };
    await views(animation);
    assert(changes > 0);
  });
});

test('the button stays pressed while someone steps through the code', async () => {
  await withAnimation('15 pin-input\n15 pin-read .', async (animation) => {
    assert(animation.pins.hasButton);
    animation.press(true);
    await new Promise((resolve) => { setTimeout(resolve, 20); });       // the contacts bounce
    assert.equal((await views(animation)).at(-1).answer, '0 ok\n');
  });
});
