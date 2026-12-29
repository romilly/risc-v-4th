import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Conversation } from '../../docs/web/conversation.js';
import { withForth } from './qemu_link.mjs';

// What the user sees after typing some lines, which are on the screen already.
async function shownAfter(...lines) {
  let shown = '';
  await withForth(async (conversation) => {
    for (const line of lines) await conversation.typeLine(line, (text) => { shown += text; });
  });
  return shown;
}

test('shows an answer without the line that was typed', async () => {
  assert.equal(await shownAfter('1 2 + .'), '3 ok\n');
});

test('shows nothing for an unfinished definition', async () => {
  assert.equal(await shownAfter(': seven', '7', ';', 'seven .'), 'ok\n7 ok\n');
});

test('waits for a slow program', async () => {
  assert.equal(await shownAfter(': slow 1 . cr 200 ms 2 . ;', 'slow', '3 .'), 'ok\n1 \n2 ok\n3 ok\n');
});

test('stops a program', async () => {
  await withForth(async (conversation) => {
    await conversation.typeLine(': forever begin 0 until ;');
    const answer = conversation.typeLine('forever');
    setTimeout(() => conversation.stop(), 200);
    assert.match(await answer, /stopped/);
    assert.equal(await conversation.typeLine('7 .'), '7 ok\n');
  });
});

test('passes keys to a program', async () => {
  await withForth(async (conversation) => {
    const answer = conversation.typeLine('key .');
    setTimeout(() => conversation.sendKeys('A'), 200);
    assert.equal(await answer, '65 ok\n');
  });
});

test('refuses a line that is too long for Forth', async () => {
  await withForth(async (conversation) => {
    await assert.rejects(conversation.typeLine('1'.repeat(257)), /longer than 256/);
  });
});

test('shows what Forth says when nobody has typed a line', () => {
  const link = {};
  const conversation = new Conversation(link);
  let heard = '';
  conversation.onStray = (text) => { heard += text; };
  link.onData(new TextEncoder().encode('risc-v-4th 0.2.12\r\n\x11'));
  assert.equal(heard, 'risc-v-4th 0.2.12\n');
});

test('gives up waiting if the board is unplugged', async () => {
  const conversation = new Conversation({ send: async () => {} });
  const answer = conversation.typeLine('1 .');
  conversation.end('The board was unplugged.');
  await assert.rejects(answer, /unplugged/);
});
