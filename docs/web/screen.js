// Adds text to a screen that is made of pieces, as a terminal would. Backspace removes the
// character before it, but never goes back past the beginning of a line.

const BACKSPACE = '\b';

// make(text) makes a new piece for the screen, such as a span.
export function addText(screen, text, make) {
  for (const part of text.split(/(\x08)/)) {
    if (part === BACKSPACE) removeLastCharacter(screen);
    else if (part) screen.append(make(part));
  }
}

function removeLastCharacter(screen) {
  const last = screen.lastChild;
  if (!last || last.textContent.endsWith('\n')) return;
  last.textContent = last.textContent.slice(0, -1);
  if (!last.textContent) last.remove();
}
