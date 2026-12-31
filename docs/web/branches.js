// Works out where the branches and loops in a definition go, for animation.js.
//
// The kernel has four words that can jump. IF, UNTIL and the rest are made from these:
//   BRANCH     always jumps
//   0BRANCH    takes a number from the stack, and jumps if it is 0
//   (+LOOP)    adds a number from the stack to the count, and jumps back unless the loop ends
//   LEAVE      jumps to the end of the loop
// (DO) begins a loop. It is followed by the address of the end, but it does not jump.

const JUMPS = ['BRANCH', '0BRANCH', '(+LOOP)'];
const LOWEST = -(2 ** 31);

// SEE shows an address after a branch. Return the steps without it, but with what kind of
// step each one is, and the arrows: which step each is from and to, and which lane it is in.
export function findArrows(steps) {
  const places = new Map(steps.map(({ address }, index) => [address, index]));
  const found = steps.map((step) => {
    const [, kind, target] = step.text.match(/^(BRANCH|0BRANCH|\(\+LOOP\)|\(DO\)) ([0-9A-F]{8})$/) ?? [];
    if (kind) return { ...step, text: kind, kind, target: parseInt(target, 16) };
    return { ...step, kind: step.text === 'LEAVE' ? 'LEAVE' : '' };
  });
  const arrows = [];
  for (const [from, { kind, target }] of found.entries()) {
    const to = places.get(kind === 'LEAVE' ? endOfLoop(found, from) : target);
    if (to !== undefined && kind !== '(DO)') arrows.push({ from, to });
  }
  chooseLanes(arrows);
  return { steps: found, arrows };
}

// The address of the end of the innermost loop that this step is in.
function endOfLoop(steps, index) {
  const { address } = steps[index];
  return steps.slice(0, index).findLast(({ kind, target }) => kind === '(DO)' && target > address)?.target;
}

// Arrows are drawn beside the steps, in lanes. Lane 0 is the nearest. Put short arrows in
// first, so that long ones go round them.
function chooseLanes(arrows) {
  const lanes = [];
  const ends = ({ from, to }) => [Math.min(from, to), Math.max(from, to)];
  const length = ({ from, to }) => Math.abs(from - to);
  for (const arrow of [...arrows].sort((one, other) => length(one) - length(other))) {
    const [low, high] = ends(arrow);
    const isFree = (lane) => lane.every((other) => high < ends(other)[0] || ends(other)[1] < low);
    let number = lanes.findIndex(isFree);
    if (number < 0) number = lanes.push([]) - 1;
    lanes[number].push(arrow);
    arrow.lane = number;
  }
}

// What will this step do? Return whether it will jump, and why, in words. Return null if it
// is not a kind that jumps.
export function predict(kind, stack, returnStack) {
  if (kind === 'LEAVE') return { willJump: true, note: 'It jumps to the end of the loop.' };
  if (!JUMPS.includes(kind)) return null;
  if (kind === 'BRANCH') return { willJump: true, note: 'It always jumps.' };
  const top = stack.at(-1);
  if (kind === '0BRANCH') {
    return top === 0
      ? { willJump: true, note: 'The top of the stack is 0, so it will jump.' }
      : { willJump: false, note: 'The top of the stack is not 0, so it will not jump.' };
  }
  const [limit, count] = returnStack.slice(-2);
  const willJump = !endsLoop(limit, count, top);
  const what = willJump ? 'it will go round again' : 'the loop ends';
  return { willJump, note: `The count will be ${(count + top) | 0}, so ${what}.` };
}

// A loop ends when the count goes past the place between LIMIT - 1 and LIMIT, in either
// direction. Move that place to where 32-bit numbers go from the highest to the lowest. Then
// the loop ends if the addition would overflow.
function endsLoop(limit, count, step) {
  const moved = (count - limit + LOWEST) | 0;
  return moved + step !== ((moved + step) | 0);
}
