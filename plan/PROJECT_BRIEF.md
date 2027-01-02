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
- Cells are 32 bits. There is one task. Interrupts receive characters, handle Ctrl-C, and run words at regular intervals or when a pin changes.
- Licence: MIT.

## Open decisions

| | Decision | Recommendation | Needed by milestone |
|---|---|---|---|
| 1 | Threading | **decided: indirect** | 1 |
| 2 | Standard | **decided: all Forth 2012 Core words, reached in stages** | 2 |
| 3 | How to write the first kernel's high-level words | **decided: by hand, as lists of addresses** | 1 |
| 4 | How `DOES>` works, and new code words | **decided: one spare cell in each `CREATE`d word** | 4 |
| 5 | Dictionary layout, vocabularies and case | **decided: vocabularies; full names; ignore case** | 2 |
| 6 | Errors | **decided: report and return to the prompt; few checks** | 2 |
| 7 | Board and memory | **decided: Pico 2, using only SRAM, loaded as a UF2 file** | 3 |
| 8 | Console on the board | **decided: a UART, through an FTDI cable** | 3 |
| 9 | Syntax of the Forth assembler | **decided: Forth style, with the instruction last** | 6 |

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

**Decided: by hand,** keeping the first kernel to just what is needed to load the rest from Forth source. Once generation 2 works, the first kernel is frozen and used only to start the bootstrap. **It was frozen at version 0.2.0,** when generations 1, 2 and 3 were byte for byte the same. It is in `src/risc_v_4th/first_kernel/`. From then on, the Forth version is the only one that changes, and generation 2 must be the same as generation 3. A Pico 2 passes the standard's core tests with version 0.2.1, the first that Forth built from the frozen kernel.

**Decided:** the words written in Forth are in `core.fs`. The build puts its text into the kernel, which compiles it each time it starts. The board then needs nothing more to be sent to it.

### 4. `DOES>` and new code words

