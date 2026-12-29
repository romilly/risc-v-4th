# For developers

Read the [project brief](https://github.com/romilly/risc-v-4th/blob/main/plan/PROJECT_BRIEF.md) first. It holds the design, the decisions and the milestones.

## Set up

You need Python 3.12 or later, QEMU, and the RISC-V assembler and linker. On Ubuntu or Linux Mint:

```bash
sudo apt install qemu-system-misc binutils-riscv64-unknown-elf
git clone https://github.com/romilly/risc-v-4th.git
cd risc-v-4th
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-test.txt
pip install -e .
pytest
pyright
```

The tests that need QEMU are skipped if it is not installed. No board is needed.

## Where things are

- `src/risc_v_4th/metacompiler/`: the kernel, written in Forth and for Forth's own assembler. Files ending in `_qemu` or `_pico` are for one board. `image.fs` has the words that build a new kernel from the others.
- `src/risc_v_4th/forth/core.fs`: the part of Forth that is written in Forth. `assembler.fs`, next to it, is the assembler, `tools.fs` has words that show the stack, memory and how a word is made, `wait.fs` has `ms`, and `greeting.fs` prints the name and version. Files ending in `_qemu` or `_pico` are for one board: they have its timer, and the Pico's pins. The kernel holds the text of all of these, and compiles it each time it starts. If it has a mistake, Forth reports it at start-up.
- `src/risc_v_4th/first_kernel/`: version 0.2.0 of the kernel, for the GNU assembler. It is frozen, and its only use is to build the current one.
- `src/risc_v_4th/domain/`: the `forth` command's prompt, and how it loads files. `ports/` has what it needs from the outside world, and `adapters/` connects it to a serial port, QEMU and the keyboard.
- `src/risc_v_4th/adapters/` also has the Python code that builds the kernel, runs it under QEMU and makes the UF2 file.
- `tests/`: `test_text_interpreter.py` types lines at Forth and checks its answers. `test_forth_2012.py` runs the standard's own tests of the Core words. Most of the others test single words.

## Make the files for the board

```bash
pytest tests/test_pico_kernel.py
```

This builds the Pico's kernel under QEMU, and writes `forth.uf2` and `forth-flash.uf2` in `tests/output`. [Load Forth onto the board](load-the-board.md) says what to do with them.

The same files are in `docs/downloads`, for people to download. A test fails if they do not match the source, so copy the new ones there after you change the kernel:

```bash
cp tests/output/forth.uf2 tests/output/forth-flash.uf2 docs/downloads/
```

The simulated Pico on the website needs the kernel too. `pytest tests/test_web_page.py` checks that, and writes it in `tests/output`:

```bash
cp tests/output/kernel.bin docs/web/
```

## Try some Forth without a board

In Python or a Jupyter notebook:

```python
from risc_v_4th.adapters.qemu_runner import QemuRunner

print(QemuRunner().run("1 2 + .\n"))
```

## Let Forth build itself

[How Forth builds itself](metacompiler.md) explains the ideas.

The GNU assembler builds the first kernel, which builds the current one. `QemuRunner` does both of these the first time that you use it.

The current kernel can also build itself. This types the kernel's source at a running Forth, which builds a new kernel. Then it runs the new one:

```python
from risc_v_4th.adapters.board import QEMU
from risc_v_4th.adapters.metacompiler import metacompile
from risc_v_4th.adapters.qemu_runner import QemuImageRunner, QemuRunner

second_generation = metacompile(QEMU, QemuRunner())
print(QemuImageRunner(second_generation).run("1 2 + .\n"))
```

`metacompile(PICO, QemuRunner())` builds the Pico's kernel in the same way. This also sends the text of the board's Forth files, which the new kernel will hold.

A board can build its own kernel too. [Load Forth](load-the-board.md) again before each build, because the last one leaves its own version of `:` behind. Then close the terminal, so that Python can use the serial port. This example is for a [serial cable](load-the-board.md#use-a-serial-cable-instead):

```python
from pathlib import Path

from risc_v_4th.adapters.board import PICO
from risc_v_4th.adapters.metacompiler import metacompile
from risc_v_4th.adapters.pico_kernel import SRAM
from risc_v_4th.adapters.serial_runner import SerialRunner
from risc_v_4th.adapters.uf2 import to_uf2

kernel = metacompile(PICO, SerialRunner("/dev/ttyUSB0"))
Path("tests/output/self-built.uf2").write_bytes(to_uf2(kernel, SRAM))
```

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
