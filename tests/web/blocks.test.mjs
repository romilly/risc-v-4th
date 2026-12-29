import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Blocks, joinedWords, toLines } from '../../docs/web/blocks.js';
import { withForth } from './qemu_link.mjs';

test('writes a block and reads it again', async () => {
  await withForth(async (forth) => {
    const blocks = new Blocks(forth);
    const text = '\\ Squares\n: squared ( n -- n*n )\n  dup * ;\n\n3 squared .';
    await blocks.write(5, text);
    await forth.typeLine('empty-buffers');
    assert.equal(await blocks.read(5), text);
    assert.equal((await forth.typeLine('5 load')).trim(), '9 ok');
    await blocks.write(5, 'shorter');
    assert.equal(await blocks.read(5), 'shorter');
    assert.equal(await blocks.read(6), '');
  });
});

test("does not change the user's number base or stack", async () => {
  await withForth(async (forth) => {
    const blocks = new Blocks(forth);
    await forth.typeLine('hex 1f');
    await blocks.write(12, 'one\n2\n3\n4\n5\n6\n7\n8\n9\n10\n11\n12\nthirteen');
    assert.match(await blocks.read(12), /^one\n[^]*\nthirteen$/);
    assert.deepEqual(await blocks.index(), [{ number: 12, title: 'one' }]);
    assert.equal((await forth.typeLine('. depth .')).trim(), '1F 0 ok');
  });
});

test('lists the blocks that are not empty', async () => {
  await withForth(async (forth) => {
    const blocks = new Blocks(forth);
    assert.deepEqual(await blocks.index(), []);
    await blocks.write(2, '  2 spaces');
    await blocks.write(10, '\nno title');
    assert.deepEqual(await blocks.index(), [{ number: 2, title: '2 spaces' }, { number: 10, title: '' }]);
    assert.equal(await blocks.last(), 32);
  });
});

test('says what is wrong', async () => {
  await withForth(async (forth) => {
    const blocks = new Blocks(forth);
    await assert.rejects(blocks.read(33), /no such block/);
    await assert.rejects(blocks.write(33, 'text'), /no such block/);
    await forth.typeLine('1 block 1024 200 fill update');
    await assert.rejects(blocks.read(1), /Block 1 does not hold text/);
  });
});

test('does not write a block if the text does not fit', () => {
  assert.equal(toLines('a\n\nb  ').length, 16);
  assert.deepEqual(toLines('a\n\nb  ').slice(0, 4), ['a', '', 'b', '']);
  assert.deepEqual(toLines(`${'x\n'.repeat(16)}\n`).at(-1), 'x');
  assert.throws(() => toLines('x\n'.repeat(17)), /more than 16 lines/);
  assert.throws(() => toLines(`short\n${'x'.repeat(65)}`), /Line 1 has 65 characters. There is room for 64/);
  assert.throws(() => toLines('caf\u00e9'), /Line 0 has a character that Forth does not know: \u00e9/);
  assert.throws(() => toLines('a\tb'), /Line 0 has a tab/);
});

test('notices words that join the next line', () => {
  const full = 'x'.repeat(64);
  assert.deepEqual(joinedWords(`${full}\nword\n${full}\n  word\n${full}\n\n`), [0]);
});
