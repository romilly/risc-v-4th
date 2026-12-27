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
- `src/risc_v_4th/forth/core.fs`: the part of Forth that is written in Forth. `assembler.fs`, next to it, is the assembler. The kernel holds the text of both, and compiles it each time it starts. If it has a mistake, Forth reports it at start-up.
- `src/risc_v_4th/metacompiler/`: the kernel again, written for Forth's own assembler. Each part must give the same bytes as the GNU assembler does. It has all the machine code, and some of the words that are written in ordinary Forth, but not yet the data or the other words. For now, any change to these parts of the kernel must be made in both places.
- `src/risc_v_4th/adapters/`: Python code that builds the kernel, runs it under QEMU and makes the UF2 file.
- `tests/`: `test_text_interpreter.py` types lines at Forth and checks its answers. `test_forth_2012.py` runs the standard's own tests of the Core words. Most of the others test single words.

## Try some Forth without a board

In Python or a Jupyter notebook:

```python
from risc_v_4th.adapters.qemu_runner import QemuRunner

print(QemuRunner().run("1 2 + .\n"))
```

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
