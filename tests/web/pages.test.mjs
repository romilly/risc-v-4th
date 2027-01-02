// Checks the pages whose examples can be run. Each example runs on a simulated Pico, and the
// text after it must say what Forth answers.

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Connection } from '../../docs/web/connection.js';
import { definitions, runCode } from '../../docs/web/lesson.js';
import { SimulatedLink, simulatedSerial } from '../../docs/web/simulated_link.js';

const loadKernel = async () => new Uint8Array(readFileSync(process.env.PICO_KERNEL));

const PAGES = ['two-minute-tutorial', 'five-minute-tutorial', 'machine-code', 'blink', 'button', 'pins', 'timer', 'random', 'plot',
  'look-around', 'assembly-language', 'watch-forth'];
const ANIMATED = ['watch-forth'];

// Return the code of each example, and the text from there to the next one.
function examples(page) {
  const [, ...parts] = page.split('```forth\n');
  return parts.map((part) => {
    const end = part.indexOf('\n```');
    return { code: part.slice(0, end), text: part.slice(end + 4) };
  });
}

// Addresses change whenever the kernel does, and a game's times whenever it is played. Spaces
// at the end of a line do not show.
function tidy(text) {
  return text.replace(/\b20[0-9A-F]{6}\b/g, 'ADDRESS')
    .replace(/\b\d+ milliseconds/g, 'SOME milliseconds').replace(/ +$/gm, '').trim();
}

// A page need only show the beginning of a long answer, and then three dots.
const LONG = 50;
function shorten(answer) {
  const lines = answer.split('\n');
  return lines.length > LONG ? [...lines.slice(0, 5), '...'].join('\n') : answer;
}

// Run some code, and return what Forth says after each line, except for "ok".
async function answers(conversation, code, needs) {
  const shown = [];
  try {
    await runCode(conversation, { source: code, needs }, (text, kind) => {
      if (kind === 'typed') shown.push('');
      else shown[shown.length - 1] += text;
    });
  } catch (problem) {
    if (!problem.number) throw problem;        // the reader sees the mistake as an answer
  }
  return shown.map(tidy).map(shorten).filter((answer) => answer !== '' && answer !== 'ok');
}

for (const name of PAGES) {
  const page = readFileSync(new URL(`../../docs/${name}.md`, import.meta.url), 'utf8');

  test(`${name} says what Forth answers`, async () => {
    const script = ANIMATED.includes(name) ? 'animated' : 'runnable';
    assert(page.trimEnd().endsWith(`<script type="module" src="web/${script}.js"></script>`));
    const link = new SimulatedLink(loadKernel);
    const connection = new Connection(simulatedSerial, { makeLink: () => link });
    const conversation = await connection.connect();
    // Some examples wait for the reader to press the button.
    const presses = setInterval(() => { if (link.pins.hasButton) link.press(true); }, 100);
    try {
      const needs = [];
      for (const { code, text } of examples(page)) {
        for (const answer of await answers(conversation, code, needs.join('\n'))) {
          const isThere = [`\`${answer}\``, `\`\`\`text\n${answer}\n\`\`\``]
            .some((shown) => tidy(text).includes(shown));
          assert(isThere, `After this:\n${code}\nthe page needs:\n${answer}`);
        }
        needs.push(definitions(code));
      }
    } finally {
      clearInterval(presses);
      await connection.disconnect();
    }
  });
}

// A browser often pauses the simulated Pico. Here, BUSY takes 3 milliseconds out of every 4 instead.
test('the game in the five minute tutorial measures real time', async () => {
  const page = readFileSync(new URL('../../docs/five-minute-tutorial.md', import.meta.url), 'utf8');
  const needs = examples(page).map(({ code }) => definitions(code)).join('\n');
  const link = new SimulatedLink(loadKernel);
  const connection = new Connection(simulatedSerial, { makeLink: () => link });
  const conversation = await connection.connect();
  const source = `: busy timer begin dup timer swap - 3 ticks-per-millisecond * > until drop ;
' busy 4 every
time-press timer-off .`;
  let start;
  let taken;
  let shown = '';
  try {
    await runCode(conversation, { source, needs }, (text, kind) => {
      if (kind === 'typed' && text.startsWith('> time-press')) {
        start = performance.now();
        setTimeout(() => { taken = performance.now() - start; link.press(true); }, 400);
      } else if (start) shown += text;
    });
  } finally {
    await connection.disconnect();
  }
  const measured = parseInt(shown, 10);
  assert(Math.abs(measured - taken) < 60, `${measured} milliseconds, not ${taken}`);
});
