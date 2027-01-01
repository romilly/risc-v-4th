// Draws a chart of the numbers that Forth prints. plot.js finds them, and does the arithmetic.

import { button, make } from './dom.js';
import { chart, csv, MOST_COLUMNS, PlotReader } from './plot.js';

const HEIGHT = 240;
const FEW_ROWS = 40;            // with no more than this, mark each point

// The colours are in an order that colour-blind people can tell apart.
export const PLOT_STYLES = `
.forth-plot { margin: 0.5rem 0 0; padding: 0.5rem; color: #1a2229; background: #fff; border: 1px solid #b9c1c7; border-radius: 6px; font: 0.8rem/1.4 system-ui, sans-serif; }
.forth-plot svg { display: block; width: 100%; height: ${HEIGHT}px; }
.forth-plot text { fill: #56616a; font-size: 12px; font-variant-numeric: tabular-nums; }
.forth-plot .forth-grid { stroke: #e3e7ea; }
.forth-plot .forth-here { stroke: #6c777f; }
.forth-plot polyline { fill: none; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.forth-plot circle { stroke: #fff; stroke-width: 2; }
.forth-plot .forth-under { display: flex; align-items: center; gap: 1rem; }
.forth-plot .forth-key { flex: 1; display: flex; flex-wrap: wrap; gap: 0.2rem 1rem; margin: 0; padding: 0 0.3rem; font-variant-numeric: tabular-nums; }
.forth-plot .forth-key span::before { content: ""; display: inline-block; width: 1rem; height: 3px; margin-right: 0.4rem; vertical-align: middle; background: var(--line); }
`;
const COLOURS = ['#257de0', '#f47230', '#00b894', '#f2a600'];

function shape(name, attributes, text = '') {
  const node = document.createElementNS('http://www.w3.org/2000/svg', name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  node.textContent = text;
  return node;
}

// A chart that is hidden until there are two lines of numbers. Add its node to the page.
export class Plot {
  constructor() {
    this.reader = new PlotReader();
    this.pointer = null;        // how far across the pointer is, or null
    this.isWaiting = false;
    this.node = make('figure', 'forth-plot');
    this.node.hidden = true;
    this.picture = shape('svg', { role: 'img' });
    this.key = make('div', 'forth-key');
    const save = button('save', 'Save the numbers');
    save.addEventListener('click', () => this.save());
    const under = make('figcaption', 'forth-under');
    under.append(this.key, save);
    this.node.append(this.picture, under);
    this.picture.addEventListener('pointermove', (event) => {
      this.pointer = event.clientX - this.picture.getBoundingClientRect().left;
      this.drawSoon();
    });
    this.picture.addEventListener('pointerleave', () => {
      this.pointer = null;
      this.drawSoon();
    });
    new ResizeObserver(() => this.drawSoon()).observe(this.node);
  }

  // Something else is going to run.
  begin() { this.reader.begin(); }

  add(text) { if (this.reader.add(text)) this.drawSoon(); }

  clear() {
    this.reader = new PlotReader();
    this.drawSoon();
  }

  // Give the browser a file to put with its downloads.
  save() {
    const { names, saved } = this.reader;
    const link = make('a');
    link.href = URL.createObjectURL(new Blob([csv(names, saved)], { type: 'text/csv' }));
    link.download = 'forth-numbers.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 60_000);   // after the browser has read it
  }

  // Forth can print hundreds of lines before the browser next changes the screen.
  drawSoon() {
    if (this.isWaiting) return;
    this.isWaiting = true;
    requestAnimationFrame(() => {
      this.isWaiting = false;
      this.draw();
    });
  }

  draw() {
    const { rows, first } = this.reader;
    this.node.hidden = rows.length < 2;
    if (this.node.hidden) return;
    const width = this.picture.clientWidth;
    if (!width) return;         // the page is not showing this part now
    const { left, right, top, bottom, x, y, series } = chart(rows, first, { width, height: HEIGHT });

    const parts = [];
    for (const { value, at } of y) {
      parts.push(shape('line', { class: 'forth-grid', x1: left, x2: right, y1: at, y2: at }));
      parts.push(shape('text', { x: left - 8, y: at + 4, 'text-anchor': 'end' }, value));
    }
    for (const { value, at } of x) {
      parts.push(shape('text', { x: at, y: bottom + 18, 'text-anchor': 'middle' }, value));
    }
    const row = this.rowAt(left, right);
    if (row !== null) {
      const at = series[0][row][0];
      parts.push(shape('line', { class: 'forth-here', x1: at, x2: at, y1: top, y2: bottom }));
    }
    series.forEach((points, i) => {
      parts.push(shape('polyline', { points: points.join(' '), stroke: COLOURS[i] }));
      const marked = rows.length <= FEW_ROWS ? points : points.filter((_, each) => each === row);
      for (const [cx, cy] of marked) parts.push(shape('circle', { cx, cy, r: 4, fill: COLOURS[i] }));
    });
    this.picture.replaceChildren(...parts);
    this.picture.setAttribute('aria-label', `A chart of ${rows.length} lines of numbers`);
    this.describe(row ?? rows.length - 1);
  }

  // Which row the pointer is nearest to, or null if it is somewhere else.
  rowAt(left, right) {
    if (this.pointer === null) return null;
    const last = this.reader.rows.length - 1;
    return Math.max(0, Math.min(last, Math.round(((this.pointer - left) / (right - left)) * last)));
  }

  // Say what the numbers in one line are. This is also the key to the colours.
  describe(row) {
    const { rows, first, names } = this.reader;
    const numbers = rows[row].slice(0, MOST_COLUMNS).map((number, i) => {
      const part = make('span', '', names ? `${names[i]} ${number}` : String(number));
      part.style.setProperty('--line', COLOURS[i]);
      return part;
    });
    this.key.replaceChildren(`Line ${first + row}:`, ...numbers);
    if (rows[row].length > MOST_COLUMNS) this.key.append(`Only the first ${MOST_COLUMNS} columns are drawn.`);
  }
}
