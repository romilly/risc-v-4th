// <forth-animator>: watch some Forth run, one word at a time. It runs on a simulated Pico.
//
//   <script type="module" src="forth-animator.js"></script>
//   <forth-animator needs=": double dup + ;">
//     : quad double double ;
//     4 quad .
//   </forth-animator>
//
// If the code uses pin 25 or pin 15, there is an LED or a button to press.
//
// It shows the last line running. The lines before it are loaded first. In HTML, write <
// as &lt; and & as &amp;.
//
//   element.value         get or set the code
//   element.needs         words to load before the code, also set by the attribute
//   element.step()        run the next word, or begin
//   element.play()        run one word after another, from the beginning if it has finished
//   element.pause()
//   element.reset()       go back to the beginning

import { Animation } from './animation.js';
import { button, make, tidy } from './dom.js';
import { Player } from './player.js';
import { prepare } from './simulated_link.js';

const STYLES = `
forth-animator { display: block; margin: 1rem 0; padding: 0.9rem; color: #1a2229; background: #f3f5f6; border: 1px solid #b9c1c7; border-radius: 6px; font: 1rem/1.45 system-ui, sans-serif; }
forth-animator textarea, forth-animator .animator-code { font: 1rem/1.45 ui-monospace, "DejaVu Sans Mono", Menlo, Consolas, monospace; }
forth-animator textarea { display: block; box-sizing: border-box; width: 100%; padding: 0.6rem 0.8rem; color: #1a2229; background: #fff; border: 1px solid #b9c1c7; border-radius: 6px; resize: vertical; }
forth-animator .animator-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin: 0.7rem 0; }
forth-animator button { padding: 0.3rem 0.8rem; font: inherit; color: #1a2229; background: #fff; border: 1px solid #b9c1c7; border-radius: 6px; cursor: pointer; }
forth-animator button[name=step] { color: #fff; background: #1f5f8b; border-color: #1f5f8b; }
forth-animator button:disabled { opacity: 0.5; cursor: default; }
forth-animator label { display: inline-flex; align-items: center; gap: 0.4rem; }
forth-animator input[type=range] { width: 7rem; margin: 0; }
forth-animator .animator-led { display: inline-flex; align-items: center; gap: 0.4rem; }
forth-animator .animator-led::before { content: ""; width: 0.9rem; height: 0.9rem; border: 1px solid #6c777f; border-radius: 50%; background: #dfe4e7; }
forth-animator .animator-led.on::before { border-color: #2f8f3a; background: #4be35a; box-shadow: 0 0 0.6rem #4be35a; }
forth-animator [hidden] { display: none; }
forth-animator button[aria-pressed=true] { background: #ffd88f; }
forth-animator .animator-state { flex-basis: 100%; min-height: 1.45em; }
forth-animator .animator-problem { color: #a3281b; white-space: pre-wrap; }
forth-animator .animator-view { display: grid; grid-template-columns: minmax(12rem, 1fr) minmax(7rem, 9rem) minmax(9rem, 13rem); gap: 0.9rem; align-items: start; }
forth-animator .animator-title { margin: 0 0 0.3rem; font-size: 0.85rem; font-weight: 600; color: #46525b; }
forth-animator .animator-typed { margin-bottom: 0.9rem; white-space: pre-wrap; }
forth-animator .animator-definitions { display: flex; flex-wrap: wrap; gap: 0.9rem; }
forth-animator .animator-box { padding: 0.4rem; background: #fff; border: 1px solid #b9c1c7; border-radius: 6px; }
forth-animator .animator-definition { display: grid; grid-template-columns: minmax(8rem, auto); grid-auto-columns: 1rem; grid-auto-rows: 1.7em; }
forth-animator .animator-definition .animator-item { grid-column: 1; padding: 0.1rem 0.5rem 0.1rem 1.6rem; white-space: pre; border-radius: 4px; }
forth-animator .animator-arrow { position: relative; margin: 1.05em 0 1.05em 0.2rem; color: #8a959d; border: 2px solid currentColor; border-left: 0; border-radius: 0 6px 6px 0; }
forth-animator .animator-arrow.animator-up { margin-top: 0.65em; margin-bottom: 0.65em; }
forth-animator .animator-arrow::before { content: ""; position: absolute; left: -0.2rem; bottom: -6px; border: 5px solid transparent; border-right-color: currentColor; border-left-width: 0; }
forth-animator .animator-arrow.animator-up::before { top: -6px; bottom: auto; }
forth-animator .animator-arrow.animator-jump { z-index: 1; color: #b3541e; border-width: 3px; }
forth-animator .animator-item.animator-target { box-shadow: inset 0 0 0 2px #b3541e; }
forth-animator .animator-now { color: #1a2229; background: #ffd88f; border-radius: 4px; }
forth-animator .animator-item.animator-now::before { content: "\\25B6"; float: left; margin-left: -1.2rem; font-size: 0.8em; line-height: 1.8; }
forth-animator .animator-inside { text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 4px; }
forth-animator .animator-stack { display: flex; flex-direction: column; justify-content: flex-end; min-height: 9.5rem; gap: 0.25rem; }
forth-animator .animator-stack .animator-item { padding: 0.15rem 0.5rem; text-align: center; overflow-wrap: anywhere; background: #dcebf5; border: 1px solid #8fb4cd; border-radius: 4px; }
forth-animator .animator-stack .animator-item:first-child { font-weight: 700; border-color: #1f5f8b; }
forth-animator .animator-return .animator-item { font: 0.9rem/1.45 system-ui, sans-serif; background: #ece7f4; border-color: #b3a4cf; }
forth-animator .animator-return .animator-item:first-child { border-color: #5e4691; }
forth-animator .animator-answer { min-height: 1.45em; padding: 0.4rem 0.8rem; color: #e4e9ec; background: #12181f; border-radius: 6px; white-space: pre-wrap; overflow-wrap: anywhere; }
forth-animator .animator-shows { margin-top: 0.9rem; }
@media (max-width: 40rem) {
  forth-animator .animator-view { grid-template-columns: 1fr 1fr; }
  forth-animator .animator-program { grid-column: 1 / -1; }
}
`;

