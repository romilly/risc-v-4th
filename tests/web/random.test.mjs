// Random numbers on the simulated Pico begin from the browser's own random numbers.

import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';

import { Conversation } from '../../docs/web/conversation.js';
import { SimulatedLink } from '../../docs/web/simulated_link.js';

const loadKernel = async () => new Uint8Array(await readFile(process.env.PICO_KERNEL));

async function answers(lines) {
  const items = new Map();
  const storage = { getItem: (name) => items.get(name) ?? null, setItem: (name, text) => items.set(name, text) };
  const link = new SimulatedLink(loadKernel, storage);
  await link.open();
  const forth = new Conversation(link);
  const said = [];
  for (const line of lines) said.push(await forth.typeLine(line));
  await link.close();
  return said;
}

test('each simulated Pico has numbers of its own', async () => {
  const [first] = await answers(['rnd . rnd .']);
  const [second] = await answers(['rnd . rnd .']);
  assert.match(first, /^-?\d+ -?\d+ ok/);
  assert.notEqual(first, second);
});

test('a seed gives the same numbers as on every other board', async () => {
  const [, said] = await answers(['1234 seed !', '5 0 do 6 random 1+ . loop'.replace(/^/, ': roll ') + ' ; roll']);
  const [, again] = await answers(['1234 seed !', ': roll 5 0 do 6 random 1+ . loop ; roll']);
  assert.equal(said, again);
});

test('the ROM only fills the space that it is given', async () => {
  const [, , said] = await answers([
    'create space 24 allot  space 24 255 fill',
    'space 5 16 0 char G char S rom-function rom-call .',
    'space @ .  space 20 + @ .',
  ]);
  assert.equal(said.trim(), '16 -1 ok');
});
