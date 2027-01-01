import assert from 'node:assert/strict';
import { test } from 'node:test';
import { describe, tooOld } from '../../docs/web/status.js';

const READY = { isConnected: true, isWorking: false, isSlow: false, demo: null, reason: '' };

for (const [name, state, expected] of [
  ['nothing has happened yet', { isConnected: false }, /^Not connected/],
  ['the board was unplugged', { isConnected: false, reason: 'The board was unplugged.' }, /unplugged/],
  ['a demo was chosen before connecting', { isConnected: false, demo: 'a.fs' }, /Connect.*play a\.fs/],
  ['Forth is ready', {}, /^Connected/],
  ['it knows the version', { version: '0.2.15' }, /^Connected.*version of Forth is 0\.2\.15/],
  ['a demo can be played', { demo: 'a.fs' }, /a\.fs is ready to play/],
  ['Forth is busy for a moment', { isWorking: true, demo: 'a.fs' }, /^Waiting for Forth/],
  ['Forth does not answer', { isWorking: true, isSlow: true, demo: 'a.fs' }, /Stop.*load Forth again/],
]) {
  test(`says what to do when ${name}`, () => {
    assert.match(describe({ ...READY, ...state }), expected);
  });
}

for (const [version, oldest, isTooOld] of [
  ['0.2.21', '0.2.24', true],
  ['0.2.24', '0.2.24', false],
  ['0.2.9', '0.2.24', true],            // 9 comes before 24, although '9' comes after '2'
  ['0.10.0', '0.2.24', false],
  ['older than 0.2.15', '0.2.24', true],
  ['', '0.2.24', false],                // nobody knows, so do not complain
  ['0.2.21', '', false],                // the page did not ask
]) {
  test(`version ${version || 'unknown'} is ${isTooOld ? '' : 'not '}too old for ${oldest || 'any page'}`, () => {
    assert.equal(tooOld(version, oldest), isTooOld);
  });
}
