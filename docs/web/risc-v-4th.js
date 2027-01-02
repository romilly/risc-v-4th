// <risc-v-4th>: some Forth to edit and run, with a prompt, for lessons. It runs on a
// simulated Pico in the page, or on the reader's own.
//
//   <script type="module" src="risc-v-4th.js"></script>
//   <risc-v-4th needs=": squared dup * ;">
//     7 squared .
//   </risc-v-4th>
//
// If the code prints lines of numbers with commas between them, it draws a chart of them.
//
// The text inside is the code to begin with. In HTML, write < as &lt; and & as &amp;.
//
//   element.value         get or set the code
//   element.needs         words to load before the code runs, also set by the attribute
//   element.boards        the boards that it can use, from boards.js. Elements on a page
//                         share them, unless you set this before you add the element
//   element.run()         run the code, connecting first if necessary
//   element.stop()        stop the program that is running
//   'done' event          after each run. event.detail.problem is the mistake, or null

import { usualBoards } from './boards.js';
import { button, make, tidy } from './dom.js';
import { Plot, PLOT_STYLES } from './forth-plot.js';
import { runCode } from './lesson.js';
import { addText } from './screen.js';
import { prepare } from './simulated_link.js';
import { tooOld } from './status.js';

const STYLES = `
risc-v-4th { display: block; margin: 1rem 0; font: 1rem/1.45 ui-monospace, "DejaVu Sans Mono", Menlo, Consolas, monospace; }
risc-v-4th textarea, risc-v-4th .forth-terminal { box-sizing: border-box; width: 100%; padding: 0.7rem 0.9rem; border: 1px solid #b9c1c7; border-radius: 6px; font: inherit; }
risc-v-4th textarea { display: block; color: #1a2229; background: #fff; resize: vertical; }
risc-v-4th .forth-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin: 0.5rem 0; font-family: system-ui, sans-serif; }
risc-v-4th .forth-state { margin-left: auto; }
risc-v-4th button { padding: 0.3rem 0.8rem; font: inherit; color: #1a2229; background: #f3f5f6; border: 1px solid #b9c1c7; border-radius: 6px; cursor: pointer; }
risc-v-4th button[name=run] { color: #fff; background: #1f5f8b; border-color: #1f5f8b; }
risc-v-4th .forth-old { margin: 0.5rem 0; padding: 0.4rem 0.8rem; color: #1a2229; background: #ffe9b8; border-radius: 6px; font-family: system-ui, sans-serif; }
risc-v-4th .forth-led { display: inline-flex; align-items: center; gap: 0.4rem; }
risc-v-4th .forth-led::before { content: ""; width: 0.9rem; height: 0.9rem; border: 1px solid #6c777f; border-radius: 50%; background: #dfe4e7; }
risc-v-4th .forth-led.on::before { border-color: #2f8f3a; background: #4be35a; box-shadow: 0 0 0.6rem #4be35a; }
risc-v-4th button[name=press] { touch-action: none; user-select: none; -webkit-user-select: none; }
risc-v-4th button[name=press]:active { background: #cfd6da; }
risc-v-4th [hidden] { display: none; }
risc-v-4th button:disabled { opacity: 0.5; cursor: default; }
risc-v-4th .forth-terminal { max-height: 24rem; overflow-y: auto; color: #e4e9ec; background: #12181f; border-color: #12181f; }
risc-v-4th .forth-screen { white-space: pre-wrap; overflow-wrap: anywhere; }
risc-v-4th .forth-typed, risc-v-4th form { color: #ffc46b; }
risc-v-4th .forth-problem { color: #ff9384; }
risc-v-4th form { display: flex; gap: 1ch; margin: 0; }
risc-v-4th input { flex: 1; min-width: 0; padding: 0; font: inherit; color: inherit; background: none; border: 0; outline: 0; }
risc-v-4th input::placeholder { color: #ffc46b; opacity: 1; }
risc-v-4th .forth-terminal:focus-within { outline: 2px solid #ffc46b; outline-offset: 2px; }
${PLOT_STYLES}`;

const HOW_TO_LOAD = 'https://romilly.github.io/risc-v-4th/load-the-board';

const STARTING = 'Starting the simulated Pico...';

const STATES = { connected: 'connected', connecting: 'connecting...', disconnected: 'not connected' };

let shared = null;              // the boards for elements that are not given any

