import assert from 'node:assert/strict';
import { test } from 'node:test';
import { runCode } from '../../docs/web/lesson.js';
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
