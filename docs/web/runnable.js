// Makes the Forth in a page of documentation runnable.
//
// Each block of code that is marked as Forth becomes a <risc-v-4th> element. It needs the
// words that the blocks before it define, in case the reader has not run those. Where this
// script cannot run, such as on GitHub, the blocks are still there to read.

import { definitions } from './lesson.js';
import './risc-v-4th.js';

const defined = [];

for (const code of document.querySelectorAll('pre > code.language-forth')) {
  const element = document.createElement('risc-v-4th');
  element.value = code.textContent;
  element.needs = defined.join('\n');
  defined.push(definitions(code.textContent));
  code.parentElement.replaceWith(element);
}