// Put the styles first, so that the page's own can change them.
function addStyles() {
  if (document.querySelector('style[data-risc-v-4th]')) return;
  const style = make('style', '', STYLES);
  style.setAttribute('data-risc-v-4th', '');
  document.head.prepend(style);
}

function describe(problem) {
  // This is the browser's name for closing its list of ports without choosing one.
  if (problem.name === 'NotFoundError') return 'No port was chosen.';
  // Forth's own message is on the screen already, so only say where the mistake is.
  if (problem.number) return `Stopped at ${problem.message.split('\n')[0]}`;
  return problem.message;
}

class ForthElement extends HTMLElement {
  // The browser calls this when the element is added to a page.
  connectedCallback() {
    if (this.editor) return;    // it was only moved
    addStyles();
    this.boards ??= shared ??= usualBoards();
    prepare().catch(() => {});  // if this fails, say so when someone uses it
    this.isRunning = false;
    this.start = tidy(this.textContent);
    this.build();
    this.boards.onChange(() => this.refresh());
    this.refresh();
  }

  build() {
    this.editor = make('textarea');
    this.editor.value = this.start;
    this.editor.rows = this.start.split('\n').length + 1;
    this.editor.spellcheck = false;
    this.editor.setAttribute('aria-label', 'Forth to run');

    this.buttons = {
      run: button('run', 'Run'), stop: button('stop', 'Stop'), reset: button('reset', 'Start again'),
      board: button('board', ''), press: button('press', 'Hold down: button on pin 15'),
    };
    this.led = make('span', 'forth-led', 'LED');
    this.state = make('span', 'forth-state');
    this.state.setAttribute('role', 'status');
    const bar = make('div', 'forth-bar');
    const { run, stop, reset, board, press } = this.buttons;
    bar.append(run, stop, reset, press, this.led, this.state, board);

    this.old = make('div', 'forth-old');
    this.old.setAttribute('role', 'status');

    this.screen = make('div', 'forth-screen');
    this.screen.setAttribute('role', 'log');
    this.input = make('input');
    this.input.spellcheck = false;
    this.input.autocapitalize = 'off';
    this.input.autocomplete = 'off';
    this.input.setAttribute('aria-label', 'A line of Forth');
    this.prompt = make('form');
    this.prompt.append('>', this.input);
    this.terminal = make('div', 'forth-terminal');
    this.terminal.append(this.screen, this.prompt);
    this.plot = new Plot();
    this.replaceChildren(this.editor, bar, this.old, this.terminal, this.plot.node);

    run.addEventListener('click', () => this.run());
    stop.addEventListener('click', () => this.stop());
    reset.addEventListener('click', () => {
      this.editor.value = this.start;
      this.screen.replaceChildren();
      this.plot.clear();
    });
    board.addEventListener('click', () => this.changeBoard());
    this.connectPress(press);
    this.prompt.addEventListener('submit', (event) => {
      event.preventDefault();
      this.enter();
    });
    this.input.addEventListener('keydown', (event) => {
      if (event.ctrlKey && event.key === 'c' && this.isRunning) this.stop();
    });
  }

  // Press the simulated button for as long as the real one on the page is held down.
  connectPress(button) {
    let isDown = false;
    const press = (isPressed) => {
      if (isPressed === isDown) return;
      isDown = isPressed;
      this.connection.link?.press?.(isPressed);
    };
    button.addEventListener('pointerdown', (event) => {
      button.setPointerCapture(event.pointerId);        // notice the release anywhere
      press(true);
    });
    button.addEventListener('contextmenu', (event) => event.preventDefault());
    button.addEventListener('keydown', (event) => { if (event.key === ' ') press(true); });
    button.addEventListener('keyup', () => press(false));
    for (const name of ['pointerup', 'pointercancel', 'blur']) {
      button.addEventListener(name, () => press(false));
    }
  }

  get connection() { return this.boards.connection; }

  get value() { return this.editor ? this.editor.value : tidy(this.textContent); }

  set value(code) {
    if (this.editor) this.editor.value = code;
    else this.textContent = code;
  }

  get needs() { return this.getAttribute('needs') ?? ''; }

  set needs(code) { this.setAttribute('needs', code); }

  // The oldest version of Forth that the page can use, such as 0.2.24.
  get oldest() { return this.getAttribute('oldest') ?? ''; }

  set oldest(version) { this.setAttribute('oldest', version); }

