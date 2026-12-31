// A simulated 32-bit RISC-V processor. It carries out the instructions that our Forth uses:
// the basic ones, multiplication and division, and those that deal with interrupts.
//
// The names come from "The RISC-V Instruction Set Manual". An instruction is 32 bits. Its
// lowest 7 bits are the opcode, which says what kind it is. The others say which registers
// it uses, and may hold a small number, called an immediate.

const LOAD = 0x03;
const FENCE = 0x0f;
const OP_IMM = 0x13;            // arithmetic with a register and an immediate
const AUIPC = 0x17;
const STORE = 0x23;
const OP = 0x33;                // arithmetic with two registers
const LUI = 0x37;
const BRANCH = 0x63;
const JALR = 0x67;
const JAL = 0x6f;
const SYSTEM = 0x73;

// Control registers
const MSTATUS = 0x300;
const MIE = 0x304;              // which kinds of interrupt are wanted
const MTVEC = 0x305;            // where to go for a trap
const MEPC = 0x341;             // where the trap happened
const MCAUSE = 0x342;
const MTVAL = 0x343;
const MEINEXT = 0xbe4;           // which device wants something? Only the RP2350 has this

const INTERRUPTS_ON = 0x8;      // in MSTATUS
const WERE_ON = 0x80;           // in MSTATUS, what it was before the trap
const MACHINE_MODE = 0x1800;    // in MSTATUS

const MRET = 0x30200073;

// Kinds of trap
export const NO_SUCH_INSTRUCTION = 2;
export const TIMER = 7;         // as an interrupt
export const OUTSIDE = 11;      // as an interrupt

// How many instructions to carry out before looking for an interrupt again.
const BETWEEN_INTERRUPTS = 200;

// Something that the processor cannot do. Forth reports it.
export class Trap extends Error {
  constructor(cause, value = 0) {
    super(`trap ${cause}`);
    this.cause = cause;
    this.value = value;
  }
}

export class Processor {
  // memory has fetch(address), load(address, kind) and store(address, value, kind). It also
  // has interrupts(), which returns a bit for each kind of interrupt that is waiting, and
  // nextInterrupt(), which says which device to deal with.
  constructor(memory, start) {
    this.memory = memory;
    this.x = new Int32Array(32);      // the registers. x[0] is always 0
    this.control = new Int32Array(4096);
    this.pc = start | 0;              // the address of the next instruction
    this.count = 0;                   // how many instructions have been carried out
  }

  wants(interrupt) { return Boolean(this.control[MIE] & (1 << interrupt)); }

  get allowsInterrupts() { return Boolean(this.control[MSTATUS] & INTERRUPTS_ON); }

  // Carry out some instructions. If there is a place to stop, return true on reaching it.
  run(instructions, place = null) {
    const end = this.count + instructions;
    while (this.count < end) {
      // After stopping, leave that place before looking for an interrupt. Otherwise, coming
      // back from the interrupt would look like reaching the place again.
      const isLeaving = this.pc === place;
      if (!isLeaving) this.takeInterrupt();
      const pause = this.count + (isLeaving ? 1 : BETWEEN_INTERRUPTS);
      try {
        while (this.count < pause) {
          this.count += 1;
          this.step();
          if (this.pc === place) return true;
        }
      } catch (problem) {
        if (!(problem instanceof Trap)) throw problem;
        this.trap(problem.cause, problem.value);
      }
    }
    return false;
  }

  takeInterrupt() {
    if (!this.allowsInterrupts) return;
    const waiting = this.memory.interrupts() & this.control[MIE];
    // The highest bit of the cause says that it is an interrupt.
    if (waiting & (1 << OUTSIDE)) this.trap(0x80000000 | OUTSIDE);
    else if (waiting & (1 << TIMER)) this.trap(0x80000000 | TIMER);
  }

  // Leave the program, and go to the code that deals with traps, without interrupts.
  trap(cause, value = 0) {
    const { control } = this;
    control[MEPC] = this.pc;
    control[MCAUSE] = cause;
    control[MTVAL] = value;
    const wereOn = control[MSTATUS] & INTERRUPTS_ON ? WERE_ON : 0;
    control[MSTATUS] = MACHINE_MODE | wereOn;
    this.pc = control[MTVEC] & ~3;
  }

  // Go back to the program that the trap interrupted.
  returnFromTrap() {
    const { control } = this;
    const wereOn = control[MSTATUS] & WERE_ON ? INTERRUPTS_ON : 0;
    control[MSTATUS] = MACHINE_MODE | WERE_ON | wereOn;
    this.pc = control[MEPC];
    this.takeInterrupt();
  }

