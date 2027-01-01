// Works out what to show while Forth runs one word at a time. forth-animator.js shows it.

import { findArrows, predict } from './branches.js';
import { Conversation } from './conversation.js';
import { loadFile, readDemo } from './demo.js';
import { SimulatedLink } from './simulated_link.js';
import { Watcher } from './watcher.js';

const CELL = 4;

export class Animation {
  // Load everything but the last line of the source, and get ready to run that line. Load the
  // words that it needs before that. Each animation has a simulated Pico of its own. Throw an
  // error at the first mistake. Its number says which line of the source it was in.
  static async start({ source, needs = '', makeLink = () => new SimulatedLink() }) {
    const animation = new Animation(readSource(source), makeLink());
    try {
      await animation.load(needs);
      return animation;
    } catch (problem) {
      await animation.close();
      throw problem;
    }
  }

  constructor({ before, line }, link) {
    this.before = before;
    this.line = line;
    this.link = link;
    this.answer = '';
    this.isClosed = false;
    this.onPins = () => {};     // called when a pin has changed
    link.onPins = () => this.onPins();
    this.typed = null;          // the part of the line that is running
  }

  // The pins, for drawing the LED and the button.
  get pins() { return this.link.pins; }

  // Press the button, or release it. Forth notices when it next runs.
  press(isDown) { this.link.press(isDown); }

  async load(needs) {
    await this.link.open();
    const forth = new Conversation(this.link);
    this.forth = forth;
    this.watcher = await Watcher.open(this.link, forth);
    const write = (text) => { this.answer += text; };
    await loadFile(needs, forth, write);
    try {
      await loadFile(this.before, forth, write);
    } catch (problem) {
      // The last line may be the end of a definition that began before it.
      if (!/has no ;/.test(problem.message)) throw problem;
      throw new Error('The last line must be the one to watch, after all the definitions.');
    }
    this.definitions = await layOut(forth, namesDefinedIn(`${needs}\n${this.before}`));
    this.finished = this.watcher.type(this.line, write);
    // If this is closed, nobody may be waiting for the end of the line.
    this.finished.catch(() => {});
  }

  // Run one word, or begin. Return what to show now, before the next word runs:
  //   next          what runs next
  //   line, typed   the line that was typed, and where the word that is running is in it
  //   definitions   each has a name, steps and arrows. Each step has an address and some text.
  //                 An arrow says which step it is from and to, and which lane to draw it in
  //   place         which definition and step is next, or null
  //   jump          if this step can jump: whether it will, and which step to. Or null
  //   note          why it will jump or not, in words, or empty
  //   waiting       the places in definitions that have run another word, and wait for it
  //   stack         the numbers on the data stack, with the top one last
  //   returnStack   what is on the return stack, in words, with the top one last
  //   answer        everything that Forth has shown
  //   isFinished    the line has ended, and nothing is next
  // or return null if someone closed this.
  async step() {
    const step = await this.nextStep();
    if (this.isClosed) return null;
    if (!step) return this.end();
    if (step.address === null) this.typed = wordBefore(this.line, step.position);
    const place = this.find(step.address);
    return this.view({
      next: (place && this.stepAt(place).text) ?? step.name ?? 'a word with no name', place, stack: step.stack,
      ...this.lookAhead(place, step),
      waiting: step.returnStack.filter((cell) => this.watcher.isPlaceToGoBackTo(cell))
        .map((cell) => this.find(cell - CELL)).filter(Boolean),
      returnStack: this.explainAll(step.returnStack), isFinished: false,
    });
  }

  // Forth has several words for some text, but SEE shows it as one step. So go past the rest.
  async nextStep() {
    for (;;) {
      const step = await this.watcher.step();
      const place = step && this.find(step.address);
      if (!place || this.stepAt(place).address === step.address) return step;
    }
  }

  stepAt({ definition, step }) { return this.definitions[definition].steps[step]; }

