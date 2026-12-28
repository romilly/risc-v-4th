// The web page: a prompt for a Forth on a board, which can also load files and play demos.

import { Conversation } from './conversation.js';
import { playDemo, readDemo } from './demo.js';
import { Recorder } from './recorder.js';
import { SerialLink } from './serial_link.js';
import { describe } from './status.js';

const TYPING_DELAY = 60;        // milliseconds for each character in a demo
const READING_TIME = 0.8;       // seconds after each line of a demo
const SLOW = 3000;              // milliseconds before the page says that Forth is slow
const ENDED_BY_USER = 'The demo was stopped.';

const element = (id) => document.getElementById(id);
const [screen, terminal, input, caption] =
  ['screen', 'terminal', 'line', 'caption'].map(element);

let link = null;
let conversation = null;
let demo = null;                // the demo that the user chose: { name, steps }
let isWorking = false;          // a line, a file or a demo has not finished
let isSlow = false;             // ...and it has taken a long time
let reason = '';                // why the page is not connected
let endDemo = null;             // while a demo is playing, call this to end it
const history = [];
let place = 0;                  // where the user is in the history

// --- What the user sees

function write(text, kind = 'answer') {
  const span = document.createElement('span');
  span.className = kind;
  span.textContent = text;
  screen.append(span);
  terminal.scrollTop = terminal.scrollHeight;
}

function writeProblem(problem) { write(`${problem.message}\n`, 'problem'); }

function refresh() {
  const isConnected = conversation !== null;
  element('connect').textContent = isConnected ? 'Disconnect' : 'Connect';
  element('connect').disabled = isWorking && !isConnected;
  element('stop').disabled = !isConnected;
  element('load').disabled = !isConnected || isWorking;
  element('play').disabled = !isConnected || isWorking || !demo;
  element('play').textContent = demo ? `Play ${demo.name}` : 'Play';
  input.disabled = !isConnected;
  element('status').textContent = describe({
    isConnected, isWorking, isSlow, demo: demo?.name, reason,
  });
}

// Do something that keeps Forth busy, and show any problem.
async function work(job) {
  if (isWorking) return;
  isWorking = true;
  refresh();
  const timer = setTimeout(() => { isSlow = true; refresh(); }, SLOW);
  try {
    await job();
  } catch (problem) {
    writeProblem(problem);
  } finally {
    clearTimeout(timer);
    isWorking = isSlow = false;
    refresh();
    input.focus();
  }
}

// --- Connecting

async function connect() {
  if (!navigator.serial) {
    forget('This browser cannot use serial ports. Try Chrome or Edge, or a recent Firefox.');
    return;
  }
  let port;
  try {
    port = await navigator.serial.requestPort();
  } catch {
    return;                     // the user closed the list without choosing
  }
  const newLink = new SerialLink(port);
  try {
    await newLink.open();
  } catch (problem) {
    forget(`The port did not open. Is another program, such as tio, using it? ${problem.message}`);
    return;
  }
  link = newLink;
  conversation = new Conversation(link);
  conversation.onStray = (text) => write(text);
  link.onLost = () => {
    forget('The board was unplugged.');
  };
  // Forth answers an empty line if it is ready.
  await work(() => conversation.typeLine(''));
}

function forget(why) {
  reason = why;
  endDemo?.();
  const ended = conversation;
  link = conversation = null;
  ended?.end(why);
  refresh();
}

async function disconnect() {
  const oldLink = link;
  forget('Disconnected.');
  await oldLink.close();
}

// --- Typing

async function enter(line) {
  write(`> ${line}\n`, 'typed');
  if (line.trim() && history.at(-1) !== line) history.push(line);
  place = history.length;
  if (/^\s*bye\s*$/i.test(line)) {
    // Forth would stop until the board is reset.
    write('Click Disconnect when you have finished.\n');
    return;
  }
  if (/^\s*include\s/i.test(line)) throw new Error('Click "Load a file" instead.');
  await conversation.typeLine(line, (text) => write(text));
}

function showHistory(step) {
  place = Math.min(Math.max(place + step, 0), history.length);
  input.value = history[place] ?? '';
}

element('prompt').addEventListener('submit', (event) => {
  event.preventDefault();
  if (isWorking) return;
  const line = input.value;
  input.value = '';
  work(() => enter(line));
});

