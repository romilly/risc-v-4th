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
- `start.s` lists the registers that Forth uses. Primitives may change `t` and `a` registers freely.
- A 64-bit board with 32-bit cells comes later. Keep the primitives that do arithmetic in `arithmetic.s` and `numbers.s`, and do not assume where memory begins.
- Keep everything that depends on a board in files ending in `_qemu` or `_pico`.
- Use `header` to give a word its name. `dictionary.s` must stay the last file with headers, because it ends the kernel's vocabulary.
- After text, align with `.balign 4, 0`. Without the 0, the assembler adds nothing.
- Do not add a command-line interface unless asked. Python code should also work when pasted into a Jupyter notebook.

## Copyright

- Do not copy code from CamelForth or from GPL projects. This project is MIT-licensed.
- `resources/moving-forth/` holds articles with no licence to redistribute. Git ignores it. Never commit it: link to https://www.bradrodriguez.com/papers/ instead.

## Testing

- `tests/test_text_interpreter.py` types lines at Forth and checks everything that it shows.
- `stack_after` in `tests/stack.py` runs words by label, and returns the whole data stack.
- `tests/test_pico_kernel.py` checks the Pico's kernel without a board, and writes `tests/output/forth.uf2`.
- Only a person can load the board, with BOOTSEL. Ask before using its serial port, because a terminal program may have it open.

## Layout

- `src/risc_v_4th/kernel/` - Forth, in assembly language
- `src/risc_v_4th/forth/` - the words written in Forth, compiled each time the kernel starts: `core.fs`, then `assembler.fs`, then `greeting.fs`
- `src/risc_v_4th/metacompiler/` - the kernel's source for Forth's own assembler. `image.fs` has the words that build a new kernel. `tests/test_bootstrap.py` checks that the result is the same as the GNU assembler's kernel
- `src/risc_v_4th/ports/`, `src/risc_v_4th/adapters/` - Python code that builds and runs it
- `tests/` - tests
- `docs/` - documentation for users and developers
- `plan/` - project brief
