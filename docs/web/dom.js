// Makes the parts of the elements for lessons.

export function make(tag, className = '', text = '') {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.textContent = text;
  return node;
}

export function button(name, text) {
  const node = make('button', '', text);
  node.type = 'button';
  node.name = name;
  return node;
}

// Remove blank lines at each end, and the spaces that every line begins with.
export function tidy(text) {
  const lines = text.replace(/^(\s*\n)+/, '').trimEnd().split('\n');
  const indents = lines.filter((line) => line.trim()).map((line) => line.match(/^\s*/)[0].length);
  const indent = Math.min(...indents);
  return indents.length ? lines.map((line) => line.slice(indent)).join('\n') : '';
}
