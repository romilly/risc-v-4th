// <forth-animator>: watch some Forth run, one word at a time. It runs on a simulated Pico.
//
//   <script type="module" src="forth-animator.js"></script>
//   <forth-animator needs=": double dup + ;">
//     : quad double double ;
//     4 quad .
//   </forth-animator>
//
// It shows the last line running. The lines before it are loaded first. In HTML, write <
// as &lt; and & as &amp;.
//
//   element.value         get or set the code
//   element.needs         words to load before the code, also set by the attribute
//   element.step()        run the next word, or begin
//   element.reset()       go back to the beginning

import { Animation } from './animation.js';
import { button, make, tidy } from './dom.js';

const STYLES = `
forth-animator { display: block; margin: 1rem 0; padding: 0.9rem; color: #1a2229; background: #f3f5f6; border: 1px solid #b9c1c7; border-radius: 6px; font: 1rem/1.45 system-ui, sans-serif; }
forth-animator textarea, forth-animator .animator-code { font: 1rem/1.45 ui-monospace, "DejaVu Sans Mono", Menlo, Consolas, monospace; }
forth-animator textarea { display: block; box-sizing: border-box; width: 100%; padding: 0.6rem 0.8rem; color: #1a2229; background: #fff; border: 1px solid #b9c1c7; border-radius: 6px; resize: vertical; }
forth-animator .animator-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin: 0.7rem 0; }
forth-animator button { padding: 0.3rem 0.8rem; font: inherit; color: #1a2229; background: #fff; border: 1px solid #b9c1c7; border-radius: 6px; cursor: pointer; }
forth-animator button[name=step] { color: #fff; background: #1f5f8b; border-color: #1f5f8b; }
forth-animator button:disabled { opacity: 0.5; cursor: default; }
forth-animator .animator-problem { color: #a3281b; white-space: pre-wrap; }
forth-animator .animator-view { display: grid; grid-template-columns: minmax(12rem, 1fr) minmax(7rem, 9rem) minmax(9rem, 13rem); gap: 0.9rem; align-items: start; }
forth-animator .animator-title { margin: 0 0 0.3rem; font-size: 0.85rem; font-weight: 600; color: #46525b; }
forth-animator .animator-typed { margin-bottom: 0.9rem; white-space: pre-wrap; }
forth-animator .animator-definitions { display: flex; flex-wrap: wrap; gap: 0.9rem; }
forth-animator ol, forth-animator ul { margin: 0; padding: 0; list-style: none; }
forth-animator .animator-box { padding: 0.4rem; background: #fff; border: 1px solid #b9c1c7; border-radius: 6px; }
forth-animator .animator-definition { min-width: 8rem; }
forth-animator .animator-definition li { padding: 0.1rem 0.5rem 0.1rem 1.6rem; border-radius: 4px; }
forth-animator .animator-now { color: #1a2229; background: #ffd88f; border-radius: 4px; }
forth-animator li.animator-now::before { content: "\\25B6"; float: left; margin-left: -1.2rem; font-size: 0.8em; line-height: 1.8; }
forth-animator .animator-inside { text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 4px; }
forth-animator .animator-stack { display: flex; flex-direction: column; justify-content: flex-end; min-height: 9.5rem; gap: 0.25rem; }
forth-animator .animator-stack li { padding: 0.15rem 0.5rem; text-align: center; overflow-wrap: anywhere; background: #dcebf5; border: 1px solid #8fb4cd; border-radius: 4px; }
forth-animator .animator-stack li:first-child { font-weight: 700; border-color: #1f5f8b; }
forth-animator .animator-return li { font: 0.9rem/1.45 system-ui, sans-serif; background: #ece7f4; border-color: #b3a4cf; }
forth-animator .animator-return li:first-child { border-color: #5e4691; }
forth-animator .animator-answer { min-height: 1.45em; padding: 0.4rem 0.8rem; color: #e4e9ec; background: #12181f; border-radius: 6px; white-space: pre-wrap; overflow-wrap: anywhere; }
forth-animator .animator-shows { margin-top: 0.9rem; }
@media (max-width: 40rem) {
  forth-animator .animator-view { grid-template-columns: 1fr 1fr; }
  forth-animator .animator-program { grid-column: 1 / -1; }
}
`;

const NOTHING = { line: '', typed: null, definitions: [], place: null, stack: [], returnStack: [], answer: '' };

