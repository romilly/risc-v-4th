import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Connection } from '../../docs/web/connection.js';
import { Conversation } from '../../docs/web/conversation.js';
import { QemuLink } from './qemu_link.mjs';

const FTDI = { getInfo: () => ({ usbVendorId: 0x0403 }) };

// The browser's list of ports. It remembers which ones the user has allowed.
function pretendSerial(...allowed) {
  const serial = { asked: 0, getPorts: async () => allowed };
  serial.requestPort = async () => { serial.asked += 1; return FTDI; };
  return serial;
}

// A real Forth in place of the port.
class PretendLink extends QemuLink {
  async open() { this.isOpen = true; }

  async close() { super.close(); this.isOpen = false; }
}

// Run a test with a connection to a Forth that has started.
async function withConnection(test, { serial = pretendSerial(FTDI), before = async () => {} } = {}) {
  const link = new PretendLink();
  try {
    const conversation = new Conversation(link);
    await conversation.waitUntilReady();
    await before(conversation);
    await test(new Connection(serial, { makeLink: () => link, patience: 300 }), link, serial);
  } finally {
    link.qemu.kill();
  }
}

test('connects once, and says when its state changes', async () => {
  await withConnection(async (connection) => {
    const states = [];
    connection.onChange((state) => states.push(state));
    const [first, second] = await Promise.all([connection.connect(), connection.connect()]);
    assert.equal(first, second);
    assert.equal(await first.typeLine('1 2 + .'), '3 ok\n');
    await connection.toggle();
    assert.deepEqual(states, ['connecting', 'connected', 'disconnected']);
  });
});

test('lets the port go', async () => {
  await withConnection(async (connection, link) => {
    await connection.connect();
    assert(link.isOpen);
    await connection.disconnect();
    assert(!link.isOpen);
    assert.equal(connection.conversation, null);
  });
});

test('only asks for a port if it does not know which one to use', async () => {
  await withConnection(async (connection, link, serial) => {
    await connection.connect();
    assert.equal(serial.asked, 0);
  });
  await withConnection(async (connection, link, serial) => {
    await connection.connect();
    assert.equal(serial.asked, 1);
  }, { serial: pretendSerial(FTDI, FTDI) });
});

test('stops a program that was running before', async () => {
  await withConnection(async (connection) => {
    const conversation = await connection.connect();
    assert.equal(await conversation.typeLine('7 .'), '7 ok\n');
  }, {
    before: async (conversation) => {
      await conversation.typeLine(': forever begin 0 until ;');
      conversation.typeLine('forever');
      await new Promise((resolve) => { setTimeout(resolve, 100); });
    },
  });
});

test('says so if there is no Forth', async () => {
  let isOpen = false;
  const silent = { open: async () => { isOpen = true; }, send: async () => {}, close: async () => { isOpen = false; } };
  const connection = new Connection(pretendSerial(FTDI), { makeLink: () => silent, patience: 20 });
  await assert.rejects(connection.connect(), /Forth does not answer.*Unplug/);
  assert.equal(connection.state, 'disconnected');
  assert(!isOpen);
});

test('says why the port did not open', async () => {
  const busy = { open: async () => { throw new Error('Another program is using it.'); } };
  const connection = new Connection(pretendSerial(FTDI), { makeLink: () => busy });
  await assert.rejects(connection.connect(), /Another program/);
  assert.equal(connection.state, 'disconnected');
  assert.match(connection.reason, /Another program/);
});

test('notices that the board was unplugged', async () => {
  await withConnection(async (connection, link) => {
    await connection.connect();
    link.onLost();
    assert.equal(connection.state, 'disconnected');
    assert.match(connection.reason, /unplugged/);
  });
});

test('finds out the version of Forth', async () => {
  await withConnection(async (connection) => {
    await connection.connect();
    assert.match(connection.version, /^\d+\.\d+\.\d+$/);
  });
});

test('knows that a Forth without .version is older', async () => {
  const old = {
    open: async () => {},
    close: async () => {},
    send: async (text) => {
      const line = text.trim();
      const answer = line ? `${line} ${line} ?` : ' ok';
      setTimeout(() => old.onData(new TextEncoder().encode(`${answer}\r\n\x11`)));
    },
  };
  const connection = new Connection(pretendSerial(FTDI), { makeLink: () => old, patience: 300 });
  await connection.connect();
  assert.equal(connection.version, 'older than 0.2.15');
});

// A pretend board with some version of Forth. It remembers what it was asked.
function pretendBoard(version) {
  const board = {
    asked: [],
    open: async () => {},
    close: async () => {},
    send: async (text) => {
      const line = text.trim();
      if (line) board.asked.push(line);
      const answers = { '': ' ok', '.version': `.version risc-v-4th ${version} ok` };
      const answer = answers[line] ?? `${line} 3C4D ok`;
      setTimeout(() => board.onData(new TextEncoder().encode(`${answer}\r\n\x11`)));
    },
  };
  return board;
}

test('finds out the digits at the end of the name of the board', async () => {
  const connection = new Connection(pretendSerial(FTDI), { makeLink: () => pretendBoard('0.2.22') });
  await connection.connect();
  assert.equal(connection.digits, '3C4D');
});

test('does not ask an older Forth for digits, because a mistake would empty its stack', async () => {
  const board = pretendBoard('0.2.21');
  const connection = new Connection(pretendSerial(FTDI), { makeLink: () => board });
  await connection.connect();
  assert.equal(connection.digits, '');
  assert.deepEqual(board.asked, ['.version']);
});

test('does not disturb a definition that is not finished', async () => {
  await withConnection(async (connection) => {
    const conversation = await connection.connect();
    assert.equal(connection.version, '');
    assert.equal(await conversation.typeLine('; seven .'), '7 ok\n');
  }, { before: async (conversation) => { await conversation.typeLine(': seven 7'); } });
});
