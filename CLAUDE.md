# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**risc-v-4th** is a bootstrapped Forth for RISC-V. It runs on a Raspberry Pi Pico 2, which is the board in use, a Pimoroni Pico Plus 2 W, and under QEMU. In the end it should rebuild itself, including its own machine code.

Read `plan/PROJECT_BRIEF.md` before planning or designing anything. It holds the decisions, the open questions and the milestones. Keep it up to date when a decision is made or a milestone is finished.

**When readability and speed conflict, readability wins.** A student should be able to read all of the code.

## Working on the kernel

- When a merge into `main` changes the kernel, raise the version in `pyproject.toml`, `greeting.fs` and `src/risc_v_4th/__init__.py`: the last number, or the middle one at the end of a milestone.
- Choose the simplest solution that works.
- Write the test first, and take small steps.
- Words with standard names behave as Forth 2012 says. Check with forth-standard.org, not memory.
- Say plainly when something is uncertain. Check RP2350 details against the datasheet, not memory.
- Comment on why, not what. Assembly is the exception: explain each block.
- Use full words for labels. `zero_equals` is the label of `0=`.
- `start.fs` lists the registers that Forth uses. Primitives may change `t` and `a` registers freely.
- A 64-bit board with 32-bit cells comes later. Keep the primitives that do arithmetic in `arithmetic.fs` and `numbers.fs`, and do not assume where memory begins.
- Keep everything that depends on a board in files ending in `_qemu` or `_pico`.
- Use `header` to give a word its name. `dictionary.fs` must stay the last file with headers, because it ends the kernel's vocabulary.
- After text, align with `zeros-to-align`. `ALIGN` would leave whatever was in the memory before.
- Never change `src/risc_v_4th/first_kernel/`. It is frozen, and only builds the current kernel. So `image.fs` can only use words that it has.
- `forth` is the only command, in `terminal.py`. Do not add another unless asked. Python code should also work when pasted into a Jupyter notebook.
- `traps.fs` reports mistakes that the processor finds. QEMU allows a cell at any address, so only the board can show that one.
- `interrupts.fs` receives characters and handles Ctrl-C, which can stop Forth between any two instructions. If that could leave data half changed, use `CRITICAL`, or turn interrupts off as `SET-ORDER` does.
- Forth sends XON (17) when it is ready for a line. `Conversation` depends on this, and both runners hide it.

## Copyright

- Do not copy code from CamelForth or from GPL projects. This project is MIT-licensed.
- `resources/moving-forth/` holds articles with no licence to redistribute. Git ignores it. Never commit it: link to https://www.bradrodriguez.com/papers/ instead.

## Testing

- `tests/test_text_interpreter.py` types lines at Forth and checks everything that it shows.
- `stack_after` in `tests/stack.py` runs words inside a definition, and returns the whole data stack.
- `tests/test_pins.py` runs the Pico's words for pins under QEMU, with ordinary memory in place of the registers. Only the board can show that a pin really changes.
- `tests/web/pages.test.mjs` runs every example in the runnable pages of `docs`, on the simulated Pico, and checks that the text after it gives Forth's answer. Add new pages to its list.
- `tests/test_pico_kernel.py` checks the Pico's kernel without a board, and writes `forth.uf2` and `forth-flash.uf2` in `tests/output`. When the kernel changes, copy them to `docs/downloads`, where people download them, and copy `kernel.bin` to `docs/web`, for the simulated Pico.
- `examples/tft-blocks.fs` is made from `tft.fs`, `screen-text.fs` and `tft-text.fs` by `block_file.py`. When they change, `tests/test_display_blocks.py` writes a new one in `tests/output`. Copy it to `examples`.
- Only a person can load the board, with BOOTSEL. Ask before using its serial port, because a terminal program may have it open.

## Layout

- `src/risc_v_4th/metacompiler/` - the kernel, in Forth and for Forth's own assembler. `image.fs` has the words that build it. `tests/test_bootstrap.py` checks that the kernel can build itself
- `src/risc_v_4th/forth/` - the words written in Forth, compiled each time the kernel starts: `core.fs`, `assembler.fs`, `tools.fs`, the board's own files, `wait.fs`, `every.fs`, the board's device files, and `greeting.fs`. `core_text` in `metacompiler.py` puts them in order
- `src/risc_v_4th/first_kernel/` - the frozen kernel that builds the current one, for the GNU assembler
- `src/risc_v_4th/domain/`, `src/risc_v_4th/ports/`, `src/risc_v_4th/adapters/` - Python code that builds it, runs it and gives a prompt on the PC
- `examples/` - files of Forth to load with `include`. Names ending in `-demo.fs` are demos for the web page
- `docs/web/` - the web page that connects to a board and plays demos. It is plain JavaScript with no build step and no dependencies. Its tests are in `tests/web/`, and `tests/test_web_page.py` runs them
- `tests/` - tests
- `docs/` - documentation for users and developers
- `plan/` - project brief
