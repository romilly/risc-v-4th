// Takes one step after another, with a wait between them, until there are no more.

export class Player {
  // step() takes a step, and returns whether there are more. The delay is in milliseconds.
  constructor(step, delay) {
    this.step = step;
    this.currentDelay = delay;
    this.isPlaying = false;
    this.wake = () => {};       // ends the wait, to look at what has changed
    this.playing = null;        // what play() returned, until it ends
  }

  get delay() { return this.currentDelay; }

  set delay(delay) {
    this.currentDelay = delay;
    this.wake();
  }

  // This ends after the last step, or after a pause.
  play() {
    this.isPlaying = true;
    // After a pause, the last step may not have finished yet. Then just carry on.
    this.playing ??= this.takeSteps().finally(() => { this.playing = null; });
    return this.playing;
  }

  pause() {
    this.isPlaying = false;
    this.wake();
  }

  async takeSteps() {
    while (this.isPlaying) {
      if (!(await this.step())) this.isPlaying = false;
      await this.wait();
    }
  }

  async wait() {
    const start = performance.now();
    while (this.isPlaying) {
      const left = start + this.delay - performance.now();
      if (left <= 0) return;
      let timer;
      await new Promise((resolve) => {
        this.wake = resolve;
        timer = setTimeout(resolve, left);
      });
      clearTimeout(timer);
    }
  }
}
