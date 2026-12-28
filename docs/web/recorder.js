// Records this browser tab as a video. The browser asks the user for permission.

export class Recorder {
  async askPermission() {
    this.stream = await navigator.mediaDevices.getDisplayMedia({
      video: { frameRate: 30 },
      audio: false,
      preferCurrentTab: true,     // only some browsers know this one
    });
  }

  async start() {
    // Let the browser draw the page first, or the video begins with what was there before.
    for (let frame = 0; frame < 3; frame += 1) await new Promise(requestAnimationFrame);
    this.pieces = [];
    this.recorder = new MediaRecorder(this.stream, { videoBitsPerSecond: 8_000_000 });
    this.recorder.ondataavailable = ({ data }) => this.pieces.push(data);
    this.finished = new Promise((resolve) => { this.recorder.onstop = resolve; });
    this.recorder.start();
  }

  // Return the video, as a file that can be saved.
  async stop() {
    // The user may have ended the recording already, with the browser's own button.
    if (this.recorder.state !== 'inactive') this.recorder.stop();
    await this.finished;
    for (const track of this.stream.getTracks()) track.stop();
    return new Blob(this.pieces, { type: this.recorder.mimeType });
  }
}