// Milliseconds for each step. The slider goes from slow to fast.
const DELAYS = [6000, 4000, 2500, 1500, 1000, 500];
const USUAL_SPEED = 2;

const NOTHING = { line: '', typed: null, definitions: [], place: null, jump: null, waiting: [], stack: [], returnStack: [], answer: '' };

// Put the styles first, so that the page's own can change them.
function addStyles() {
  if (document.querySelector('style[data-forth-animator]')) return;
  const style = make('style', '', STYLES);
  style.setAttribute('data-forth-animator', '');
  document.head.prepend(style);
}

// A list. A page's own styles for <ul> and <ol> would spoil the picture, so this has neither.
function makeList(className) {
  const list = make('div', `animator-code animator-box ${className}`);
  list.setAttribute('role', 'list');
  return list;
}

function makeItem(text) {
  const item = make('div', 'animator-item', text);
  item.setAttribute('role', 'listitem');
  return item;
}

// An arrow goes down or up beside the list, from the row of one step to the row of another.
// Its lane says how far to the right.
function drawArrow({ from, to, lane }, isJumping) {
  const arrow = make('div', 'animator-arrow');
  arrow.classList.toggle('animator-up', to < from);
  arrow.classList.toggle('animator-jump', Boolean(isJumping));
  arrow.style.gridRow = `${Math.min(from, to) + 1} / ${Math.max(from, to) + 2}`;
  arrow.style.gridColumn = `2 / ${lane + 3}`;
  arrow.setAttribute('aria-hidden', 'true');       // the words above say the same
  return arrow;
}

// Some part of the picture, with a title above it.
function titled(title, className, ...content) {
  const section = make('div', className);
  section.append(make('div', 'animator-title', title), ...content);
  return section;
}

class AnimatorElement extends HTMLElement {
  // The browser calls this when the element is added to a page.
  connectedCallback() {
    if (this.editor) return;    // it was only moved
    addStyles();
    this.animation = null;
    this.isBusy = false;
    this.player = new Player(() => this.step(), DELAYS[USUAL_SPEED]);
    this.build();
    this.reset();
    prepare().catch(() => {});  // if this fails, say so when someone uses it
  }

  disconnectedCallback() { if (!this.isConnected) this.reset(); }

  build() {
    this.editor = make('textarea');
    this.editor.value = tidy(this.textContent);
    this.editor.rows = this.editor.value.split('\n').length + 1;
    this.editor.spellcheck = false;
    this.editor.setAttribute('aria-label', 'Forth to watch. The last line is the one that is shown running');
    this.buttons = { step: button('step', 'Step'), play: button('play', 'Play'), reset: button('reset', 'Start again'), press: button('press', '') };
    this.led = make('span', 'animator-led', 'LED');
    this.speed = make('input');
    Object.assign(this.speed, { type: 'range', min: 0, max: DELAYS.length - 1, value: USUAL_SPEED });
    const speed = make('label', '', 'Speed');
    speed.append(this.speed);
    this.state = make('div', 'animator-state');
    this.state.setAttribute('role', 'status');
    const bar = make('div', 'animator-bar');
    bar.append(this.buttons.step, this.buttons.play, this.buttons.reset, speed, this.led, this.buttons.press, this.state);

    this.typed = make('div', 'animator-code animator-typed');
    this.definitions = make('div', 'animator-definitions');
    this.stack = makeList('animator-stack');
    this.returnStack = makeList('animator-stack animator-return');
    this.answer = make('div', 'animator-code animator-answer');
    const view = make('div', 'animator-view');
    const program = make('div', 'animator-program');
    program.append(titled('What you typed', '', this.typed), this.definitions);
    view.append(program, titled('Data stack', '', this.stack), titled('Return stack', '', this.returnStack));
    this.replaceChildren(this.editor, bar, view, titled('What Forth shows', 'animator-shows', this.answer));

    this.buttons.step.addEventListener('click', () => this.step());
    this.buttons.play.addEventListener('click', () => (this.player.isPlaying ? this.pause() : this.play()));
    this.buttons.reset.addEventListener('click', () => this.reset());
    this.buttons.press.addEventListener('click', () => this.press());
    this.speed.addEventListener('input', () => { this.player.delay = DELAYS[this.speed.value]; });
    // What is on the screen would not be about the new code.
    this.editor.addEventListener('input', () => this.reset());
  }