  lookAhead(place, { stack, returnStack }) {
    const found = place && predict(this.stepAt(place).kind, stack, returnStack);
    if (!found) return { jump: null, note: '' };
    const { to } = this.definitions[place.definition].arrows.find(({ from }) => from === place.step);
    return { jump: { willJump: found.willJump, to }, note: found.note };
  }

  async end() {
    await this.finished;
    // While Forth waits for a line, it uses the stack itself. So ask what is there.
    await this.forth.typeLine('decimal');
    const stack = (await this.forth.typeLine('.s')).trim().split(/\s+/).slice(0, -1).map(Number);
    this.typed = null;
    return this.view({ next: null, place: null, jump: null, note: '', waiting: [], stack, returnStack: [], isFinished: true });
  }

  view(rest) {
    const { line, typed, definitions, answer } = this;
    return { line, typed, definitions, answer, ...rest };
  }

  // Which definition and step is this address in? A step can have several cells.
  find(address) {
    if (address === null) return null;
    for (const [definition, { steps }] of this.definitions.entries()) {
      const step = steps.findLastIndex((each) => each.address <= address);
      // The last step is EXIT, which has one cell.
      if (step >= 0 && address < steps.at(-1).address + CELL) return { definition, step };
    }
    return null;
  }

  // Say what is on the return stack. DO puts three cells there: the address of the end of the
  // loop, for LEAVE, and then the limit and the count.
  explainAll(cells) {
    const isEnd = cells.map((cell) => this.isEndOfLoop(cell));
    return cells.map((cell, index) => {
      if (isEnd[index]) return 'where the loop ends';
      if (isEnd[index - 1]) return `limit ${cell}`;
      if (isEnd[index - 2]) return `count ${cell}`;
      return this.explain(cell);
    });
  }

  isEndOfLoop(cell) {
    return this.definitions.some(({ steps }) => steps.some(({ kind, target }) => kind === '(DO)' && target === cell));
  }

  // The return stack has places to go back to, but a program can put numbers there too.
  explain(cell) {
    if (this.watcher.isPrompt(cell)) return 'back to the prompt';
    const place = this.watcher.isPlaceToGoBackTo(cell) && this.find(cell);
    return place ? `back to ${this.definitions[place.definition].name}` : String(cell);
  }

  async close() {
    this.isClosed = true;
    await this.link.close();
  }
}

// The last line that is not a comment is the one to watch.
function readSource(source) {
  const last = readDemo(source).filter((step) => 'type' in step).at(-1);
  if (!last) throw new Error('There is nothing to watch. Type a line of Forth.');
  if (/(^|\s)bye(\s|$)/i.test(last.type)) throw new Error('BYE would stop Forth.');
  const before = source.split('\n').slice(0, last.number - 1).join('\n');
  return { before, line: last.type };
}

function withoutComments(source) { return source.replace(/(^|\s)\\\s.*$/gm, '').replace(/(^|\s)\(\s[^)]*\)/g, ' '); }

function namesDefinedIn(source) {
  return new Set([...withoutComments(source).matchAll(/(?:^|\s):\s+(\S+)/g)].map(([, name]) => name));
}

// SEE shows each word of a definition on a line of its own, after its address in base 16.
async function layOut(forth, names) {
  const definitions = [];
  for (const name of names) {
    const steps = [...(await forth.typeLine(`see ${name}`)).matchAll(/^([0-9A-F]{8}) (.*)$/gm)]
      .map(([, address, text]) => ({ address: parseInt(address, 16), text: text.replace(/ (ok)?$/, '').trimEnd() }));
    if (steps.length) definitions.push({ name, ...findArrows(steps) });
  }
  return definitions;
}

// Where is the word that ends just before this position?
function wordBefore(line, position) {
  const end = line.slice(0, position).trimEnd().length;
  return { start: line.slice(0, end).search(/\S*$/), end };
}
