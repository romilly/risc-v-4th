import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Boards } from '../../docs/web/boards.js';

// A pretend connection, which only remembers whether it is connected.
class PretendConnection {
  constructor() { this.state = 'disconnected'; this.listeners = []; }

  onChange(listener) { this.listeners.push(listener); }

  setState(state) { this.state = state; for (const listener of this.listeners) listener(state); }

  async connect() { this.setState('connected'); return `a conversation`; }

  async disconnect() { this.setState('disconnected'); }
}

test('begins with the simulated board, and lets go of one before using the other', async () => {
  const [simulated, own] = [new PretendConnection(), new PretendConnection()];
  const boards = new Boards({ simulated, own });
  assert.equal(boards.connection, simulated);
  await boards.connection.connect();
  await boards.choose('own');
  assert.equal(boards.connection, own);
  assert.equal(simulated.state, 'disconnected');
});

test('says when the board or its state changes', async () => {
  const [simulated, own] = [new PretendConnection(), new PretendConnection()];
  const boards = new Boards({ simulated, own });
  let changes = 0;
  boards.onChange(() => { changes += 1; });
  await own.connect();
  assert.equal(changes, 1);
  await boards.choose('own');
  assert(changes > 1);
});
