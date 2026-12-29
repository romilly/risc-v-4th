// Says what the page is doing, or what it is waiting for.

export function describe({ isConnected, isWorking, isSlow, demo, reason, version }) {
  if (!isConnected) {
    const next = demo ? `Click Connect, so that you can play ${demo}.` : '';
    return `${reason || 'Not connected.'} ${next}`.trim();
  }
  if (isSlow) {
    return 'Forth has not finished. Click Stop to stop the program. If that does nothing, '
      + 'check the wires, or load Forth again.';
  }
  if (isWorking) return 'Waiting for Forth...';
  if (demo) return `${demo} is ready to play.`;
  return version ? `Connected. The version of Forth is ${version}.` : 'Connected.';
}
