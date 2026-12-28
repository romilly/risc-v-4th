// A connection to a board, through a serial port that the browser has opened.

export class SerialLink {
  constructor(port) {
    this.port = port;
    this.onData = () => {};   // called with the bytes that arrive
    this.onLost = () => {};   // called if the connection ends by itself
  }

  async open() {
    try {
      await this.port.open({ baudRate: 115200 });
    } catch (problem) {
      throw new Error(`The port did not open. Is another program, such as tio, using it? ${problem.message}`);
    }
    this.writer = this.port.writable.getWriter();
    this.receiving = this.receive();
  }

  async receive() {
    // Noise on the wire ends a reader with an error, but the port then offers a new one.
    while (this.port.readable && !this.isClosing) {
      this.reader = this.port.readable.getReader();
      try {
        for (;;) {
          const { value, done } = await this.reader.read();
          if (done) break;
          this.onData(value);
        }
        break;
      } catch (problem) {
        console.warn('Problem on the serial port:', problem);
      } finally {
        this.reader.releaseLock();
      }
    }
    if (!this.isClosing) this.onLost();
  }

  async send(text) { await this.writer.write(new TextEncoder().encode(text)); }

  // Let the port go, so that another program can use it.
  async close() {
    this.isClosing = true;
    await this.reader.cancel().catch(() => {});
    await this.receiving;
    this.writer.releaseLock();
    await this.port.close();
  }
}
