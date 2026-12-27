"""Assembles and links the Forth kernel for each kind of board."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

KERNEL = Path(__file__).parent.parent / "kernel"
FORTH_SOURCE = Path(__file__).parent.parent / "forth"
HEADERS = "headers.s"
SHARED_FILES = [
    "start.s",
    "primitives.s",
    "arithmetic.s",
    "logic.s",
    "memory.s",
    "text.s",
    "numbers.s",
    "interpreter.s",
    "compiler.s",
    "core_source.s",
    "dictionary.s",
]
THREADS = (KERNEL / "threads.s").read_text()

# Compressed instructions are not used, so every instruction is 4 bytes.
TARGET = ["-march=rv32ima_zifencei", "-mabi=ilp32"]
# The kernel includes the text of the words that are written in Forth.
ASSEMBLE = ["riscv64-unknown-elf-as", *TARGET, "-I", str(FORTH_SOURCE)]
LINK = ["riscv64-unknown-elf-ld", "-m", "elf32lriscv"]

# A mistake in Forth can make it run for ever.
TIME_LIMIT = 10


@dataclass(frozen=True)
class Board:
    """The files that differ from one board to another.

    The headers make no code, so a board runs the first of its start-up files
    first. If it has none, it runs start.s.
    """

    start_files: tuple[str, ...]
    console_file: str
    linker_script: str


QEMU = Board((), "console_qemu.s", "qemu.ld")
PICO = Board(
    ("start_pico.s", "clock_pico.s", "uart_pico.s"), "console_pico.s", "pico.ld"
)


def build_kernel(board: Board, folder: Path, threads: str = THREADS) -> Path:
    names = [HEADERS, *board.start_files, *SHARED_FILES, board.console_file]
    files = [(KERNEL / name).read_text() for name in names]
    assembly = "\n".join([*files, threads])
    code, kernel = folder / "kernel.o", folder / "kernel.elf"
    run_tool([*ASSEMBLE, "-", "-o", str(code)], assembly)
    script = str(KERNEL / board.linker_script)
    run_tool([*LINK, "-T", script, str(code), "-o", str(kernel)])
    return kernel


def kernel_bytes(board: Board) -> bytes:
    """Return what goes in the board's memory, from the kernel's first address."""
    with TemporaryDirectory() as name:
        folder = Path(name)
        binary = folder / "kernel.bin"
        objcopy = ["riscv64-unknown-elf-objcopy", "-O", "binary"]
        run_tool([*objcopy, str(build_kernel(board, folder)), str(binary)])
        return binary.read_bytes()


def find_labels(kernel: Path) -> dict[str, int]:
    """Return the address of every label in a kernel."""
    lines = run_tool(["riscv64-unknown-elf-nm", str(kernel)]).splitlines()
    return {name: int(address, 16) for address, _, name in map(str.split, lines)}


def run_tool(command: list[str], input_text: str = "") -> str:
    result = subprocess.run(
        command, input=input_text, capture_output=True, text=True, timeout=TIME_LIMIT
    )
    if result.returncode != 0:
        raise RuntimeError(f"{command[0]} failed:\n{result.stderr}")
    return result.stdout
