// The boards that a page can use: a simulated one, and the reader's own. All the Forth on
// the page uses the same one.

import { Connection } from './connection.js';
import { SimulatedLink, simulatedSerial } from './simulated_link.js';

export class Boards {
  // Each connection has a name. The page begins with the first one.
  constructor(connections) {
    this.connections = connections;
    [this.name] = Object.keys(connections);
    this.listeners = [];
    for (const connection of Object.values(connections)) connection.onChange(() => this.tell());
  }

  get connection() { return this.connections[this.name]; }

  // listener() is called when the page uses another board, or its connection changes.
  onChange(listener) { this.listeners.push(listener); }

  tell() { for (const listener of this.listeners) listener(); }

  async choose(name) {
    await this.connection.disconnect();
    this.name = name;
    this.tell();
  }
}

export function usualBoards() {
  return new Boards({
    simulated: new Connection(simulatedSerial, { makeLink: () => new SimulatedLink() }),
    own: new Connection(navigator.serial),
  });
}
