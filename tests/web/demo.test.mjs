import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { playDemo, readDemo } from '../../docs/web/demo.js';
import { withForth } from './qemu_link.mjs';

const EXAMPLES = new URL('../../examples/', import.meta.url);

test('reads the steps of a demo, and leaves out other comments', () => {
  const demo = `\\ An ordinary comment
\\ @say Add two numbers
1 2 + .

\\ @pause 1.5
\\ @stop-after 3
forever
\\ @mistake
frob
\\ @say
`;
  assert.deepEqual(readDemo(demo), [
    { number: 2, say: 'Add two numbers' },
    { number: 3, type: '1 2 + .' },
    { number: 5, pause: 1.5 },
    { number: 7, type: 'forever', stopAfter: 3 },
    { number: 9, type: 'frob', mistake: true },
    { number: 10, say: '' },
  ]);
});

for (const [mistake, message] of [
  ['1 .\n\\ @puase 2', /line 2: .*@puase/],
  ['\\ @pause soon', /line 1: [^]*number of seconds/],
  ['\\ @stop-after 2', /line 1: [^]*needs a line of Forth after it/],
  ['include gcd.fs', /line 1: [^]*cannot include/],
]) {
  test(`explains what is wrong with ${JSON.stringify(mistake)}`, () => {
    assert.throws(() => readDemo(mistake), message);
  });
}

// Play a demo at a real Forth, without waiting for the pauses. Returns what happened.
async function play(text) {
  const events = [];
  let answer = '';
  // An answer can arrive in pieces, so keep it until something else happens.
  const finishAnswer = () => {
    if (answer) events.push(answer);
    answer = '';
  };
  await withForth(async (conversation) => {
    await playDemo(readDemo(text), conversation, {
      say: (caption) => { finishAnswer(); events.push(`say ${caption}`); },
      pause: async (seconds) => { finishAnswer(); events.push(`pause ${seconds}`); },
      typeSlowly: async (line) => { finishAnswer(); events.push(`> ${line}`); },
      show: (text) => { answer += text; },
    });
  });
  finishAnswer();
  return events;
}

test('plays the steps in order', async () => {
  assert.deepEqual(await play('\\ @say Adding\n1 2 + .\n\\ @pause 2\n: two\n2 ;'),
    ['say Adding', '> 1 2 + .', '3 ok\n', 'pause 2', '> : two', '> 2 ;', 'ok\n']);
});

test('stops a program that would run for ever', async () => {
  const events = await play(': forever begin 0 until ;\n\\ @stop-after 0.2\nforever\n7 .');
  assert.deepEqual(events.slice(-2), ['> 7 .', '7 ok\n']);
});

test('ends the demo at a mistake', async () => {
  await assert.rejects(play('1 .\nfrob\n2 .'), /line 2: frob\nfrob \?/);
});

test('carries on after a mistake that is part of the demo', async () => {
  assert.deepEqual((await play('\\ @mistake\nfrob\n2 .')).slice(-2), ['> 2 .', '2 ok\n']);
});

test('says so if a mistake that is part of the demo does not happen', async () => {
  await assert.rejects(play('\\ @mistake\n1 .'), /line 2: [^]*no mistake/);
});

test('the example demos have no mistakes in their steps', () => {
  const demos = readdirSync(EXAMPLES).filter((name) => name.endsWith('-demo.fs'));
  assert.notEqual(demos.length, 0);
  for (const name of demos) readDemo(readFileSync(new URL(name, EXAMPLES), 'utf8'));
});

// Demos that use the Pico's pins can only be played at a board.
test('the first demo plays to the end', async () => {
  const demo = readFileSync(new URL('meet-forth-demo.fs', EXAMPLES), 'utf8');
  const events = await play(demo);
  assert(events.includes('\n* \n** \n*** \n**** \n***** ok\n'), events.join('\n'));
});
