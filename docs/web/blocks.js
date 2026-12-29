// Reads and writes blocks of source text on a board, by typing at Forth. blocks.fs explains
// what blocks are. The Forth words PUT and INDEX need version 0.2.19 or later.

export const LINES = 16;
export const WIDTH = 64;

export class Blocks {
  constructor(conversation) { this.conversation = conversation; }

  // Type a line, and give the answer without its ok. The user may have chosen another base for
  // numbers, so each job begins by keeping that on the stack, and ends by putting it back.
  async ask(line) {
    const answer = await this.conversation.typeLine(line);
    if (!/ok\n?$/.test(answer)) throw new Error(answer.trim() || 'Forth is in the middle of a definition.');
    return answer.replace(/ok\n?$/, '');
  }

  // The number of the last block that this board has.
  async last() { return Number(await this.ask('base @ decimal last-block . base !')); }

  async read(number) {
    const text = await this.ask(`base @ decimal ${number} block ${LINES * WIDTH} type base !`);
    if (text.length !== LINES * WIDTH || unknownCharacter(text)) {
      throw new Error(`Block ${number} does not hold text.`);
    }
    const lines = Array.from({ length: LINES }, (_, line) => text.substr(line * WIDTH, WIDTH).trimEnd());
    return lines.join('\n').trimEnd();
  }

  async write(number, text) {
    const lines = toLines(text);
    await this.ask(`base @ decimal ${number} dup block drop scr !`);
    for (const [index, line] of lines.entries()) await this.ask(`${index} put ${line}`);
    await this.ask('flush base !');
  }

  // The number and the first line of each block that is not empty.
  async index() {
    const list = await this.ask('base @ decimal 1 last-block index base !');
    return list.split('\n').filter((line) => line.trim()).map((line) => {
      const [, number, title] = line.match(/^ *(\d+) (.*)$/);
      return { number: Number(number), title: title.trim() };
    });
  }
}

// Return the 16 lines of a block, or say why the text cannot be one.
export function toLines(text) {
  const lines = text.split('\n').map((line) => line.trimEnd());
  while (lines.length > LINES && !lines.at(-1)) lines.pop();
  if (lines.length > LINES) throw new Error(`There are more than ${LINES} lines.`);
  for (const [index, line] of lines.entries()) {
    if (line.includes('\t')) throw new Error(`Line ${index} has a tab. Use spaces instead.`);
    const unknown = unknownCharacter(line);
    if (unknown) throw new Error(`Line ${index} has a character that Forth does not know: ${unknown}`);
    if (line.length > WIDTH) {
      throw new Error(`Line ${index} has ${line.length} characters. There is room for ${WIDTH}.`);
    }
  }
  return [...lines, ...Array(LINES - lines.length).fill('')];
}

// A block is really one long line. So if a line is full, its last word joins the first word of
// the next one, unless there is a space. Return the numbers of the lines where that happens.
export function joinedWords(text) {
  const lines = text.split('\n');
  return lines.flatMap((line, index) => (
    line.trimEnd().length === WIDTH && /^\S/.test(lines[index + 1] ?? '') ? [index] : []));
}

function unknownCharacter(text) { return text.match(/[^ -~]/u)?.[0]; }
