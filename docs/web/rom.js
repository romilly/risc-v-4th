// The part of the simulated Pico's ROM that Forth uses, and its flash. rom_pico.fs explains
// the functions. When Forth calls one, JavaScript does its work.

const START = 0x4000;                          // where the functions are in this ROM
const SIZE = 0x4000;
const LOOKUP_POINTER = 0x7df8;                 // the pointer is in the high half of this cell
const RETURN = 0x8067;                         // the instruction that ends every function
const A0 = 10;                                 // the register for the first argument and the result

const FLASH_START = 0x10000000;
const FLASH_SIZE = 0x400000;                   // 4 MB, as on a Pico 2
const SECTOR = 4096;
const [ERASE, WRITE, READ] = [0, 1, 2];        // in bits 16 and 17 of the flags

const BOOT_RANDOM = 16;                        // the flag that asks for it

// Each function has a code of two letters. LOOKUP finds the others.
const FUNCTIONS = ['LOOKUP', 'IF', 'EX', 'FO', 'GS'];
const placeOf = (name) => START + 4 * FUNCTIONS.indexOf(name);

export class Rom {
  constructor(memory, storage) {
    this.memory = memory;
    this.flash = new Flash(storage);
    this.bootRandom = crypto.getRandomValues(new Int32Array(4));       // new each time that it starts
  }

  contains(address) { return address >= START && address < START + SIZE; }

  // Forth only reads the pointer.
  load(address) { return address === LOOKUP_POINTER ? placeOf('LOOKUP') << 16 : 0; }

  // Do the work of a function, and give the instruction that returns from it.
  call(address, registers) {
    const [a, b, c, d] = registers.subarray(A0, A0 + 4);
    switch (FUNCTIONS[(address - START) / 4]) {
      case 'LOOKUP': {
        const name = String.fromCharCode(a & 255, a >> 8);
        registers[A0] = FUNCTIONS.includes(name) ? placeOf(name) : 0;
        break;
      }
      case 'FO': registers[A0] = this.flashOperation((a >> 16) & 3, b, c, d - this.memory.start); break;
      case 'GS': registers[A0] = this.systemInfo(a - this.memory.start, b, c); break;
      default: registers[A0] = 0;              // the flash is always ready
    }
    return RETURN;
  }

  // Fill some memory with facts about the chip, and give the number of cells used. This ROM
  // only knows one: the random number that was made when it started.
  systemInfo(place, cells, flags) {
    const known = flags & BOOT_RANDOM;
    const facts = Int32Array.of(known, ...(known ? this.bootRandom : []));
    if (cells < facts.length) return -1;
    this.memory.bytes.set(new Uint8Array(facts.buffer), place);
    return facts.length;
  }

  // Give 0, or a negative number if something is wrong.
  flashOperation(operation, address, length, place) {
    const from = address - FLASH_START;
    const step = [SECTOR, 256, 1][operation];
    if (from < 0 || from + length > FLASH_SIZE || from % step || length % step) return -1;
    const bytes = this.memory.bytes.subarray(place, place + length);
    try {
      if (operation === ERASE) this.flash.erase(from, length);
      if (operation === WRITE) this.flash.write(from, bytes);
      if (operation === READ) this.flash.read(from, bytes);
      return 0;
    } catch {
      return -1;                               // the browser has no more room
    }
  }
}

// The flash keeps each sector as some text in the browser's storage, so that it is still there
// when the page is loaded again. A sector that is not there has been erased.
class Flash {
  constructor(storage) { this.storage = storage; }

  sector(number) {
    const text = this.storage.getItem(`risc-v-4th flash ${number}`);
    return Uint8Array.from({ length: SECTOR }, (_, place) => text?.charCodeAt(place) ?? 255);
  }

  keep(number, bytes) {
    this.storage.setItem(`risc-v-4th flash ${number}`, String.fromCharCode(...bytes));
  }

  erase(from, length) {
    for (let at = from; at < from + length; at += SECTOR) {
      this.keep(at / SECTOR, new Uint8Array(SECTOR).fill(255));
    }
  }

  // Writing can only change 1s to 0s. This is for one page or more in the same sector.
  write(from, bytes) {
    const sector = this.sector(Math.floor(from / SECTOR));
    bytes.forEach((byte, index) => { sector[(from % SECTOR) + index] &= byte; });
    this.keep(Math.floor(from / SECTOR), sector);
  }

  read(from, bytes) {
    const sector = this.sector(Math.floor(from / SECTOR));
    bytes.set(sector.subarray(from % SECTOR, (from % SECTOR) + bytes.length));
  }
}
