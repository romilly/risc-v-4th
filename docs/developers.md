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

- `src/risc_v_4th/kernel/`: Forth itself, in assembly language. Files ending in `_qemu` or `_pico` are for one board.
- `src/risc_v_4th/forth/core.fs`: the part of Forth that is written in Forth. `assembler.fs`, next to it, is the assembler, and `greeting.fs` prints the name and version. The kernel holds the text of all three, and compiles it each time it starts. If it has a mistake, Forth reports it at start-up.
- `src/risc_v_4th/metacompiler/`: the kernel again, written in Forth and for Forth's own assembler. Forth can build itself from this. The result must have the same bytes as the GNU assembler's kernel, so any change to the kernel must be made in both places.
- `src/risc_v_4th/adapters/`: Python code that builds the kernel, runs it under QEMU and makes the UF2 file.
- `tests/`: `test_text_interpreter.py` types lines at Forth and checks its answers. `test_forth_2012.py` runs the standard's own tests of the Core words. Most of the others test single words.

## Try some Forth without a board

In Python or a Jupyter notebook:

```python
from risc_v_4th.adapters.qemu_runner import QemuRunner

print(QemuRunner().run("1 2 + .\n"))
```

## Let Forth build itself

This types the kernel's source at a running Forth, which builds a new kernel. Then it runs the new one:

```python
from risc_v_4th.adapters.kernel_builder import QEMU
from risc_v_4th.adapters.metacompiler import metacompile
from risc_v_4th.adapters.qemu_runner import QemuImageRunner, QemuRunner

second_generation = metacompile(QEMU, QemuRunner())
print(QemuImageRunner(second_generation).run("1 2 + .\n"))
```

`metacompile(PICO, QemuRunner())` builds the Pico's kernel in the same way. This also sends the text of `core.fs`, `assembler.fs` and `greeting.fs`, which the new kernel will hold. So you can change those files without using the GNU assembler.

A board can build its own kernel too. [Load Forth](load-the-board.md) again before each build, because the last one leaves its own version of `:` behind. Then close the terminal, so that Python can use the serial port:

```python
from pathlib import Path

from risc_v_4th.adapters.kernel_builder import PICO
from risc_v_4th.adapters.metacompiler import metacompile
from risc_v_4th.adapters.pico_kernel import SRAM
from risc_v_4th.adapters.serial_runner import SerialRunner
from risc_v_4th.adapters.uf2 import to_uf2

kernel = metacompile(PICO, SerialRunner("/dev/ttyUSB0"))
Path("tests/output/self-built.uf2").write_bytes(to_uf2(kernel, SRAM))
```

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
