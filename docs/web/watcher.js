// Watches Forth run on the simulated Pico, one word at a time. Forth itself is not changed.
//
// Every word ends by jumping to NEXT, which runs the word that IP points to. So the watcher
// stops the processor there. It only stops for words and numbers that the user typed, and
// for words in the user's own definitions. Forth's own words run as one step.

import { Trap } from './processor.js';

// Forth's registers. start.fs explains them.
const PSP = 2;                  // sp
const RSP = 9;                  // s1
const IP = 18;                  // s2
const TOS = 19;                 // s3

const CELL = 4;
const LOAD_CELL = 2;            // the kinds of load that the simulated Pico knows
const LOAD_BYTE = 4;
const INSTRUCTIONS = 20000;     // to run before looking at the clock
const TURN = 8;                 // milliseconds to run for, before the page has a turn
const LONGEST_NAME = 255;

export class Watcher {
  // Forth must be ready for a line. Words that are defined after this belong to the user.
  static async open(link, conversation) {
    const watcher = new Watcher(link, conversation);
    await watcher.findPlaces();
    return watcher;
  }

  constructor(link, conversation) {
    this.link = link;
    this.conversation = conversation;
    this.computer = link.computer;
    this.x = link.computer.processor.x;
  }

  async findPlaces() {
    await this.conversation.typeLine('abort');
    await this.conversation.typeLine('decimal');
    const answer = await this.conversation.typeLine("next . ' execute . ' number? . state . >in . ' words @ . here .");
    [this.next, this.execute, this.toNumber, this.state, this.toIn, this.enter, this.firstPlace] = answer.split(' ').map(Number);
    // The prompt uses EXECUTE to run each word that is typed. Run one that does nothing, to
    // see where the prompt is, and where the stacks are when they are empty.
    const finished = this.type('decimal');
    do await this.runToNext(); while (this.cell(this.x[IP]) !== this.execute);
    this.prompt = this.x[IP];
    this.emptyReturnStack = this.x[RSP];
    this.emptyStack = this.x[PSP] + CELL;      // the word to run is on the stack
    this.finish();
    await finished;
  }

  // Type a line, and return the answer, as a conversation does. But Forth does nothing until
  // someone calls step() or finish().
  type(line, show) {
    this.link.hold();
    return this.conversation.typeLine(line, show);
  }

  // Run as far as the next word to show, but do not run that word yet. Return
  //   word, name     the address of its code field, and its name, or null if it has none
  //                  For a number that was typed, word is null, and name is what was typed
  //   address        where it is in a definition, or null if it was typed
  //   stack          the numbers on the data stack, with the top one last
  //   returnStack    the same, without what the prompt keeps there
  //   position       how much of the line Forth has read
  // or return null if Forth has finished the line.
  async step() {
    while (await this.runToNext()) {
      const found = this.look();
      if (found) { this.link.deliver(); return found; }
    }
    this.link.deliver();
    this.finish();
    return null;
  }

  // Stop watching, and let Forth carry on at full speed.
  finish() { this.link.release(); }

  // Return whether Forth got to NEXT. If not, it is ready for another line.
  async runToNext() {
    const { computer, link } = this;
    let end = performance.now() + TURN;
    while (computer.isOn && !link.isWaiting && !link.isClosed) {
      if (computer.run(INSTRUCTIONS, this.next)) return true;
      if (performance.now() < end) continue;
      link.deliver();
      await new Promise((resolve) => { setTimeout(resolve, 0); });
      end = performance.now() + TURN;
    }
    return false;
  }

  look() {
    const address = this.x[IP];
    // Words that interrupts run have stacks of their own, which come after these.
    if (this.x[RSP] > this.emptyReturnStack) return null;
    const returnStack = this.cellsBetween(this.x[RSP], this.emptyReturnStack);
    if (address === this.prompt && returnStack.length === 0) {
      const stack = this.stack();
      return this.describe(stack.pop(), null, stack, returnStack);
    }
    if (address < this.firstPlace) return returnStack.length === 0 ? this.lookForNumber(address) : null;
    return this.describe(this.cell(address), address, this.stack(), returnStack);
  }

  // If the prompt does not find a name in the dictionary, it leaves the address and the length
  // of the text for NUMBER?. In a definition, the number does not go on the stack yet.
  lookForNumber(address) {
    if (this.cell(address) !== this.toNumber || this.cell(this.state)) return null;
    const stack = this.stack();
    const [start, length] = stack.splice(-2);
    return { word: null, name: this.text(start, start + length), address: null, stack, returnStack: [], position: this.cell(this.toIn) };
  }

  describe(word, address, stack, returnStack) {
    return { word, name: this.nameOf(word), address, stack, returnStack, position: this.cell(this.toIn) };
  }

  // Would a word that goes back to this address go back to the prompt?
  isPrompt(address) { return address === this.prompt + CELL; }

  // The user's program put this on the return stack, or Forth did. Is it a place to go back to?
  // Then the word before it is a definition, which begins with the code called ENTER, or it is
  // EXECUTE.
  isPlaceToGoBackTo(address) {
    if (address % CELL || address < this.firstPlace) return false;
    try {
      const word = this.cell(address - CELL);
      return word === this.execute || this.cell(word) === this.enter;
    } catch (problem) {
      if (problem instanceof Trap) return false;       // there is no such address
      throw problem;
    }
  }

  // The top item is in a register. That leaves the oldest cell in memory with nothing in it.
  stack() {
    if (this.x[PSP] >= this.emptyStack) return [];
    return [...this.cellsBetween(this.x[PSP], this.emptyStack - CELL), this.x[TOS]];
  }

  // The cells of a stack, which grows down, with the oldest first.
  cellsBetween(low, high) {
    const cells = [];
    for (let address = high - CELL; address >= low; address -= CELL) cells.push(this.cell(address));
    return cells;
  }

  cell(address) { return this.computer.load(address, LOAD_CELL); }
  byte(address) { return this.computer.load(address, LOAD_BYTE); }

  // A header has a byte of flags, the length of the name, the name, and enough zeros to
  // reach the code field. So look back for a length that fits. Some of the kernel's words
  // have no header.
  nameOf(word) {
    for (let header = word - CELL; header >= word - LONGEST_NAME - CELL; header -= CELL) {
      const start = header + 2;
      const end = start + this.byte(header + 1);
      if (end > start && aligned(end) === word) {
        const name = this.text(start, end);
        // Everything in a name can be seen, and there are only zeros after it.
        if (/^[!-~]+$/.test(name) && /^\0*$/.test(this.text(end, word))) return name;
      }
    }
    return null;
  }

  text(start, end) {
    let text = '';
    for (let address = start; address < end; address += 1) text += String.fromCharCode(this.byte(address));
    return text;
  }
}

function aligned(address) { return (address + CELL - 1) & -CELL; }
