// The page's connection to a Forth. Several parts of a page can share one.

import { Conversation } from './conversation.js';
import { SerialLink } from './serial_link.js';
import { tooOld } from './status.js';

const PATIENCE = 3000;          // milliseconds that Forth may take to answer
const OLDER = 'older than 0.2.15';   // the first version that can say what it is
const FIRST_WITH_DIGITS = '0.2.22';   // the first that gives each board a name of its own

export class Connection {
  // serial is navigator.serial, which some browsers do not have. makeLink(port) makes a
  // SerialLink, or something that is used in the same way.
  constructor(serial, { makeLink = (port) => new SerialLink(port), patience = PATIENCE } = {}) {
    this.serial = serial;
    this.makeLink = makeLink;
    this.patience = patience;
    this.state = 'disconnected';     // or 'connecting' or 'connected'
    this.reason = '';                // why it is not connected
    this.version = '';               // of Forth, such as 0.2.15, or empty if it is not known
    this.digits = '';                // the end of the board's USB name, such as 3C4D, if it is known
    this.conversation = null;        // for typing at Forth, while connected
    this.onStray = () => {};         // called with text that is not an answer to a line
    this.listeners = [];
  }

  // listener(state) is called each time that the state changes. On a simulated Pico, it is
  // also called when a pin changes.
  onChange(listener) { this.listeners.push(listener); }

  tell() { for (const listener of this.listeners) listener(this.state); }

  setState(state, reason = '') {
    this.state = state;
    this.reason = reason;
    this.tell();
  }

  // Return the conversation, connecting first if necessary. If the user has allowed just
  // one port before, use that, unless ask is true.
  async connect({ ask = false } = {}) {
    if (this.conversation) return this.conversation;
    this.opening ??= this.open(ask).finally(() => { this.opening = null; });
    return this.opening;
  }

  async open(ask) {
    if (!this.serial) {
      throw new Error('This browser cannot use serial ports. Try Chrome or Edge, or a recent Firefox.');
    }
    const link = this.makeLink(await this.choosePort(ask));
    this.setState('connecting');
    try {
      await link.open();
    } catch (problem) {
      this.setState('disconnected', problem.message);
      throw problem;
    }
    const conversation = new Conversation(link);
    conversation.onStray = (text) => this.onStray(text);
    link.onPins = () => this.tell();
    link.onLost = () => this.forget('The board was unplugged.');
    this.link = link;
    try {
      this.version = await this.findVersion(conversation, await this.findForth(conversation));
      this.digits = await this.findDigits(conversation);
    } catch (problem) {
      conversation.end(problem.message);
      this.link = null;
      await link.close();
      this.setState('disconnected', problem.message);
      throw problem;
    }
    this.conversation = conversation;
    this.setState('connected');
    return conversation;
  }

  async choosePort(ask) {
    const known = ask ? [] : await this.serial.getPorts();
    return known.length === 1 ? known[0] : this.serial.requestPort();
  }

  // Forth answers an empty line if it is ready. If not, a program may be running, so stop it.
  async findForth(conversation) {
    const answer = conversation.typeLine('');
    if (await this.isSoon(answer)) return answer;
    await conversation.stop();
    if (await this.isSoon(answer)) return answer;
    throw new Error('Forth does not answer. Unplug the board and plug it in again, or load Forth again.');
  }

  // In the middle of a definition, Forth does not say ok. Then do not ask, because the
  // question would become part of the definition.
  async findVersion(conversation, answer) {
    if (!/ok|stopped/.test(answer)) return '';
    const version = await conversation.typeLine('.version');
    return version.match(/risc-v-4th (\d+\.\d+\.\d+)/)?.[1] ?? OLDER;
  }

  // A browser does not tell a page the name of the board, but Forth can. An older Forth does
  // not know CHIP-DIGITS, and a mistake would empty its stack, so do not ask it.
  async findDigits(conversation) {
    if (!this.version || tooOld(this.version, FIRST_WITH_DIGITS)) return '';
    const answer = await conversation.typeLine('base @ hex chip-digits type base !');
    return answer.match(/^([0-9A-F]{4}) ?ok/)?.[1] ?? '';
  }

  isSoon(answer) {
    return new Promise((resolve) => {
      const timer = setTimeout(() => resolve(false), this.patience);
      const finish = (isAnswered) => { clearTimeout(timer); resolve(isAnswered); };
      answer.then(() => finish(true), () => finish(false));
    });
  }

  forget(reason) {
    const { conversation } = this;
    this.link = this.conversation = null;
    conversation?.end(reason);
    this.setState('disconnected', reason);
  }

  // Let the port go, so that another program can use it. This stops a running program.
  async disconnect() {
    const { link, conversation } = this;
    if (!link) return;
    if (conversation?.isBusy) await conversation.stop();
    this.forget('Disconnected.');
    await link.close();
  }

  toggle() { return this.conversation ? this.disconnect() : this.connect({ ask: true }); }
}
