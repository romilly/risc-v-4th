"""Builds the first kernel with the GNU assembler.

This kernel is frozen. It is only used to build the current kernel, by running the
metacompiler. See metacompiler.py.
"""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from risc_v_4th.adapters.board import Board

SOURCE = Path(__file__).parent.parent / "first_kernel"
SHARED_FILES = [
    "start",
    "primitives",
    "arithmetic",
    "logic",
    "memory",
    "text",
    "numbers",
    "interpreter",
    "compiler",
    "core_source",
    "dictionary",
]

# Compressed instructions are not used, so every instruction is 4 bytes.
TARGET = ["-march=rv32ima_zifencei", "-mabi=ilp32"]
# The kernel includes the text of the words that are written in Forth.
ASSEMBLE = ["riscv64-unknown-elf-as", *TARGET, "-I", str(SOURCE)]
LINK = ["riscv64-unknown-elf-ld", "-m", "elf32lriscv"]
COPY_BYTES = ["riscv64-unknown-elf-objcopy", "-O", "binary"]

# A mistake in Forth can make it run for ever.
TIME_LIMIT = 10


def first_kernel(board: Board) -> bytes:
    """Return what goes in the board's memory, from the kernel's first address."""
    names = [
        "headers",
        *board.start_files,
        *SHARED_FILES,
        board.console_file,
        "threads",
    ]
    assembly = "\n".join((SOURCE / f"{name}.s").read_text() for name in names)
    script = str(SOURCE / f"{board.name}.ld")
    with TemporaryDirectory() as name:
        folder = Path(name)
        code, linked = str(folder / "kernel.o"), str(folder / "kernel.elf")
        binary = folder / "kernel.bin"
        run_tool([*ASSEMBLE, "-", "-o", code], assembly)
        run_tool([*LINK, "-T", script, code, "-o", linked])
        run_tool([*COPY_BYTES, linked, str(binary)])
        return binary.read_bytes()


def run_tool(command: list[str], input_text: str = "") -> str:
    result = subprocess.run(
        command, input=input_text, capture_output=True, text=True, timeout=TIME_LIMIT
    )
    if result.returncode != 0:
        raise RuntimeError(f"{command[0]} failed:\n{result.stderr}")
    return result.stdout