  async run() {
    this.screen.replaceChildren();
    this.plot.clear();
    const problem = await this.work(async () => {
      const conversation = await this.connection.connect();
      await runCode(conversation, { source: this.value, needs: this.needs },
        (text, kind) => this.write(text, kind));
    });
    if (problem === undefined) return;          // it was busy
    if (problem?.number) this.select(problem.number);
    this.dispatchEvent(new CustomEvent('done', { bubbles: true, detail: { problem } }));
  }

  // Run the line that was typed at the prompt.
  async enter() {
    if (this.isRunning) return;
    const line = this.input.value;
    this.input.value = '';
    await this.work(async () => {
      const conversation = await this.connection.connect();
      this.write(`> ${line}\n`, 'typed');
      this.plot.begin();
      if (/^\s*bye\s*$/i.test(line)) throw new Error('That would stop Forth until you load it again.');
      await conversation.typeLine(line, (text) => this.write(text));
    });
    this.input.focus();
  }

  // Use the other board. If it is the reader's own, connect to it at once, because the
  // browser only lets a page ask for a port just after a click.
  async changeBoard() {
    if (this.boards.name === 'own') {
      await this.work(() => this.boards.choose('simulated'));
      return;
    }
    const problem = await this.work(async () => {
      await this.boards.choose('own');
      await this.connection.connect({ ask: true });
      this.write('Now you are using your own Pico.\n');
    });
    if (problem) await this.boards.choose('simulated');
  }

  async stop() { await this.connection.conversation?.stop(); }

  // Do a job that uses Forth. Return the problem, or null if there was none.
  async work(job) {
    if (this.isRunning) return undefined;
    this.isRunning = true;
    this.refresh();
    try {
      await job();
      return null;
    } catch (problem) {
      this.write(`${describe(problem)}\n`, 'problem');
      return problem;
    } finally {
      this.isRunning = false;
      this.refresh();
    }
  }

  write(text, kind = 'answer') {
    addText(this.screen, text, (part) => make('span', `forth-${kind}`, part));
    this.terminal.scrollTop = this.terminal.scrollHeight;
    if (kind === 'answer') this.plot.add(text);
  }

  // Select a line of the code, to show where a mistake is.
  select(number) {
    const lines = this.editor.value.split('\n');
    const from = lines.slice(0, number - 1).join('\n').length + (number > 1 ? 1 : 0);
    this.editor.focus();
    this.editor.setSelectionRange(from, from + lines[number - 1].length);
  }

  // If the reader's own Pico has an older Forth than the page needs, say so. Otherwise a
  // word that is missing would look like a mistake in the page.
  showIfOld(isConnected) {
    const { version } = this.connection;
    this.old.hidden = !(isConnected && tooOld(version, this.oldest));
    if (this.old.hidden) return;
    const link = make('a', '', 'load the latest Forth');
    link.href = HOW_TO_LOAD;
    link.target = '_blank';
    this.old.replaceChildren(
      `Your Pico's Forth is version ${version}, and this page needs ${this.oldest} or later. Some words may be missing. To put that right, `, link, '.');
  }

  refresh() {
    const { state, digits } = this.connection;
    const isOwn = this.boards.name === 'own';
    const { run, stop, board } = this.buttons;
    run.disabled = this.isRunning;
    stop.disabled = !this.isRunning || state !== 'connected';
    board.disabled = this.isRunning;
    board.hidden = !this.boards.connections.own.serial;    // this browser has no serial ports
    board.textContent = isOwn ? 'Use the simulated Pico' : 'Use my own Pico';
    // Only a simulated Pico has pins that the page can see.
    const pins = this.connection.link?.pins;
    this.led.hidden = (pins?.led ?? null) === null;
    this.led.classList.toggle('on', pins?.led === true);
    this.led.title = pins?.led ? 'The LED is on' : 'The LED is off';
    this.buttons.press.hidden = !pins?.hasButton;
    this.showIfOld(isOwn && state === 'connected');
    // The digits are also in the board's USB name, so they say which of two boards this is.
    const name = state === 'connected' && digits ? `Your Pico ${digits}` : 'Your Pico';
    this.state.textContent = isOwn ? `${name}: ${STATES[state]}` : 'Simulated Pico';
    // This takes a moment, or longer if the download is slow. Say so where the reader is looking.
    this.input.placeholder = !isOwn && state === 'connecting' ? STARTING : '';
  }
}

customElements.define('risc-v-4th', ForthElement);