  get value() { return this.editor ? this.editor.value : tidy(this.textContent); }

  set value(code) {
    if (!this.editor) { this.textContent = code; return; }
    this.editor.value = code;
    this.reset();
  }

  get needs() { return this.getAttribute('needs') ?? ''; }

  set needs(code) { this.setAttribute('needs', code); }

  async play() {
    if (this.isFinished) this.reset();
    const playing = this.player.play();
    this.refresh();
    await playing;
    this.refresh();
  }

  pause() { this.player.pause(); this.refresh(); }

  reset() {
    this.player.pause();
    this.animation?.close();
    this.animation = null;
    this.isPressed = false;
    this.visit = {};            // so that a step that has not finished can tell
    this.isBusy = false;
    this.show(NOTHING);
    this.say('Click Step or Play to begin.');
  }

  // Return whether there is more to run.
  async step() {
    if (this.isBusy || this.isFinished) return false;
    this.isBusy = true;
    this.refresh();
    const { visit } = this;
    try {
      if (!this.animation) {
        this.say('Starting the simulated Pico...');
        const animation = await Animation.start({ source: this.value, needs: this.needs });
        if (visit !== this.visit) { animation.close(); return false; }
        this.animation = animation;
        animation.onPins = () => { if (visit === this.visit) this.showPins(); };
      }
      const view = await this.animation.step();
      if (visit !== this.visit) return false;
      this.show(view);
      this.say(view.isFinished ? 'Finished.' : `Next: ${view.next}${view.note && `. ${view.note}`}`);
      return !view.isFinished;
    } catch (problem) {
      if (visit === this.visit) this.say(problem.message, true);
      return false;
    } finally {
      if (visit === this.visit) {
        this.isBusy = false;
        this.refresh();
      }
    }
  }

  // The button stays down until the next click, because nobody can hold it and click Step too.
  press() {
    this.isPressed = !this.isPressed;
    this.animation.press(this.isPressed);
    this.showPins();
  }

  showPins() {
    const pins = this.animation?.pins;
    this.led.hidden = (pins?.led ?? null) === null;
    this.led.classList.toggle('on', pins?.led === true);
    this.led.title = pins?.led ? 'The LED is on' : 'The LED is off';
    const { press } = this.buttons;
    press.hidden = !pins?.hasButton;
    press.setAttribute('aria-pressed', String(this.isPressed));
    press.textContent = this.isPressed ? 'Click to let go of the button' : 'Click to press the button';
  }

  say(text, isProblem = false) {
    this.state.textContent = text;
    this.state.classList.toggle('animator-problem', isProblem);
  }

  // Draw a view from animation.js.
  show({ line, typed, definitions, place, jump, waiting, stack, returnStack, answer, isFinished = false }) {
    this.isFinished = isFinished;
    const { start, end } = typed ?? { start: 0, end: 0 };
    // While a definition runs, the word that was typed is only underlined. So is a word in a
    // definition that has run another one.
    const mark = make('span', place ? 'animator-inside' : 'animator-now', line.slice(start, end));
    this.typed.replaceChildren(line.slice(0, start), mark, line.slice(end));
    this.definitions.replaceChildren(...definitions.map(({ name, steps, arrows }, number) => {
      const list = makeList('animator-definition');
      list.append(...steps.map(({ text }, step) => {
        const isNext = place?.definition === number && place.step === step;
        const isWaiting = waiting.some((each) => each.definition === number && each.step === step);
        const item = makeItem(text);
        item.style.gridRow = step + 1;
        if (isWaiting) item.classList.add('animator-inside');
        if (isNext) {
          item.classList.add('animator-now');
          item.setAttribute('aria-current', 'step');
        }
        // Show where Forth is about to jump to.
        if (jump?.willJump && place.definition === number && jump.to === step) item.classList.add('animator-target');
        return item;
      }), ...arrows.map((arrow) => {
        const isNext = place?.definition === number && place.step === arrow.from;
        return drawArrow(arrow, isNext && jump?.willJump);
      }));
      return titled(`How ${name} is made`, '', list);
    }));
    // The top of a stack is drawn at the top.
    for (const [list, items] of [[this.stack, stack], [this.returnStack, returnStack]]) {
      list.replaceChildren(...items.map((item) => makeItem(String(item))).reverse());
    }
    this.answer.textContent = answer;
    this.showPins();
    this.refresh();
  }

  refresh() {
    const { step, play } = this.buttons;
    const { isPlaying } = this.player;
    step.disabled = this.isBusy || this.isFinished || isPlaying;
    play.disabled = this.isBusy && !isPlaying;
    play.textContent = isPlaying ? 'Pause' : 'Play';
    // Do not read out every step while it plays.
    this.state.setAttribute('aria-live', isPlaying ? 'off' : 'polite');
  }
}

customElements.define('forth-animator', AnimatorElement);
