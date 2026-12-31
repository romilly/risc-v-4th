// Animates the Forth in a page of documentation. runnable.js is like this, but for running it.
//
// Each block of code that is marked as Forth becomes a <forth-animator> element. Where this
// script cannot run, such as on GitHub, the blocks are still there to read.

import './forth-animator.js';

for (const code of document.querySelectorAll('pre > code.language-forth')) {
  const element = document.createElement('forth-animator');
  element.value = code.textContent;
  code.parentElement.replaceWith(element);
}