input.addEventListener('keydown', (event) => {
  const nothingIsSelected = input.selectionStart === input.selectionEnd;
  if (event.ctrlKey && event.key === 'c' && nothingIsSelected) {
    event.preventDefault();
    input.value = '';
    if (conversation?.isBusy) conversation.stop();
  } else if (event.ctrlKey || event.altKey || event.metaKey) {
    return;
  } else if (isWorking) {
    // The keys go to the program that is running, for words such as KEY.
    event.preventDefault();
    if (!conversation?.isBusy || endDemo) return;
    if (event.key.length === 1) conversation.sendKeys(event.key);
    else if (event.key === 'Enter') conversation.sendKeys('\r');
  } else if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
    event.preventDefault();
    showHistory(event.key === 'ArrowUp' ? -1 : 1);
  }
});

// Run all but the last of several pasted lines, and leave that one to be edited.
input.addEventListener('paste', (event) => {
  const text = event.clipboardData.getData('text');
  if (isWorking || !/[\r\n]/.test(text)) return;
  event.preventDefault();
  const before = input.value.slice(0, input.selectionStart);
  const after = input.value.slice(input.selectionEnd);
  const lines = `${before}${text}${after}`.split(/\r?\n/);
  const last = lines.pop();
  input.value = '';
  work(async () => {
    for (const line of lines) await enter(line);
    input.value = last;
  });
});

// --- Files and demos

function whenChosen(id, use) {
  element(id).addEventListener('change', async ({ target }) => {
    const [file] = target.files;
    if (!file) return;
    const text = await file.text();
    target.value = '';          // so that the same file can be chosen again
    use(file.name, text);
  });
}

const quickly = { say() {}, async pause() {}, async typeSlowly() {}, show: (text) => {
  if (text.trim() !== 'ok') write(text);
} };

whenChosen('load-file', (name, text) => work(async () => {
  const steps = readDemo(text);
  await playDemo(steps, conversation, quickly);
  write(`${name} loaded\n`);
}));

whenChosen('demo-file', (name, text) => {
  try {
    demo = { name, steps: readDemo(text) };
  } catch (problem) {
    demo = null;
    writeProblem(new Error(`${name}, ${problem.message}`));
  }
  refresh();
});

async function play() {
  const recorder = element('record').checked ? new Recorder() : null;
  // Ask first, because a browser only allows this just after a click.
  if (recorder) await recorder.askPermission();
  const ended = new Promise((_, reject) => {
    endDemo = () => reject(new Error(ENDED_BY_USER));
  });
  ended.catch(() => {});        // it may end when nothing is waiting for it
  const pace = 1 / Number(element('speed').value);
  const wait = (seconds) => Promise.race([
    ended, new Promise((resolve) => { setTimeout(resolve, seconds * 1000 * pace); }),
  ]);
  const stage = {
    say(text) {
      caption.textContent = text;
      caption.hidden = !text;
      terminal.scrollTop = terminal.scrollHeight;
    },
    pause: wait,
    async typeSlowly(line) {
      await wait(READING_TIME);
      for (const character of line) {
        input.value += character;
        await wait(TYPING_DELAY / 1000);
      }
      await wait(0.3);
      input.value = '';
      write(`> ${line}\n`, 'typed');
    },
    show: (text) => write(text),
  };
  screen.replaceChildren();
  input.value = '';
  document.body.classList.add('playing');
  if (recorder) await recorder.start();
  try {
    await playDemo(demo.steps, conversation, stage);
    await wait(READING_TIME);
  } finally {
    endDemo = null;
    input.value = '';
    if (recorder) download(await recorder.stop(), demo.name.replace(/\.\w+$/, '') + '.webm');
    document.body.classList.remove('playing');
    stage.say('');
  }
}

function download(contents, name) {
  const address = URL.createObjectURL(contents);
  const anchor = document.createElement('a');
  anchor.href = address;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(address), 10_000);
}

// Esc ends a demo. It stops the program that is running too.
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape' || !endDemo) return;
  endDemo();
  if (conversation?.isBusy) conversation.stop();
});

// --- The controls

element('connect').addEventListener('click', () => (conversation ? disconnect() : connect()));
element('stop').addEventListener('click', () => conversation.stop());
element('load').addEventListener('click', () => element('load-file').click());
element('choose').addEventListener('click', () => element('demo-file').click());
element('play').addEventListener('click', () => work(play));
element('clear').addEventListener('click', () => screen.replaceChildren());
element('save').addEventListener('click', () => {
  download(new Blob([screen.textContent], { type: 'text/plain' }), 'forth.txt');
});
element('size').addEventListener('input', ({ target }) => {
  document.documentElement.style.setProperty('--size', `${target.value}px`);
});
terminal.addEventListener('click', () => {
  if (getSelection().isCollapsed) input.focus();
});
refresh();
