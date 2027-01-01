// Says what the page is doing, or what it is waiting for.

// Is a board's version of Forth, such as 0.2.21, older than the oldest that a page can use?
// The version is empty if nobody knows it, and the oldest is empty if the page does not say.
export function tooOld(version, oldest) {
  if (!version || !oldest) return false;
  if (version.startsWith('older than')) return true;    // before Forth could say what it is
  const [has, wants] = [version, oldest].map((text) => text.split('.').map(Number));
  const at = wants.findIndex((number, place) => number !== has[place]);
  return at >= 0 && has[at] < wants[at];
}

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
