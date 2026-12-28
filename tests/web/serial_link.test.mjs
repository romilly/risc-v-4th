import assert from 'node:assert/strict';
import { test } from 'node:test';
import { SerialLink } from '../../docs/web/serial_link.js';

// A pretend serial port, which sends back everything that it receives.
class EchoPort {
  async open(options) {
    this.options = options;
    const { readable, writable } = new TransformStream();
    this.readable = readable;
    this.writable = writable;
  }

  async close() {
    assert(!this.readable.locked && !this.writable.locked, 'a real port would refuse to close');
    this.closed = true;
  }
}

test('sends and receives, then lets the port go', async () => {
  const port = new EchoPort();
  const link = new SerialLink(port);
  await link.open();
  assert.equal(port.options.baudRate, 115200);
  const heard = new Promise((resolve) => { link.onData = resolve; });
  await link.send('hello');
  assert.equal(new TextDecoder().decode(await heard), 'hello');
  await link.close();
  assert(port.closed);
});

test('asks about other programs if the port does not open', async () => {
  const link = new SerialLink({ open: async () => { throw new Error('Failed to open'); } });
  await assert.rejects(link.open(), /another program/);
});
