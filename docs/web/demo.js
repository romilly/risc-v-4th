// Reads and plays demos. A demo is a file of Forth, with instructions in some comments:
//
//   \ @say Text          show a caption, or hide it if there is no text
//   \ @pause 2           wait for 2 seconds
//   \ @stop-after 3      press Ctrl-C 3 seconds after typing the next line
//   \ @mistake           the next line is meant to be a mistake
//
// Other comments that begin with \ are left out.

const OK = 'ok\n';
// Forth stops compiling, and empties its stacks.
const ABANDON_DEFINITION = '[ abort';

// Return the steps of a demo. Each has the number of its line, and what to do.
export function readDemo(text) {
  const steps = [];
  let forNextLine = {};        // instructions that change how the next line is typed
  let needsLine = null;        // the problem to report if there is no next line
  text.split(/\r?\n/).forEach((line, index) => {
    const number = index + 1;
    const instruction = line.match(/^\s*\\\s+@(\S*)\s*(.*?)\s*$/);
    if (instruction) {
      const [, name, value] = instruction;
      if (name === 'say') {
        steps.push({ number, say: value });
      } else if (name === 'pause') {
        steps.push({ number, pause: seconds(value, number, line) });
      } else if (name === 'stop-after' || name === 'mistake') {
        if (name === 'mistake') forNextLine.mistake = true;
        else forNextLine.stopAfter = seconds(value, number, line);
        needsLine = problem(number, line, 'This needs a line of Forth after it.');
      } else {
        throw problem(number, line, 'There is no such instruction.');
      }
    } else if (line.trim() && !/^\s*\\(\s|$)/.test(line)) {
      if (/^\s*include\s/i.test(line)) {
        throw problem(number, line, 'A web page cannot include another file.');
      }
      steps.push({ number, type: line, ...forNextLine });
      forNextLine = {};
      needsLine = null;
    }
  });
  if (needsLine) throw needsLine;
  return steps;
}

function seconds(value, number, line) {
  if (!/^\d+(\.\d+)?$/.test(value)) throw problem(number, line, 'This needs a number of seconds.');
  return Number(value);
}

function problem(number, line, message) {
  return Object.assign(new Error(`line ${number}: ${line.trim()}\n${message}`), { number });
}

// Play the steps at Forth. The stage shows them: say(caption), pause(seconds),
// typeSlowly(line) and show(piece), for each piece of an answer as it arrives. If it has
// showWhole(answer), that gets the whole answer to each line that was right. Throw an error,
// with a message, at the first mistake that is not part of the demo. The stage can end the
// demo by throwing an error too.
export async function playDemo(steps, conversation, stage) {
  for (const step of steps) {
    if ('say' in step) stage.say(step.say);
    else if ('pause' in step) await stage.pause(step.pause);
    else await playLine(step, conversation, stage);
  }
  if (await isCompiling(conversation)) {
    await conversation.typeLine(ABANDON_DEFINITION);
    throw new Error('The last definition has no ;');
  }
}

async function playLine({ number, type, stopAfter, mistake = false }, conversation, stage) {
  await stage.typeSlowly(type);
  let timer;
  if (stopAfter !== undefined) {
    timer = setTimeout(() => conversation.stop(), stopAfter * 1000);
  }
  let answer;
  try {
    answer = await conversation.typeLine(type, (text) => stage.show(text));
  } finally {
    clearTimeout(timer);
  }
  if (stopAfter === undefined) {
    // Without ok, this is either a mistake or some text inside a definition.
    const wentWrong = answer !== '' && !answer.endsWith(OK) && !(await isCompiling(conversation));
    if (wentWrong && !mistake) throw problem(number, type, answer.trim());
    if (mistake && !wentWrong) throw problem(number, type, 'There was no mistake here.');
  }
  stage.showWhole?.(answer);
}

// Is a definition unfinished? If not, Forth says ok to an empty line.
async function isCompiling(conversation) {
  return !(await conversation.typeLine('')).endsWith(OK);
}

// Load a file: play it with no pauses, and only write what the file itself shows. Forth's ok
// can arrive in two pieces, so wait for the whole answer before leaving it out. loader.py
// does the same for the forth command.
export async function loadFile(text, conversation, write) {
  await playDemo(readDemo(text), conversation, {
    say() {}, async pause() {}, async typeSlowly() {}, show() {},
    showWhole(answer) {
      const shown = (answer.endsWith(OK) ? answer.slice(0, -OK.length) : answer).replace(/\n$/, '');
      if (shown) write(`${shown}\n`);
    },
  });
}
