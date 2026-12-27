# A bootstrapped Forth for RISC-V: project brief

Draft, 27 December 2026. **The open decisions below are not settled.** Each has a recommendation, and Romilly decides.

## Purpose

Build a Forth that runs on the RISC-V cores of an RP2350 and can rebuild itself, including its own machine code.

## Agreed so far

- The first kernel is built on a PC with the GNU assembler.
- That kernel then *metacompiles* its own source: Forth, running on the target, builds a new Forth.
- The test of the bootstrap is that the second and third generations are identical.
- "Bootstrapped" includes the primitives, the words written in assembly language. In the end they are assembled by an assembler written in Forth.
- That assembler is a later milestone. An interactive Forth under QEMU and on the board comes first.
- **Threading is indirect** (decision 1).
- **The first kernel's high-level words are written by hand,** as lists of addresses (decision 3).
- Eventually, a bare-metal Forth with 32-bit cells should also run on a Mango Pi. See [the Mango Pi](#the-mango-pi).

## Assumed from COIL

These have not been discussed for this project. Please correct any that are wrong.

- It is educational: a student should be able to read all of it. **When readability and speed conflict, readability wins.**
- The first target is the Hazard3 cores (RV32), without compressed instructions, so every instruction is 4 bytes.
- Most testing is under QEMU. The board is needed only for hardware work.
- Cells are 32 bits. There is one task, and no use of interrupts.
- Licence: MIT.

## Open decisions

| | Decision | Recommendation | Needed by milestone |
|---|---|---|---|
| 1 | Threading | **decided: indirect** | 1 |
| 2 | Standard | **decided: all Forth 2012 Core words, reached in stages** | 2 |
| 3 | How to write the first kernel's high-level words | **decided: by hand, as lists of addresses** | 1 |
| 4 | How `DOES>` works, and new code words | one spare cell in each `CREATE`d word | 2 |
| 5 | Dictionary layout, vocabularies and case | **decided: vocabularies; full names; ignore case** | 2 |
| 6 | Errors | **decided: report and return to the prompt; few checks** | 2 |
| 7 | Board and memory | Pico Plus 2 W, using only SRAM | 4 |
| 8 | Console on the board | debugger buffers first, UART later | 4 |
| 9 | Syntax of the Forth assembler | none yet | 6 |

### 1. Threading

This decision affects the most code. Sizes assume no compressed instructions, and were checked by assembling the sequences.

| | Indirect | Direct | Subroutine |
|---|---|---|---|
| A colon definition is a list of | addresses | addresses | `jal` instructions |
| Its code field holds | the address of `ENTER` | a jump to `ENTER` | nothing, but it must save `ra` |
| `NEXT` | 4 instructions, 2 of them memory loads | 3 instructions, 1 load | none |
| Size of each word used in a definition | 4 bytes | 4 bytes | 4 bytes, if within 1 MB |
| Compiling a definition writes machine code | no | yes, one instruction | yes, throughout |

- **Indirect:** new definitions are pure data, so the compiler and most of the metacompiler never need to know an instruction format. It is the slowest.
- **Direct:** one instruction shorter in `NEXT`. The compiler must encode a `jal`, whose offset bits are out of order. RISC-V also requires a `fence.i` instruction before running newly written code.
- **Subroutine:** probably the fastest, and it suits RISC-V. But literals, branches and calls must all be generated as instructions, so the compiler needs part of an assembler from the start.

**Decided: indirect,** because it is the easiest to read, and lets the assembler wait until later. It also helps with the Mango Pi, because threads and the compiler do not depend on the processor.

Changing later would mean rewriting `NEXT`, the code fields and the compiling words, but not most high-level definitions.

### 2. The standard

Forth 2012 is the successor to ANS Forth (1994), and is free to read at [forth-standard.org](https://forth-standard.org/). Its only compulsory word set is Core, which has 133 words.

- **Our own dialect:** the smallest and freest, but with no outside check, and books would not quite match.
- **A subset of Core:** familiar names with standard behaviour, leaving out words we do not need. The standard allows the label "Forth-2012 System (Subset)".
- **All of Core:** ordinary portable programs that need only Core should run. It includes some awkward words, such as `POSTPONE`, `EVALUATE`, `>NUMBER`, `SM/REM` and `ENVIRONMENT?`. Claiming the full label also means documenting a list of choices that the standard leaves open.

**Decided: all of Core, but reached in stages.** From the start, every word with a standard name behaves as the standard says. The full set is milestone 5, so it does not hold up the interactive Forth. Add words from the optional sets only when the kernel or metacompiler needs them.

This gives us the independent check that Clojure gave COIL: the [Forth 2012 test suite](https://github.com/gerryjackson/forth2012-test-suite). Its core tests, by John Hayes, may be distributed freely if their copyright notice is kept. Check the notices on any other files before copying them.

**Signed division rounds towards zero,** because the RISC-V `div` instruction does.

### 3. How to write the first kernel

The primitives are assembly language in any case. The question is how high-level words, such as `INTERPRET`, first become lists of addresses.

- **By hand,** as `.word` lines in the assembly source, as CamelForth did for the Z80. No extra tools are needed. But these words are written twice: here, and in the Forth source that the metacompiler reads.
- **With a Python cross-compiler** that reads the Forth source. Each word is written once, but we must write and test a second compiler, including `IF` and `DO` loops.
- **With Gforth on the PC,** running our metacompiler from the start. Also written once, but the metacompiler comes before there is a Forth of our own to try, and must cope with Gforth's 64-bit cells.

**Decided: by hand,** keeping the first kernel to just what is needed to load the rest from Forth source. Once generation 2 works, the first kernel is frozen and used only to start the bootstrap.

### 4. `DOES>` and new code words

[Part 3](https://www.bradrodriguez.com/papers/moving3.htm) explains the problem with `DOES>`. The usual solution puts a machine instruction after it, which would lose the main benefit of indirect threading.

**Recommendation:** every word made by `CREATE` has one spare cell before its data, which `DOES>` fills with the address of the code to run. Part 3 has two objections to the similar fig-Forth method. Using the same layout for every `CREATE`d word avoids the first, inconsistent layouts. The second, one extra cell per word, remains.

This does not stop anyone from adding words in machine code. `CODE` makes a header and a code field that points just after itself. The instructions follow, and `END-CODE` adds the jump to `next`. RISC-V needs a `fence.i` instruction before running new code, so `END-CODE` does that too. A trial under QEMU on 27 December 2026 made and ran such a word while Forth was running.

- Before there is an assembler, instructions can be entered as numbers, with `,`.
- Once the assembler is loaded, they can be written as assembly language.
- `;CODE`, which gives a defining word an action in machine code, can also be added.

### 5. Dictionary layout, vocabularies and case

**Decided:** the dictionary has vocabularies. Headers hold full names, and the case of letters is ignored when finding a word. Our source can then be in lower case, while the test suite uses upper case.

- Each vocabulary is a linked list of its own. A header holds a link to the previous word in the same vocabulary, flags, and the name with its length. It comes just before the word's code field.
- Everything is aligned to 4 bytes, because the Pico cannot load a word from any other address.
- The *search order* is a short list of vocabularies to look in, and new words go into the *current* one. The kernel's own search uses this from the start, so vocabularies are not added on later.

Vocabularies keep apart words with the same name but different meanings. The metacompiler needs this for its own versions of words such as `IF`, and the assembler for its registers and labels.

**Recommendation for the words themselves:** use the optional Search-Order set from Forth 2012, such as `WORDLIST`, `SET-ORDER`, `DEFINITIONS`, `ALSO`, `ONLY` and `PREVIOUS`. The standard asks for a search order of at least eight. It does not include the traditional `VOCABULARY`, so define that from the others: `VOCABULARY ASSEMBLER` makes a word that puts its vocabulary first in the search order.

### 6. Errors

**Decided:** an unknown word prints its name and `?`, empties the stacks and returns to the prompt. Check for stack underflow after each word that is typed, but not inside definitions. That is normal for Forth, and keeps the primitives short. A wrong address can still crash the system, so the tests need a time limit.

### 7. Board and memory

**Recommendation:** use the Pico Plus 2 W that already works with COIL, but only its 520 KB of SRAM. CamelForth for the 8051 takes about 6 KB. I expect ours to need tens of kilobytes, but that is not measured. If this works, a plain Pico 2 should also be able to run it, and we can leave out COIL's PSRAM code.

Starting from flash, so that Forth runs when the board is plugged in, is a possible later step.

### 8. Console on the board

QEMU has an emulated UART, which is already interactive. The board is harder, because it has no header pins.

- **Buffers in SRAM,** filled and read by the debugger. This works in COIL, but only in batches: the input is loaded before the program starts, and the output is read when it halts. It is enough for tests and the bootstrap, but it is not interactive.
- **A UART:** truly interactive, and simple code. It needs soldered pins, or another connection to the board.
- **USB:** needs only the ordinary cable, but a USB stack is large and would dominate the project.

**Recommendation:** buffers first, then a UART. Milestone 4 needs the UART for the board to be interactive, so **check first whether you are willing to solder.** If not, we could try having the debugger exchange characters with the buffers while Forth runs. COIL has not tried that.

### 9. Syntax of the Forth assembler

- **Forth style,** with the instruction last, such as `t0 0 ip lw,`. This is very small, but the primitives would then exist in two notations.
- **GNU style,** such as `lw t0, 0(s2)`. Both assemblers could read the same file, but ours would need a parser.

Whichever we choose must also be comfortable for typing `CODE` words at the prompt, which favours the Forth style. Decide at milestone 6, when we know how many instructions the primitives use.

## Proposed design

This follows the recommendations, and will change if the decisions do.

| Forth register | RISC-V register | Use |
|---|---|---|
| PSP | `sp` | data stack |
| RSP | `s1` | return stack |
| IP | `s2` | the next address in the thread |
| TOS | `s3` | top of the data stack |
| W | `t0` | the word being run |
| X | `t1` | working register |

With one task, no user pointer is needed.

```asm
# NEXT: run the next word in the thread.
        lw      t0, 0(s2)       # W = address of the word's code field
        addi    s2, s2, 4       # move IP on
        lw      t1, 0(t0)       # fetch the address of its machine code
        jr      t1
```

- Follow [part 5](https://www.bradrodriguez.com/papers/moving5.htm) in choosing primitives. CamelForth has about 70.
- RV32 can multiply to 64 bits but cannot divide a 64-bit number, so `UM/MOD` needs a loop.
- `NEXT` is a macro, or a jump to one shared copy. COIL dropped macros so that its own assembler could be simple, and the same may apply here.

## The Mango Pi

A Mango Pi RISC-V board is on its way. This assumes that it is an MQ or MQ-Pro, which use the Allwinner D1 family of chips. **Check the model when it arrives.**

Their processor, the XuanTie C906, is 64-bit only. The [published design](https://github.com/T-head-Semi/openc906) fixes the register width at 64 bits, so there is no 32-bit mode, and our RV32 kernel will not run on it unchanged. A Forth with 32-bit cells still can:

- A cell in a register is always a 32-bit value, sign-extended to 64 bits. `lw` does this already.
- `NEXT`, threads, headers, memory access, logic and signed comparisons then stay the same.
- Arithmetic must use the 64-bit processor's 32-bit instructions, such as `addw` for `add`. These do not exist on RV32. Multiplication, division and right shifts also differ.
- Addresses must be below 0x80000000, or sign extension spoils them. The D1's memory begins at 0x40000000, so that works. The memory of QEMU's `virt` board begins at 0x80000000, so testing the 64-bit version under QEMU needs some thought.

What this means now:

- Keep the primitives that will differ together, in a file of their own. Do not write 64-bit versions yet.
- Keep each board's console, start-up code and memory layout in separate files.
- Do not assume in high-level code that memory begins at any particular address.

The [`xfel`](https://github.com/xboot/xfel) tool can load programs into a D1 over USB, so a debug probe may not be needed.

## The bootstrap

1. **Generation 1:** the GNU assembler builds the first kernel, which loads more of Forth from source.
2. **Generation 2:** generation 1 runs the metacompiler on the kernel's Forth source. At first it copies the primitives' machine code from generation 1.
3. **Generation 3:** generation 2 does the same. Generations 2 and 3 must be identical.
4. **Later:** the Forth assembler builds the primitives too. Its output is compared with the GNU assembler's, and steps 2 and 3 are repeated.

The new kernel is written to the console as hexadecimal text, as in COIL, and loaded by QEMU or the debugger. QEMU and the Pico have memory at different addresses, so the metacompiler must be told where the new kernel will run.

A copy of a kernel that is already built will always be needed to start from.

## Testing

Work test-first. The Python code is only a test harness, with ports and adapters as in COIL:

- **Port:** `ForthRunner`, with `run(source) -> output`.
- **Adapters:** one for QEMU and one for the Pico.

Both must pass one shared set of small programs with expected output. The standard's test suite is run through the same port. Metacompiled kernels must pass everything that the first one does.

### What COIL provides

Copy these and adapt them, rather than making this project depend on COIL:

- the `openocd` debugger, and the change from Arm to RISC-V cores
- the QEMU and Pico runners, and both console files
- the Pico's start-up and clock code
- the linker scripts, as a starting point

COIL's compiler, garbage collector and heap are not needed. Its assembler is a useful model, but it is written in COIL.

## Milestones

1. **Walking skeleton:** a hand-made thread prints one character under QEMU, through the test port. This proves `NEXT`, the literals and the console.
2. **Interactive Forth under QEMU:** the text interpreter and the compiler, with `:`, `;`, `IF`, loops and `DOES>`.
3. **Forth in Forth:** the rest of the system is loaded from Forth source.
4. **On the board:** pass the shared tests, then use it interactively.
5. **Standard:** pass the core tests of the Forth 2012 suite.
6. **Metacompiler:** generations 2 and 3 are identical, with the primitives copied.
7. **Assembler in Forth:** the primitives are built by Forth, with the same machine code as the GNU assembler gives.
8. **Self-sufficient:** the board rebuilds the whole kernel. The PC only stores and passes on text.
9. **Mango Pi:** the shared tests pass on the 64-bit board, with 32-bit cells.

Milestones 5 and 6 could be swapped. Doing the standard first gives the metacompiler a tested base.

## Main risks

- **The metacompiler** is the hardest part to understand, because words such as `IF` have a meaning in the old Forth and another in the new one. Write its explanation as we go.
- **Silent crashes.** Forth has no safety net. Build a stack display and a memory dump early, and test each primitive on its own.
- **Two copies of the high-level words** (decision 3) can drift apart. Freeze the first kernel as soon as possible.
- **Assumptions about the hardware.** Check RP2350 details against the datasheet, not memory.

## Copyright

- The Moving Forth website gives no licence for its articles. Markdown copies are kept in `resources/moving-forth/`, which git ignores, so link to the website instead.
- Ideas may be used freely, but CamelForth's code is for personal or educational use, which does not fit the MIT licence, so do not copy it.

## Related work

- [Moving Forth](https://www.bradrodriguez.com/papers/), by Brad Rodriguez. Parts 1, 3, 4 and 6 are the most useful here.
- COIL, the previous project, in `~/git/active/coil`.
- [zeptoforth](https://hackaday.io/project/170826-zeptoforth), a subroutine-threaded Forth that supports the RP2350's Arm cores.
- Mecrisp-Quintus, a Forth for RISC-V microcontrollers. Check its licence before reading its code closely.
