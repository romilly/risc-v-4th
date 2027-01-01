// Finds lines of numbers in what Forth prints, and works out how to draw them as a chart.
// forth-plot.js does the drawing.
//
// A line of numbers has a comma between them, such as 12 , 34. One number needs a comma after
// it, so that a program that only prints numbers does not become a chart by accident. Just
// before the numbers, a line such as temperature , humidity gives the columns names.

const NUMBER = '-?\\d+(?:\\.\\d*)?(?:[eE][+-]?\\d+)?';
// Forth may say ok at the end.
const ROW = new RegExp(`^\\s*${NUMBER}(?:\\s*,\\s*${NUMBER})*\\s*(,?)\\s*(?:ok)?\\s*$`);

// More than this would be too close together to see, and a program may never stop.
export const MOST_ROWS = 500;
// All of these can be saved in a file.
export const MOST_SAVED = 100_000;
const LONGEST_LINE = 1000;

function numbersIn(line) {
  if (!line.includes(',') || !ROW.test(line)) return null;
  const numbers = line.match(new RegExp(NUMBER, 'g')).map(Number);
  return numbers.every(Number.isFinite) ? numbers : null;
}

// A line of words with commas between them may name the columns. Return the names, or null.
function namesIn(line) {
  const parts = line.replace(/\s*\bok\s*$/, '').split(',').map((part) => part.trim());
  if (parts.length < 2) return null;
  if (parts.at(-1) === '') parts.pop();         // one name needs a comma after it, as one number does
  return parts.every((part) => part !== '') ? parts : null;
}

export class PlotReader {
  saved = [];                   // one list of numbers for each line of this chart
  count = 0;                    // how many lines there have been, with any that were too old to keep
  names = null;                 // of the columns
  nextNames = null;             // names that have no numbers yet
  partial = '';                 // a line that has not ended yet
  isNew = false;

  // The rows to draw, and the line number of the first of them.
  get rows() { return this.saved.slice(-MOST_ROWS); }
  get first() { return this.count - Math.min(this.saved.length, MOST_ROWS) + 1; }

  // Something else is going to run. Keep the chart until there are numbers for another.
  begin() {
    this.partial = '';
    this.isNew = true;
  }

  // Read some more text. Return whether there are more rows.
  add(text) {
    const before = this.count;
    const lines = (this.partial + text).split('\n');
    this.partial = lines.pop().slice(0, LONGEST_LINE);
    for (const line of lines) this.addLine(line);
    return this.count !== before;
  }

  addLine(line) {
    const numbers = numbersIn(line);
    if (numbers) this.addRow(numbers);
    else if (!/^\s*(?:ok)?\s*$/.test(line)) this.nextNames = namesIn(line);
  }

  addRow(row) {
    const names = this.nextNames?.length === row.length ? this.nextNames : null;
    this.nextNames = null;
    if (this.isNew || names || row.length !== this.saved[0]?.length) {
      this.saved = [];
      this.count = 0;
      this.names = names;
      this.isNew = false;
    }
    this.saved.push(row);
    this.count += 1;
    // Taking out many at once is much quicker than one each time.
    if (this.saved.length > MOST_SAVED) this.saved.splice(0, MOST_SAVED / 10);
  }
}

// Return the text of a file for a spreadsheet: lines of values with commas between them.
export function csv(names, rows) {
  const quoted = names?.map((name) => (name.includes('"') ? `"${name.replaceAll('"', '""')}"` : name));
  return [...(quoted ? [quoted] : []), ...rows].map((row) => `${row.join(',')}\r\n`).join('');
}

// Return a round number, 1, 2 or 5 times a power of ten, that divides a distance into a few steps.
function roundStep(distance, steps) {
  const rough = distance / steps;
  const power = 10 ** Math.floor(Math.log10(rough));
  return power * ([1, 2, 5].find((each) => each * power >= rough * 0.999) ?? 10);
}

// Arithmetic with fractions is not exact, so leave out the last few digits.
const tidy = (number) => Number(number.toPrecision(12));

// Return round numbers for a scale, from just below the lowest to just above the highest.
export function ticks(lowest, highest) {
  if (lowest === highest) {
    const margin = Math.abs(lowest) / 10 || 1;
    return ticks(lowest - margin, highest + margin);
  }
  const step = roundStep(highest - lowest, 5);
  const from = Math.floor(tidy(lowest / step));
  const to = Math.ceil(tidy(highest / step));
  return Array.from({ length: to - from + 1 }, (_, i) => tidy((from + i) * step));
}

export const MOST_COLUMNS = 4;  // more colours than this are hard to tell apart
const LETTER = 7.5;             // the width of a digit in the scale

// Work out a chart of at least two rows. Each series is a list of points, [across, down].
// x and y are the numbers on the scales, and where they go.
export function chart(rows, first, { width, height }) {
  const columns = Math.min(rows[0].length, MOST_COLUMNS);
  const drawn = rows.map((row) => row.slice(0, columns));
  const all = drawn.flat();
  const scale = ticks(Math.min(...all), Math.max(...all));
  const left = Math.max(...scale.map((value) => String(value).length)) * LETTER + 14;
  const right = width - 14;
  const top = 12;
  const bottom = height - 26;

  const across = (i) => left + (i * (right - left)) / (rows.length - 1);
  const lowest = scale[0];
  const down = (value) => bottom - ((value - lowest) * (bottom - top)) / (scale.at(-1) - lowest);

  const last = first + rows.length - 1;
  const step = Math.max(1, roundStep(rows.length - 1, Math.max(2, Math.min(8, (right - left) / 60))));
  const x = [];
  for (let value = Math.ceil(first / step) * step; value <= last; value += step) {
    x.push({ value, at: across(value - first) });
  }
  return {
    left, right, top, bottom, x,
    y: scale.map((value) => ({ value, at: down(value) })),
    series: Array.from({ length: columns }, (_, c) => drawn.map((row, i) => [across(i), down(row[c])])),
  };
}
