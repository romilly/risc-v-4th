// Plotting: finding lines of numbers in what Forth prints, and working out where to draw them.

import assert from 'node:assert/strict';
import { test } from 'node:test';
import { chart, csv, MOST_ROWS, MOST_SAVED, PlotReader, ticks } from '../../docs/web/plot.js';
import { withForth } from './qemu_link.mjs';

function rowsIn(...pieces) {
  const reader = new PlotReader();
  for (const piece of pieces) reader.add(piece);
  return reader.rows;
}

test('reads lines of numbers separated by commas', () => {
  assert.deepEqual(rowsIn('1,2\n', '-3 , 4.5 \n  6,7e2\n'), [[1, 2], [-3, 4.5], [6, 700]]);
});

test('a comma at the end is allowed, so that a line can have only one number', () => {
  assert.deepEqual(rowsIn('1 ,\n2 ,\n'), [[1], [2]]);
});

test('ignores everything else', () => {
  assert.deepEqual(rowsIn('ok\n12\n1 2 3\nDice, 6\n1,,2\n,\n\n1, 2 ok\n'), [[1, 2]]);
});

test('waits for the end of a line that arrives in pieces', () => {
  assert.deepEqual(rowsIn('1, ', '2'), []);
  assert.deepEqual(rowsIn('1, ', '2', '3\n'), [[1, 23]]);
});

test('a line with more or fewer numbers begins a new chart', () => {
  assert.deepEqual(rowsIn('1,2\n3,4\n5,\n'), [[5]]);
});

test('a new run replaces the chart, but only when it has numbers', () => {
  const reader = new PlotReader();
  reader.add('1,2\n3, ');
  reader.begin();
  reader.add('ok\n');
  assert.deepEqual(reader.rows, [[1, 2]]);
  reader.add('5,6\n7,8\n');
  assert.deepEqual(reader.rows, [[5, 6], [7, 8]]);
});

test('keeps the latest lines, and remembers their numbers', () => {
  const reader = new PlotReader();
  for (let i = 1; i <= MOST_ROWS + 10; i += 1) reader.add(`${i},\n`);
  assert.equal(reader.rows.length, MOST_ROWS);
  assert.equal(reader.first, 11);
  assert.deepEqual(reader.rows[0], [11]);
});

function read(text) {
  const reader = new PlotReader();
  reader.add(text);
  return reader;
}

test('a line of words just before the numbers names the columns', () => {
  assert.deepEqual(read('temperature , wind speed\n21 , 4\n22 , 5\n').names, ['temperature', 'wind speed']);
  assert.deepEqual(read('rolls ,\n21 ,\n').names, ['rolls']);
  assert.equal(read('21 , 4\n').names, null);
});

test('the names may be printed by a line of their own, so that ok comes next', () => {
  assert.deepEqual(read('a , b\nok\n1 , 2\n').names, ['a', 'b']);
  assert.deepEqual(read('a , b ok\n\n1 , 2\n').names, ['a', 'b']);
  const reader = read('a , b\nok\n');
  reader.begin();
  reader.add('1 , 2\n');
  assert.deepEqual(reader.names, ['a', 'b']);
});

test('other words are not names', () => {
  for (const text of ['a , b , c\n', 'a\n', 'a , , b\n', 'a , b\nStarting\n']) {
    assert.equal(read(`${text}1 , 2\n`).names, null, text);
  }
});

test('words that do not fit the columns leave the chart alone', () => {
  const reader = read('a , b\n1 , 2\nhot, dry, and windy\n3 , 4\n');
  assert.deepEqual(reader.rows, [[1, 2], [3, 4]]);
  assert.deepEqual(reader.names, ['a', 'b']);
});

test('new names begin a new chart, and a chart without names forgets the old ones', () => {
  const reader = read('a , b\n1 , 2\nc , d\n3 , 4\n');
  assert.deepEqual(reader.rows, [[3, 4]]);
  assert.deepEqual(reader.names, ['c', 'd']);
  reader.begin();
  reader.add('5 , 6\n');
  assert.equal(reader.names, null);
});

test('every line is kept for saving, up to a limit', () => {
  const reader = new PlotReader();
  for (let i = 1; i <= MOST_ROWS * 3; i += 1) reader.add(`${i},\n`);
  assert.equal(reader.saved.length, MOST_ROWS * 3);
  for (let i = MOST_ROWS * 3 + 1; i <= MOST_SAVED + 1; i += 1) reader.add(`${i},\n`);
  assert(reader.saved.length <= MOST_SAVED && reader.saved.length > MOST_SAVED / 2);
  assert.deepEqual(reader.saved.at(-1), [MOST_SAVED + 1]);
  assert.equal(reader.first + reader.rows.length - 1, MOST_SAVED + 1);
});

test('numbers are saved as a spreadsheet expects', () => {
  assert.equal(csv(['time', 'a "b" c'], [[1, -2.5], [3, 4]]), 'time,"a ""b"" c"\r\n1,-2.5\r\n3,4\r\n');
  assert.equal(csv(null, [[1], [2]]), '1\r\n2\r\n');
});

test('reads what Forth prints', async () => {
  await withForth(async (forth) => {
    const reader = new PlotReader();
    await forth.typeLine(': squares 4 1 do i . ." ," i dup * . cr loop ;');
    await forth.typeLine('squares', (text) => reader.add(text));
    assert.deepEqual(reader.rows, [[1, 1], [2, 4], [3, 9]]);
  });
});

test('ticks are round numbers that reach past the data', () => {
  assert.deepEqual(ticks(0, 100), [0, 20, 40, 60, 80, 100]);
  assert.deepEqual(ticks(-3, 17), [-5, 0, 5, 10, 15, 20]);
  assert.deepEqual(ticks(0.1, 0.3), [0.1, 0.15, 0.2, 0.25, 0.3]);
});

test('numbers that never change still have a scale', () => {
  const scale = ticks(7, 7);
  assert(scale[0] < 7 && scale.at(-1) > 7);
  assert(ticks(-2147483648, 2147483647).length < 10);
  assert(ticks(1e300, 1e300).every(Number.isFinite));
});

test('the chart fits in its space, with larger numbers higher up', () => {
  const size = { width: 600, height: 240 };
  const { series, x, y } = chart([[0, 10], [5, 10], [10, 0]], 1, size);
  assert.equal(series.length, 2);
  const [first] = series;
  assert(first[0][0] < first[1][0] && first[1][0] < first[2][0]);
  assert(first[0][1] > first[1][1] && first[1][1] > first[2][1]);
  for (const [across, down] of series.flat()) {
    assert(across >= 0 && across <= size.width && down >= 0 && down <= size.height);
  }
  assert.deepEqual(x.map(({ value }) => value), [1, 2, 3]);
  assert.equal(y.at(-1).value, 10);
});

test('the line numbers below the chart are whole, and inside it', () => {
  const rows = Array.from({ length: 50 }, (_, i) => [i]);
  const { x } = chart(rows, 11, { width: 600, height: 240 });
  assert(x.length > 2 && x.length < 12);
  for (const { value } of x) assert(Number.isInteger(value) && value >= 11 && value <= 60);
});

test('only the first four columns are drawn', () => {
  assert.equal(chart([[1, 2, 3, 4, 5], [1, 2, 3, 4, 5]], 1, { width: 600, height: 240 }).series.length, 4);
});
