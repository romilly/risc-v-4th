// Types lines at Forth, and knows when each answer is complete.
// conversation.py does the same for the forth command.

// Forth sends this control character, XON, each time that it is ready for a line.
const READY = '\x11';
const CTRL_C = '\x03';
// Forth ignores the rest of a longer line.
const LINE_LENGTH = 256;

export class Conversation {
  // A link has send(text) and close(), and calls onData(bytes) when something arrives.
  constructor(link) {
    this.link = link;
    this.onStray = () => {};   // called with text that is not an answer to a line
    this.answer = null;        // the answer that is arriving now
    const decoder = new TextDecoder();
    link.onData = (bytes) => this.hear(decoder.decode(bytes, { stream: true }));
  }

  get isBusy() { return this.answer !== null; }

  // Type a line, and return the whole answer, without the line itself. Forth shows what is
  // typed, but the user has seen it already. show(text) is called as each piece arrives.
  async typeLine(line, show = () => {}) {
    if (new TextEncoder().encode(line).length > LINE_LENGTH) {
      throw new Error(`This line is longer than ${LINE_LENGTH} characters.`);
    }
    const answer = this.waitUntilReady(show, `${line} `);
    await this.link.send(`${line}\r`);
    return answer;
  }

  // Return what Forth writes until it is ready for a line, without the echo at the start.
  waitUntilReady(show = () => {}, echo = '') {
    if (this.isBusy) throw new Error('Forth has not finished the line before.');
    return new Promise((resolve, reject) => {
      this.answer = { text: '', shown: 0, echo, show, resolve, reject };
    });
  }

  hear(received) {
    const text = received.replaceAll('\r', '');
    const { answer } = this;
    if (!answer) {
      const stray = text.replaceAll(READY, '');
      if (stray) this.onStray(stray);
      return;
    }
    // A signal before anything else was for the line before.
    const news = answer.text ? text : text.replace(/^\x11+/, '');
    const [piece, ...others] = news.split(READY);
    answer.text += piece;
    showNews(answer);
    if (others.length) {
      this.answer = null;
      answer.resolve(withoutEcho(answer));
      this.hear(others.join(READY));
    }
  }

  // Ctrl-C stops the program that is running.
  async stop() { await this.link.send(CTRL_C); }

  async sendKeys(keys) { await this.link.send(keys); }

  // The connection has ended, so no more of the answer will come.
  end(reason) {
    this.answer?.reject(new Error(reason));
    this.answer = null;
  }
}

function withoutEcho({ text, echo }) {
  const rest = text.startsWith(echo) ? text.slice(echo.length) : text;
  // If Forth adds nothing but the end of the line, leave that out too.
  return echo && rest === '\n' ? '' : rest;
}

function showNews(answer) {
  // Until there is more than the echo and the end of the line, there is nothing to show.
  if (`${answer.echo}\n`.startsWith(answer.text)) return;
  const text = withoutEcho(answer);
  answer.show(text.slice(answer.shown));
  answer.shown = text.length;
}
