// Runs the code of one step in a lesson.

import { playDemo, readDemo } from './demo.js';

// Load the words that the step needs, then type the source a line at a time.
// write(text, kind) shows it, where kind is 'typed' or 'answer'. Throw an error at the
// first mistake. Its number says which line of the source it was in.
export async function runCode(conversation, { source, needs = '' }, write) {
  const steps = readDemo(source);
  await conversation.typeLine('abort');          // begin with an empty stack
  await conversation.typeLine('decimal');        // and in base 10
  try {
    await playDemo(readDemo(needs), conversation, stage(() => {}));
  } catch (problem) {
    throw new Error(`There is a mistake in the words that this step needs, ${problem.message}`);
  }
  await playDemo(steps, conversation, stage(write));
}

// What later steps may need. Each must begin a line, and be the last thing on one.
const DEFINITIONS = [
  /: [^]*?\s;/,                          // : name ... ;
  /code [^]*?\send-code/,
  /\S+ constant \S+/,
  /(?:variable|create) .*/,
  /\S+ pin-(?:output|input)/,           // a pin must be set up before it is used
];
const DEFINITION = new RegExp(`^(?:${DEFINITIONS.map(({ source }) => source).join('|')})$`, 'gm');

// Return the definitions in some code, and leave out the rest.
export function definitions(code) { return (code.match(DEFINITION) ?? []).join('\n'); }

// Show the lines and answers at once, with no captions or pauses.
function stage(write) {
  return {
    say() {},
    async pause() {},
    async typeSlowly(line) { write(`> ${line}\n`, 'typed'); },
    show(text) { write(text, 'answer'); },
  };
}
