// A connection to a Forth under QEMU, for testing the web page's code without a board.
// test_web_page.py says which command to run.
import { spawn } from 'node:child_process';
import { Conversation } from '../../docs/web/conversation.js';

export class QemuLink {
  constructor() {
    const [program, ...options] = JSON.parse(process.env.FORTH_COMMAND);
    this.onData = () => {};
    this.qemu = spawn(program, options, { stdio: ['pipe', 'pipe', 'inherit'] });
    this.qemu.stdout.on('data', (data) => this.onData(data));
  }

  async send(text) { this.qemu.stdin.write(text); }

  close() { this.qemu.kill(); }
}

// Run a test with a new Forth that is ready for a line.
export async function withForth(test) {
  const link = new QemuLink();
  try {
    const conversation = new Conversation(link);
    await conversation.waitUntilReady();
    await test(conversation);
  } finally {
    link.close();
  }
}