// Put the styles first, so that the page's own can change them.
function addStyles() {
  if (document.querySelector('style[data-forth-animator]')) return;
  const style = make('style', '', STYLES);
  style.setAttribute('data-forth-animator', '');
  document.head.prepend(style);
}

// Some part of the picture, with a title above it.
function titled(title, className, ...content) {
  const section = make('div', className);
  section.append(make('p', 'animator-title', title), ...content);
  return section;
}

class AnimatorElement extends HTMLElement {
  // The browser calls this when the element is added to a page.
  connectedCallback() {
    if (this.editor) return;    // it was only moved
    addStyles();
    this.animation = null;
    this.isBusy = false;
    this.build();
    this.reset();
  }

  disconnectedCallback() { if (!this.isConnected) this.reset(); }

  build() {
    this.editor = make('textarea');
    this.editor.value = tidy(this.textContent);
    this.editor.rows = this.editor.value.split('\n').length + 1;
    this.editor.spellcheck = false;
    this.editor.setAttribute('aria-label', 'Forth to watch. The last line is the one that is shown running');
    this.buttons = { step: button('step', 'Step'), reset: button('reset', 'Start again') };
    this.state = make('span');
    this.state.setAttribute('role', 'status');
    const bar = make('div', 'animator-bar');
    bar.append(this.buttons.step, this.buttons.reset, this.state);

    this.typed = make('div', 'animator-code animator-typed');
    this.definitions = make('div', 'animator-definitions');
    this.stack = make('ul', 'animator-code animator-box animator-stack');
    this.returnStack = make('ul', 'animator-code animator-box animator-stack animator-return');
    this.answer = make('div', 'animator-code animator-answer');
    const view = make('div', 'animator-view');
    const program = make('div', 'animator-program');
    program.append(titled('What you typed', '', this.typed), this.definitions);
    view.append(program, titled('Data stack', '', this.stack), titled('Return stack', '', this.returnStack));
    this.replaceChildren(this.editor, bar, view, titled('What Forth shows', 'animator-shows', this.answer));

    this.buttons.step.addEventListener('click', () => this.step());
    this.buttons.reset.addEventListener('click', () => this.reset());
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

  reset() {
    this.animation?.close();
    this.animation = null;
    this.visit = {};            // so that a step that has not finished can tell
    this.isBusy = false;
    this.show(NOTHING);
    this.say('Click Step to begin.');
  }

  async step() {
    if (this.isBusy || this.isFinished) return;
    this.isBusy = true;
    this.refresh();
    const { visit } = this;
    try {
      if (!this.animation) {
        const animation = await Animation.start({ source: this.value, needs: this.needs });
        if (visit !== this.visit) { animation.close(); return; }
        this.animation = animation;
      }
      const view = await this.animation.step();
      if (visit !== this.visit) return;
      this.show(view);
      this.say(view.isFinished ? 'Finished.' : `Next: ${view.next}`);
    } catch (problem) {
      if (visit === this.visit) this.say(problem.message, true);
    } finally {
      if (visit === this.visit) {
        this.isBusy = false;
        this.refresh();
      }
    }
  }

  say(text, isProblem = false) {
    this.state.textContent = text;
    this.state.classList.toggle('animator-problem', isProblem);
  }

  // Draw a view from animation.js.
  show({ line, typed, definitions, place, stack, returnStack, answer, isFinished = false }) {
    this.isFinished = isFinished;
    const { start, end } = typed ?? { start: 0, end: 0 };
    // While a definition runs, the word that was typed is only underlined.
    const mark = make('span', place ? 'animator-inside' : 'animator-now', line.slice(start, end));
    this.typed.replaceChildren(line.slice(0, start), mark, line.slice(end));
    this.definitions.replaceChildren(...definitions.map(({ name, steps }, number) => {
      const list = make('ol', 'animator-code animator-box animator-definition');
      list.append(...steps.map(({ text }, step) => {
        const isNext = place?.definition === number && place.step === step;
        const item = make('li', isNext ? 'animator-now' : '', text);
        if (isNext) item.setAttribute('aria-current', 'step');
        return item;
      }));
      return titled(`How ${name} is made`, '', list);
    }));
    // The top of a stack is drawn at the top.
    for (const [list, items] of [[this.stack, stack], [this.returnStack, returnStack]]) {
      list.replaceChildren(...items.map((item) => make('li', '', String(item))).reverse());
    }
    this.answer.textContent = answer;
    this.refresh();
  }

  refresh() { this.buttons.step.disabled = this.isBusy || this.isFinished; }
}

customElements.define('forth-animator', AnimatorElement);