[Part 3](https://www.bradrodriguez.com/papers/moving3.htm) explains the problem with `DOES>`. The usual solution puts a machine instruction after it, which would lose the main benefit of indirect threading.

**Decided:** every word made by `CREATE` has one spare cell before its data, which `DOES>` fills with the address of the code to run. Part 3 has two objections to the similar fig-Forth method. Using the same layout for every `CREATE`d word avoids the first, inconsistent layouts. The second, one extra cell per word, remains.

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

**Decided:** use the optional Search-Order set from Forth 2012, such as `WORDLIST`, `SET-ORDER`, `DEFINITIONS`, `ALSO`, `ONLY` and `PREVIOUS`. The standard asks for a search order of at least eight. It does not include the traditional `VOCABULARY`, so define that from the others: `VOCABULARY ASSEMBLER` makes a word that puts its vocabulary first in the search order.

A word that is being defined is not linked into its vocabulary until `;`. The standard says that it must not be found before then, and a definition that is abandoned after a mistake then needs no tidying up, except that its memory is not reused.

### 6. Errors

**Decided:** an unknown word prints its name and `?`, empties the stacks and returns to the prompt. Check for stack underflow after each word that is typed, but not inside definitions. That is normal for Forth, and keeps the primitives short. A wrong address can still crash the system, so the tests need a time limit.

**Added on 1 January 2027, in version 0.2.26:** a word such as `do` or `."` says that it only works inside a definition if it is used at the prompt. Before that, it added to the dictionary and said `ok`, or damaged the return stack. Each word's header has a flag for this, set by `COMPILE-ONLY`, and `INTERPRET` checks it. The File-Access words in the standard need an `S"` that works at the prompt too, so that will have to change when we add files.

**Added on 2 January 2027, in version 0.2.27:** `MS` starts each millisecond where the last one ended, so a wait is right even if interrupts take some of the time, or a browser pauses the simulated Pico. Many short waits in a row, such as `1 ms` in a loop, still add up to too long there. To measure time, subtract two values of `TIMER`.

### 7. Board and memory

**Decided:** use only the 520 KB of SRAM, so that one kernel runs on both a Pico 2 and a Pico Plus 2 W, and we can leave out COIL's PSRAM code. Work began on a Pico Plus 2 W. On 27 December 2026 it moved to a Pico 2, because its header pins hold the wires more firmly. The kernel did not have to change. A Pico W cannot, because its RP2040 chip has only Arm cores.

The kernel is loaded as a UF2 file: hold down BOOTSEL, plug the board in, and copy the file.

- The UF2 file says that it holds RISC-V code (family `0xe48bff5a`). The kernel contains a marker of 20 bytes, and the chip then switches from Arm to RISC-V by itself. See sections 5.1.20 and 5.9.5 of the [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf).
- At first it loads into SRAM. That leaves the flash alone, but is lost when the power goes off. A second file starts Forth from flash whenever the board has power. Both files have worked on a Pico 2 and a Pico Plus 2 W.

### 8. Console on the board

**Decided:** a UART, joined to the PC by a 3.3 V FTDI cable. Any terminal program can then be used, and no debug probe is needed. It first worked on 27 December 2026, at 115200 bits per second.

**Changed on 29 December 2026, in version 0.2.12:** it uses UART0, on GP0 and GP1, which are the usual serial pins on a Pico. It began on GP4 and GP5, because a Pico Plus 2 W comes without header pins and has those in its Qw/ST socket. But people expect to use that socket for I2C, so now it is free for that, and the board needs header pins for its serial link.

| FTDI cable or Debug Probe | Signal | Pin, on either board |
|---|---|---|
| yellow, RXD | GP0, UART0 TX | 1 |
| orange, TXD | GP1, UART0 RX | 2 |
| black, GND | GND | 3 |
| **an FTDI cable's red: do not connect** | | |

A Raspberry Pi Debug Probe was first used as the serial link on 28 December 2026.

**Added on 29 December 2026, in version 0.2.13:** the board's own USB socket is a serial port too, so most people need only a USB cable. Forth listens to both, and shows everything on both. `usb_pico.fs` answers the PC and carries the characters, and `copy.fs` keeps a copy of the output for it. The serial link stays, because it works even if USB does not. It works on a Pico 2 and a Pico Plus 2 W, with Linux.

**It uses a test ID for now.** 1209:0001 is for private testing, and pid.codes says that it must not be used on anything that is given to others. On 29 December 2026 we decided to publish with it anyway, because this is an experimental tool for learning and not a product. The source and the loading page warn people. Change it as soon as we have our own. [pid.codes](https://pid.codes/howto/) gives IDs to open-source projects. The ID is in `device-description`, in `usb_pico.fs`. We asked for 1209:F047 on 29 December 2026, in [pull request 1521](https://github.com/pidcodes/pidcodes.github.com/pull/1521).

The 3-pin debug cable is not suitable: it carries the signals for the debugger.

On FTDI's 3.3 V cable, only the signals are 3.3 V. The red wire is 5 V.

COIL's debugger is still useful for tracing crashes.

### 9. Syntax of the Forth assembler

- **Forth style,** with the instruction last, such as `t0 0 ip lw,`. This is very small, but the primitives would then exist in two notations.
- **GNU style,** such as `lw t0, 0(s2)`. Both assemblers could read the same file, but ours would need a parser.

**Decided: Forth style,** because it needs no parser and is comfortable for typing `CODE` words at the prompt. The kernel uses about 25 instructions, and some shorthands such as `li`. Copying the primitives into this notation could bring in mistakes, but milestone 6 checks the machine code against the GNU assembler's.

The registers and numbers are in the same order as in GNU style, so `lw t0, 8(s2)` becomes `t0 8 s2 lw,`.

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
2. **Generation 2:** generation 1 runs the metacompiler on the kernel's Forth source. It builds the primitives with the Forth assembler.
3. **Generation 3:** generation 2 does the same. Generations 2 and 3 must be identical.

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

1. **Walking skeleton (done):** a hand-made thread prints one character under QEMU, through the test port. This proves `NEXT`, the literals and the console.
2. **Text interpreter under QEMU (done):** type numbers and the words of the kernel, and see the results.
3. **On the board (done):** the same, at a terminal connected to the Pico Plus 2 W.
4. **Compiler (done):** `:`, `;`, `IF`, loops and `DOES>`. The rest of the system is loaded from Forth source, under QEMU and on the board.
5. **Standard (done):** pass the core tests of the Forth 2012 suite. All 133 Core words are written, and John Hayes's core tests pass under QEMU and on the board. The choices that the standard leaves open are listed in [docs/standard.md](../docs/standard.md).
6. **Assembler in Forth (done):** `CODE` words can be written in assembly language, and it gives the same machine code for the primitives as the GNU assembler does. The instructions, `CODE` and labels work under QEMU and on the board. All of the kernel's machine code is now also written for this assembler, for both boards, and has the same bytes. Data, and words that are lists of addresses, are left for the metacompiler, which will compile the lists from ordinary Forth.
7. **Metacompiler (done):** generations 2 and 3 are identical, including the primitives. They were also the same as generation 1, byte for byte, until that was frozen. The new kernel's compiler has `IF`, `BEGIN` loops and definitions of more than one line. Every word and variable of the kernel is now written in Forth or for its assembler. `tests/test_bootstrap.py` checks all of this, for QEMU's kernel and the Pico's. A Pico 2 has run the same bytes as the kernel that Forth builds for it, and passed the standard's core tests.
8. **Self-sufficient (done):** the board rebuilds the whole kernel. The PC only stores and passes on text. `SerialRunner` types the source at a board. A Pico 2 has built its own kernel in 36 seconds, byte for byte the same as the GNU assembler's. The text of `core.fs`, `assembler.fs` and `greeting.fs` is sent too, so they can be changed without the GNU assembler. A Pico 2 has built a kernel with a new greeting in 45 seconds, and then run it.
   Since then, a Pico 2 has blinked its LED with words written in Forth for its pins and timer (version 0.2.4). It also starts Forth from its flash when it gets power, with no PC (version 0.2.5). The words that a user defines are not kept there. **Decided:** keep them in files on the PC instead, and load them with the `forth` command, which has a prompt and `include` (version 0.2.6). Saving words in flash is a possible later step.
   **Interrupts (done):** the processor's traps report bad addresses and instructions. Ctrl-C stops a program, and `CRITICAL` holds interrupts back (version 0.2.8). `EVERY` runs a word at regular intervals (version 0.2.9). `WHEN-PIN-FALLS` and `WHEN-PIN-RISES` run a word when a pin changes (version 0.2.11). Handlers are ordinary Forth words, run by real interrupts and with stacks of their own, not checked for by `NEXT`. Protected code can nest.
9. **Mango Pi:** the shared tests pass on the 64-bit board, with 32-bit cells.
10. **Forth in the browser (started):** a web page in `docs/web/` connects to a board with Web Serial, and plays scripted demos that can be recorded as videos. The first use is making videos for YouTube. `<risc-v-4th>` is an element that puts some Forth to edit and run in any page, for lessons. It comes before the Mango Pi. Ready-made UF2 files can be downloaded from the site, so nobody has to build Forth to use it. `processor.js`, `computer.js` and `pins.js` simulate a Pico 2 in the page, for people without one. It runs the real Pico's kernel, starts in about a tenth of a second, and passes the standard's core tests. It simulates only the parts of the chip that Forth uses, with an LED on pin 25 and a button on pin 15.

The standard comes first, to give the assembler and metacompiler a tested base. The assembler comes before the metacompiler, so that the metacompiler can build the primitives itself.

### I2C

**Decided on 29 December 2026:** the I2C words are built into the Pico's Forth, in version 0.2.13, on GP4 and GP5. They are in `i2c_pico.fs`. Before that they were an example to load. They have read and written the registers of a BME680, and several bytes at a time of an EEPROM. Names that only these words need begin with `i2c-`, so that they do not clash with a student's own words. The pins are left alone until `i2c-start-up`.

**Added on 29 December 2026, in version 0.2.17:** if a device does not answer to its address, the I2C words wait 5 ms and send the message again, up to three times in all. A Grove OLED often missed the first message after the wires had been quiet. We do not know why. A message that was partly received is never repeated.

**Tried on 29 December 2026:** a Pico Plus 2 W with a CardKB keyboard and a Grove 1.12" OLED works as a small computer. The words are in `examples/cardkb.fs`, `oled.fs` and `computer.fs`. The kernel always keeps its last 255 characters of output in a ring, and the OLED's words read them from there. This is only a proof of concept, because the keyboard is cramped and the display is hard to read. Real work needs a larger keyboard and display. A USB keyboard cannot be plugged straight in, because the Pico's USB socket acts as a device. The words must also be loaded again each time the power goes off.

### SPI

**Added on 29 December 2026, in version 0.2.20:** words for SPI, in `spi_pico.fs`, on SPI1 with GP8, GP10 and GP11. That leaves GP16 to GP19 free for the SD card of an Adafruit PiCowBell Adalogger. `spi-write` is in machine code, because a picture has hundreds of thousands of bytes. The examples are for an MCP23S17 port expander and for a 3.5 inch display with an ILI9488. **Tried on 30 December 2026:** on the Pico Plus 2 W, the SPI controller hears what it sends, and the MCP23S17 example works. So does the colour test of the 3.5 inch display, but `tft-id` reads only FF from it, for a reason that is not known yet.

**Text on the display:** `examples/tft-text.fs` shows everything that Forth shows, in 20 lines of 40 characters. It sends 2 pixels in each byte, in 8 colours. The shapes of the letters and the text of the screen are in `examples/screen-text.fs`, which the small OLED now uses too. It was tried on the Pico Plus 2 W on 30 December 2026: the text is sharp, and scrolls very fast. New lines start between words. `small-letters` gives 40 lines of 80 characters, but that is hard to read, so the large ones are the default. `medium-letters` gives 20 lines of 68, so that a whole block fits. A capital is 5 pixels wide and 12 tall. They were added for a block editor on the display. They were easy to read on the Pico Plus 2 W, on 30 December 2026.

**A block editor on the display:** `examples/tft-editor.fs` adds `edit`, for a computer with no PC. It asks the CardKB for keys and draws the screen itself, instead of the timer, so the arrows and Esc can have their own meanings. It edits a copy of the block, which it only writes if you say so. It was tried on the Pico Plus 2 W on 30 December 2026: the arrows, the cursor and saving all work, and the web page's editor can change the same block afterwards. Ideas for later: make room for a new line with Enter, put the cursor where the last mistake was, save and load with one key, go to the next block, and split or join lines.

### Blocks

**Decided on 29 December 2026:** keep source text on the board in blocks, as Forth traditionally does, and not compiled words. A user can read and change them, and they still work with a new version of Forth. Files on the PC remain, for larger programs.

1. **Blocks in flash (done),** in version 0.2.18. They have worked on a Pico Plus 2 W, and were still there after the power had been off. Each block has a flash sector of its own, so that a power failure can only lose the block that is being written. That gives 511 blocks. The simulated Pico keeps its blocks in the browser.
2. **An editor in the browser (done),** in version 0.2.19, and tried on the Pico Plus 2 W on 30 December 2026, where it opens in about 0.2 seconds. It shows the 16 lines of a block, and a list of the blocks with the first line of each. It uses the words `put` and `index`, which also work in any terminal. It warns about a word that ends in the last column, because it joins the first word of the next line.
3. **A small editor in Forth,** for any terminal. `list` and `put` may be enough.
4. **A block that is loaded when the power comes on,** in version 0.2.21 (done), and tried on the Pico Plus 2 W on 30 December 2026. Forth loads block 1 if its first line begins with `\ start-up`, as if someone had typed `1 load`. So a mistake leads to the prompt, and Ctrl-C works. `forth.uf2` never loads it, so a faulty block cannot lock anyone out.
5. **The display's words in blocks,** in `examples/tft-blocks.fs`, so that a board can start with its display on (done). It was tried on the Pico Plus 2 W on 30 December 2026. The same blocks have the words for a CardKB keyboard, and `tft-computer` uses both. That was tried on the same day, with the board still connected to a PC. It has not been tried with a separate power supply yet.

Blocks can load each other up to 16 deep. Then Forth says that there are too many, because a block that loads itself would never finish.

## Suggested next steps

Discussed on 28 December 2026:

1. **Move the serial link from GP4 and GP5 to GP0 and GP1 (done).** Try I2C through the Pico Plus 2 W's Qw/ST socket, which is now free.
2. **Use the Pico's own USB socket as the serial port (done),** so that students need no converter. It needs a USB ID of its own. Try it with Windows and a Mac.

Discussed on 30 December 2026. The order is only a suggestion:

1. **A different USB name for each board,** in version 0.2.22 (done), and tried on a Pico 2 and the Pimoroni Explorer on 31 December 2026. The name ends with four digits of the chip's own number, such as `risc-v-4th 3C4D`, so that a PC can tell two boards apart. **Found on 1 January 2027:** Firefox on Linux does not show this name. It prefers the one that Linux has for our test ID, `pid.codes Test PID`. On our own PCs, a udev rule puts that right. An ID of our own should put it right for everyone, because Linux has no name for 1209:F047. Chrome's source code uses the board's own name, but we have not tried it. Once a page has connected to a board, it shows the four digits.
2. **Words for timing,** the first of the tools below, because they are small and useful for everything else. `how-long`, in `examples/timing.fs`, is a first version. It was tried on the Explorer on 31 December 2026.
3. **The Pimoroni Explorer.** See below.
4. **The animator,** which would help students most.
5. **The debugger, then the profiler.**
6. **Multitasking,** by itself, because it changes the prompt, which everything depends on.

### Tools for seeing what Forth does

- **Timing:** a word that runs another word and shows how long it took. `timer` already counts 150 million times a second on the board, so little is needed. Take away the time that measuring takes, and allow for interrupts. Times under QEMU and on the simulated Pico say little about a real board.
- **An animator on the web page:** run a definition slowly, one word at a time, and show Forth's registers (`IP`, `W`, `TOS`, `PSP` and `RSP`), both stacks, the thread with the current word marked, and any part of memory that the user chooses. The simulated Pico is written in JavaScript, so the page can already read all of its registers and memory, and run one instruction at a time. It can pause whenever the processor reaches `NEXT`. So the kernel does not need to change. The first step is done: `docs/web/watcher.js` stops at each word, and gives its name and both stacks. It finds the address of `NEXT` by asking Forth, and names from the headers in memory. Only the user's own definitions are shown word by word. A number that is typed is a step too, so a student sees it go on the stack. The second step is a page, `docs/watch-forth.md`, where a student steps through a definition. Its element, `<forth-animator>`, can be used in the course too. It can also play by itself, at any of six speeds. Arrows show where branches and loops go, and it says which way Forth will go, and why. On 1 January 2027 it gained the simulated LED and button, which the course needs. A click presses the button and another lets go, because nobody can hold it and click **Step** too. Still to come: Forth's registers, and a demo video. It could also go more slowly, through the machine code of a single word. It would not show a real board.
- **A debugger:** stop at a chosen word, show the stacks, and go on one word at a time. It should work on a real board, in any terminal. Decide how: a word in Forth that follows a thread itself, or a change to `NEXT`, which would slow everything down. `SEE` already finds the names of the words in a thread.
- **A profiler:** show where a program spends its time. On the simulated Pico, the page could count every word exactly. On a board, a timer interrupt could note the current word many times a second. But `EVERY` uses the same timer, so they could not both run.

### The Pimoroni Explorer

It has an RP2350B, a 320 by 240 display, buttons, a speaker, connectors for servos, a breadboard and two Qw/ST sockets. Our Forth starts there from memory, and its USB name shows up on a PC. That was tried on 31 December 2026, with version 0.2.22. The prompt and the six buttons work too.

- **I2C** uses the same controller as ours, but on GP20 and GP21. In version 0.2.23, `20 i2c-pins` chooses those. Pimoroni's Qw/ST Pad is at address 21, in hexadecimal. When its power comes on, it does not answer a read until it has been sent a register's number, so `i2c-scan` tries both. That works on the Explorer, and was tried on 31 December 2026.
- **The display** is an ST7789 with 8 data wires, on GP32 to GP39, and not SPI. Our words for pins stop at GP31, so `examples/explorer-display.fs` uses the registers for the later ones. It can start the display and fill it with a colour. That worked on the board on 31 December 2026, and took 538 milliseconds in plain Forth. In machine code it takes 11.3, which is 47 times faster, and close to the fastest that the display allows. `lcd-rectangle` fills part of the screen, and `lcd-text`, in `examples/explorer-text.fs`, shows text anywhere and in any size. Both work on the board, where clearing the screen and drawing part of a game takes 20 milliseconds. `screen-text.fs` can be used again, but 64 columns do not fit with any of our letters.
- **Blocks** would be written where its MicroPython keeps files.
- **Later:** words for PWM, for the servos and the speaker, and words that read a voltage.
- **A project: tic-tac-toe,** with Pimoroni's I2C game controller. First for two people, and then against the Pico. The rules for two people are in `examples/tic-tac-toe.fs`, and can be played at the prompt, without a display. `examples/explorer-game.fs` draws the game on the Explorer and uses its six buttons. It works on the board, and was tried on 31 December 2026. It can also be played with the game controller, through `examples/qwst-pad.fs`, and that works on the board too. After `one-player`, the Pico plays O, at the prompt and on the Explorer. That works on the board too. `docs/explorer.md` tells people how to use the Explorer.

### Multitasking

Tasks that take turns, as Brad Rodriguez [describes](https://www.bradrodriguez.com/papers/mtasking.html). Each has its own stacks and number base, and `PAUSE` lets the next one run. A trial of 33 lines worked under QEMU, with no change to the kernel. Still to decide:

- `KEY` and `ACCEPT` wait in machine code, so the other tasks would stop while Forth waits at the prompt.
- Words that wait, such as `MS`, should let other tasks run.
- Which task should a mistake or Ctrl-C stop?
- Tasks that share a display or I2C must wait for each other.
- A word that `EVERY` runs must not use `PAUSE`.

### Files on an SD card

Romilly asked for this on 1 January 2027. Nothing is built yet. It comes after plotting, and after the animator in the course player. Programs and data would be kept in files on a card that a PC can read too. Blocks in flash stay as they are.

**The hardware** is Romilly's Adafruit PiCowBell, an [Adalogger](https://learn.adafruit.com/adafruit-picowbell-adalogger-for-pico/pinouts). According to Adafruit:

- The micro SD card uses GP16 (from the card), GP17 (selects it), GP18 (clock) and GP19 (to the card). Forth uses none of these.
- It can say whether a card is in the slot, on GP15, but only if a jumper is soldered. Leave that alone, because our button examples use GP15.
- It also has a PCF8523 clock on GP4 and GP5, which are our usual I2C pins, at address 68 in hexadecimal. That could give files their dates. It needs a CR1220 battery.

**What must change in Forth:** those pins belong to the chip's first SPI controller, SPI0, and `spi_pico.fs` only uses SPI1. The display is on SPI1, so both must work at once. A card must also be started slowly, at no more than 400 kHz, and `spi-speed` cannot go below 1 MHz.

**Decided on 1 January 2027:**

1. **The format is FAT32,** which PCs use on cards of up to 32 GB. It is more work than a format of our own, but files can be moved to and from a PC, and a logger's data can go straight into a spreadsheet. Blocks on the card would be much simpler, but no PC could read them without our help.
2. **The words are** the File-Access words of Forth 2012, such as `OPEN-FILE`, `READ-LINE`, `WRITE-LINE` and `INCLUDED`, with only the ones that we need to begin with. First see how `INCLUDE` would fit with the `forth` command on the PC, which has its own.
3. **It is a file to load,** in `examples`, until it has proved itself.

**Steps,** each useful by itself:

1. Make the SPI words work with either controller, and at a slow enough speed.
2. Start a card and read one sector of 512 bytes. Show it with `dump`.
3. List the files in the card's main folder, with short names only.
4. Read a file, and then load Forth from one.
5. Write sectors, then add lines to the end of a file, as a data logger does.
6. Create and delete files. Folders and long names can wait.

**Testing:** keep the words for the card apart from the words for files. Then QEMU can test nearly all of the second kind, with a small disk image in memory instead of a card. The PC can make the image, and check what Forth writes to it. Only the board can test the card itself.

**Risks:** a mistake in writing can spoil everything on a card, so reading comes first, and trials use a card with nothing else on it. If the power fails during a write, the file may be damaged. Interrupts and Ctrl-C must not stop a write half way.

## Ideas for later

- **A board to solder:** a Pico 2 and a USB-to-serial converter together, for hobbyists, so that one USB cable gives power and a serial port. Forth starts from the Pico's flash, so the Pico's own USB socket is only needed to load a new kernel.
- **Random numbers, plotting and floating point,** in that order, after the changes to the course outline. Decided on 31 December 2026. `rng.md` and `fp.md` have the plans. Plotting is for the web page: Forth prints lines of numbers separated by commas, and the page draws them. **Plotting is built,** on 1 January 2027, in `<risc-v-4th>`. Each column is a line, drawn against the number of its row, and a single number needs a comma after it. A line of words just before the numbers can name the columns, and a button saves the numbers in a CSV file, as the Mu editor did. `docs/plot.md` explains it. The page that plays demos does not have it, and nor does the course player yet.
- **Floating point, in software.** The Pico 2's RISC-V cores have no hardware for it: that belongs to its Arm cores. Forth 2012 makes these words optional. Until then, teach whole numbers in smaller units, with `*/`. It could be a file to load, and QEMU could test nearly all of it.
- **A Forth for the Pico's Arm cores,** as a separate project. Most of the Forth source, the tests and the web page could be shared, and the metacompiler could build it. It would need its own assembler, primitives, start-up code and interrupts. The main gain would be the original Pico and Pico W, which have no RISC-V cores.

## Main risks

- **The metacompiler** is the hardest part to understand, because words such as `IF` have a meaning in the old Forth and another in the new one. `docs/metacompiler.md` explains it, with an example that a student can check by hand.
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
