import assert from 'node:assert/strict';
import { test } from 'node:test';
import { definitions, runCode } from '../../docs/web/lesson.js';
import { withForth } from './qemu_link.mjs';

// Run some code, and return what the student sees.
async function run(conversation, source, needs) {
  let shown = '';
  await runCode(conversation, { source, needs }, (text) => { shown += text; });
  return shown;
}

test('shows each line with its answer', async () => {
  await withForth(async (forth) => {
    assert.equal(await run(forth, '2 3\n\\ a comment\n+ .'), '> 2 3\nok\n> + .\n5 ok\n');
  });
});

test('loads the words that a step needs, without showing them', async () => {
  await withForth(async (forth) => {
    assert.equal(await run(forth, '7 squared .', ': squared\n  dup * ;'), '> 7 squared .\n49 ok\n');
  });
});

test('begins with an empty stack, but leaves the last one for the student to use', async () => {
  await withForth(async (forth) => {
    await run(forth, '1 2 3');
    assert.equal(await forth.typeLine('depth .'), '3 ok\n');
    assert.equal(await run(forth, 'depth .'), '> depth .\n0 ok\n');
  });
});

test('says which line has a mistake, and goes no further', async () => {
  await withForth(async (forth) => {
    await assert.rejects(run(forth, '1 .\nfrob\n2 .'), (problem) => {
      assert.equal(problem.number, 2);
      return true;
    });
    assert.equal(await run(forth, '3 .'), '> 3 .\n3 ok\n');
  });
});

test('says if the mistake is in the words that the step needs', async () => {
  await withForth(async (forth) => {
    await assert.rejects(run(forth, '1 .', 'frob'), (problem) => {
      assert.equal(problem.number, undefined);
      assert.match(problem.message, /words that this step needs/);
      return true;
    });
  });
});

test('begins in base 10, whatever the last code did', async () => {
  await withForth(async (forth) => {
    await run(forth, '16 base !');
    assert.equal(await run(forth, '10 9 + .', ': ten 10 ;'), '> 10 9 + .\n19 ok\n');
  });
});

test('finds the definitions in some code', () => {
  const code = ': square dup * ;\n7 square .\n: cube ( n -- n )\n  dup square * ;\n3 cube .\n';
  assert.equal(definitions(code), ': square dup * ;\n: cube ( n -- n )\n  dup square * ;');
  assert.equal(definitions('1 2 + .'), '');
  assert.equal(definitions('code double\ntos tos tos add,\nend-code\n21 double .'),
    'code double\ntos tos tos add,\nend-code');
  const pins = '25 constant led\nled pin-output\nvariable a variable b\ncreate c 1 , 2 ,';
  assert.equal(definitions(`${pins}\nled pin-high\n0 a !\n' word led when-pin-falls`), pins);
});
