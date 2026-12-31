import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Player } from '../../docs/web/player.js';

const pause = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

// Something with this many steps. step() returns whether there are more.
function counter(length) {
  const steps = { done: 0, step: async () => { steps.done += 1; return steps.done < length; } };
  return steps;
}

test('plays every step, and then stops', async () => {
  const steps = counter(4);
  const player = new Player(steps.step, 1);
  const playing = player.play();
  assert(player.isPlaying);
  await playing;
  assert.deepEqual([steps.done, player.isPlaying], [4, false]);
});

test('waits between steps', async () => {
  const steps = counter(3);
  const start = performance.now();
  await new Player(steps.step, 40).play();
  assert(performance.now() - start >= 75);     // two waits, and timers can be a little early
});

test('a pause ends the wait, and the steps can go on afterwards', async () => {
  const steps = counter(3);
  const player = new Player(steps.step, 60_000);
  const playing = player.play();
  await pause(5);
  player.pause();
  await playing;
  assert.deepEqual([steps.done, player.isPlaying], [1, false]);
  player.delay = 1;
  await player.play();
  assert.equal(steps.done, 3);
});

test('a new speed works at once', async () => {
  const steps = counter(3);
  const player = new Player(steps.step, 60_000);
  const playing = player.play();
  await pause(5);
  player.delay = 1;
  await playing;
  assert.equal(steps.done, 3);
});

test('a pause and then play, during a step, does not play twice', async () => {
  let running = 0;
  let most = 0;
  let done = 0;
  const step = async () => {
    running += 1;
    most = Math.max(most, running);
    await pause(10);
    running -= 1;
    done += 1;
    return done < 4;
  };
  const player = new Player(step, 1);
  const first = player.play();
  player.pause();
  await Promise.all([first, player.play()]);
  assert.deepEqual([most, done, player.isPlaying], [1, 4, false]);
});