  // Carry out one instruction. If it throws a Trap, nothing has changed.
  step() {
    const { x, pc, memory } = this;
    const instruction = memory.fetch(pc);
    const to = (instruction >> 7) & 31;                  // the register for the result
    const kind = (instruction >> 12) & 7;
    const a = x[(instruction >> 15) & 31];
    const b = x[(instruction >> 20) & 31];
    const immediate = instruction >> 20;                 // with its sign
    let next = (pc + 4) | 0;
    let result;

    switch (instruction & 127) {
      case OP_IMM:
        // Only a right shift has a second form, which keeps the sign.
        result = calculate(kind, a, immediate, kind === 5 && Boolean(instruction & 0x40000000));
        break;
      case OP:
        result = instruction >>> 25 === 1
          ? multiplyOrDivide(kind, a, b)
          : calculate(kind, a, b, Boolean(instruction & 0x40000000));
        break;
      case LOAD:
        result = memory.load((a + immediate) | 0, kind);
        break;
      case STORE:
        memory.store((a + ((instruction >> 25) << 5 | to)) | 0, b, kind);
        this.pc = next;
        return;
      case BRANCH:
        this.pc = isTrue(kind, a, b) ? (pc + branchDistance(instruction)) | 0 : next;
        return;
      case JAL:
        result = next;
        next = (pc + jumpDistance(instruction)) | 0;
        break;
      case JALR:
        result = next;
        next = (a + immediate) & ~1;
        break;
      case LUI:
        result = instruction & ~4095;
        break;
      case AUIPC:
        result = pc + (instruction & ~4095);
        break;
      case FENCE:                                        // memory is always up to date
        this.pc = next;
        return;
      case SYSTEM:
        this.system(instruction, kind, to, a);
        return;
      default:
        throw new Trap(NO_SUCH_INSTRUCTION, instruction);
    }
    if (to) x[to] = result;
    this.pc = next;
  }

  // Read and change a control register, or return from a trap.
  system(instruction, kind, to, a) {
    if (instruction === MRET) {
      this.returnFromTrap();
      return;
    }
    const register = instruction >>> 20;
    const from = (instruction >> 15) & 31;
    const value = kind & 4 ? from : a;                   // FROM can be a small number itself
    const before = register === MEINEXT ? this.memory.nextInterrupt() : this.control[register];
    switch (kind & 3) {
      case 1: this.control[register] = value; break;
      case 2: this.control[register] = before | value; break;
      case 3: this.control[register] = before & ~value; break;
      default: throw new Trap(NO_SUCH_INSTRUCTION, instruction);
    }
    if (to) this.x[to] = before;
    this.pc = (this.pc + 4) | 0;
    this.takeInterrupt();                                // this may have turned them on
  }
}

// JavaScript's numbers have a sign if they come from "| 0", and none after ">>> 0".

// OTHER chooses the second form: subtract instead of add, or a shift that keeps the sign.
function calculate(kind, a, b, other) {
  switch (kind) {
    case 0: return other ? a - b : a + b;
    case 1: return a << (b & 31);
    case 2: return a < b ? 1 : 0;
    case 3: return (a >>> 0) < (b >>> 0) ? 1 : 0;
    case 4: return a ^ b;
    case 5: return other ? a >> (b & 31) : a >>> (b & 31);
    case 6: return a | b;
    default: return a & b;
  }
}

// A product can have 64 bits, which is too many for an ordinary number. Dividing by 0 gives
// all ones, and does not cause a trap.
function multiplyOrDivide(kind, a, b) {
  const [ua, ub] = [a >>> 0, b >>> 0];
  switch (kind) {
    case 0: return Math.imul(a, b);
    case 1: return highHalf(a, b);
    case 2: return highHalf(a, ub);
    case 3: return highHalf(ua, ub);
    case 4: return b === 0 ? -1 : a / b;
    case 5: return b === 0 ? -1 : Math.floor(ua / ub);
    case 6: return b === 0 ? a : a % b;
    default: return b === 0 ? a : ua % ub;
  }
}

function highHalf(a, b) { return Number((BigInt(a) * BigInt(b)) >> 32n); }

function isTrue(kind, a, b) {
  switch (kind) {
    case 0: return a === b;
    case 1: return a !== b;
    case 4: return a < b;
    case 5: return a >= b;
    case 6: return (a >>> 0) < (b >>> 0);
    case 7: return (a >>> 0) >= (b >>> 0);
    default: throw new Trap(NO_SUCH_INSTRUCTION);
  }
}

// The bits of these two distances are in a strange order, which makes real chips simpler.

function branchDistance(instruction) {
  return (instruction >> 31) << 12
    | ((instruction >> 7) & 1) << 11
    | ((instruction >> 25) & 63) << 5
    | ((instruction >> 8) & 15) << 1;
}

function jumpDistance(instruction) {
  return (instruction >> 31) << 20
    | (instruction & 0xff000)
    | ((instruction >> 20) & 1) << 11
    | ((instruction >> 21) & 1023) << 1;
}
