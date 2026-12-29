// The block editor, beside the terminal. The page gives it a way to do work with Forth.

import { Blocks, LINES, joinedWords, toLines } from './blocks.js';

const element = (id) => document.getElementById(id);
const [panel, number, text, advice, list] = ['editor', 'block', 'text', 'advice', 'index'].map(element);

// connection is the page's own. work(job, focus) runs a job while nothing else uses Forth.
// enter(line) types a line at Forth, where the user can see it.
export function makeEditor({ connection, work, enter }) {
  let shown = null;             // the number of the block in the editor
  let saved = '';               // its text on the board
  let last = 1;
  let titles = new Map();       // the first line of each block that is not empty

  const isChanged = () => shown !== null && text.value !== saved;
  const blocks = () => new Blocks(connection.conversation);

  function say(message, isProblem = false) {
    advice.textContent = message;
    advice.className = isProblem ? 'problem' : '';
  }

  // Do a job, and show any problem here, next to the text.
  const attempt = (job) => work(async () => {
    try {
      await job();
    } catch (problem) {
      say(problem.message, true);
    }
  }, text);

  function showTitles() {
    const numbers = [...titles.keys()].sort((a, b) => a - b);
    list.replaceChildren(...numbers.map((each) => {
      return new Option(`${String(each).padStart(3)}  ${titles.get(each)}`, each, false, each === shown);
    }));
  }

  // Say what is wrong with the text, if anything, while the user is typing.
  function check() {
    try {
      toLines(text.value);
    } catch (problem) {
      say(problem.message, true);
      return;
    }
    const [joined] = joinedWords(text.value);
    if (joined !== undefined) {
      say(`Line ${joined} is full, so its last word will join the first word of line ${joined + 1}.`, true);
    } else {
      say(isChanged() ? 'Not saved yet.' : '');
    }
  }

  const mayLeave = () => !isChanged()
    || confirm(`The changes to block ${shown} are not saved. Forget them?`);

  async function show(wanted) {
    const block = Math.min(Math.max(Math.trunc(wanted) || 1, 1), last);
    const found = await blocks().read(block);
    shown = block;
    text.value = saved = found;
    number.value = block;
    showTitles();
    check();
  }

  function go(wanted) {
    if (mayLeave()) attempt(() => show(wanted));
    else {
      number.value = shown;
      showTitles();
    }
  }

  async function save() {
    const written = text.value;
    await blocks().write(shown, written);
    saved = written;
    if (written.trim()) titles.set(shown, written.split('\n')[0].trim());
    else titles.delete(shown);
    showTitles();
    say(`Block ${shown} is saved.`);
  }

  // Numbers above 9 depend on the base that the user has chosen.
  async function run() {
    await save();
    await enter(`${shown > 9 ? 'decimal ' : ''}${shown} load`);
  }

  async function open() {
    try {
      last = await blocks().last();
      titles = new Map((await blocks().index()).map((each) => [each.number, each.title]));
    } catch (problem) {
      if (!/\?$/.test(problem.message)) throw problem;
      throw new Error('This board has an older Forth. The editor needs version 0.2.19 or later.');
    }
    number.max = last;
    showTitles();
    if (!isChanged()) await show(shown ?? 1);
  }

  element('edit').addEventListener('click', () => {
    panel.hidden = !panel.hidden;
    if (!panel.hidden) attempt(open);
  });
  element('previous').addEventListener('click', () => go(shown - 1));
  element('next').addEventListener('click', () => go(shown + 1));
  element('save-block').addEventListener('click', () => attempt(save));
  element('run-block').addEventListener('click', () => attempt(run));
  number.addEventListener('change', () => go(Number(number.value)));
  list.addEventListener('change', () => go(Number(list.value)));
  text.addEventListener('input', check);
  text.addEventListener('keydown', (event) => {
    if (!(event.ctrlKey || event.metaKey) || event.key !== 's') return;
    event.preventDefault();
    if (shown !== null) attempt(save);
  });
  addEventListener('beforeunload', (event) => { if (isChanged()) event.preventDefault(); });

  element('line-numbers').textContent = Array.from({ length: LINES }, (_, line) => line).join('\n');

  return {
    // Another board has other blocks, so read them again. Keep any changes, in case the
    // user only unplugged the board.
    connected() { if (!panel.hidden) attempt(open); },
    refresh(isReady) {
      element('edit').disabled = !isReady && panel.hidden;
      for (const id of ['save-block', 'run-block', 'previous', 'next', 'block', 'index']) {
        element(id).disabled = !isReady || shown === null;
      }
      if (shown === last) element('next').disabled = true;
      if (shown === 1) element('previous').disabled = true;
      text.readOnly = !isReady || shown === null;
    },
  };
}
