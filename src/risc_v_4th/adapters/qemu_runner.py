"""Runs the Forth kernel on an emulated RISC-V processor."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from risc_v_4th.ports.forth_runner import ForthRunner

KERNEL = Path(__file__).parent.parent / "kernel"
# The files are joined in this order. The first makes no code, so QEMU begins at
# the start of the second.
KERNEL_FILES = [
    "headers.s",
    "start.s",
    "primitives.s",
    "arithmetic.s",
    "logic.s",
    "memory.s",
    "text.s",
    "numbers.s",
    "interpreter.s",
    "dictionary.s",
    "console_qemu.s",
]
THREADS = (KERNEL / "threads.s").read_text()

# Compressed instructions are not used, so every instruction is 4 bytes.
ASSEMBLE = ["riscv64-unknown-elf-as", "-march=rv32ima", "-mabi=ilp32"]
LINK = ["riscv64-unknown-elf-ld", "-m", "elf32lriscv", "-T", str(KERNEL / "qemu.ld")]

# Leaving out unused devices and memory makes QEMU start much faster.
MACHINE = ["-machine", "virt", "-bios", "none", "-nodefaults", "-m", "8M"]
# Connect the emulated UART to standard input and output, and nothing else.
CONSOLE = ["-display", "none", "-monitor", "none", "-serial", "stdio"]
EMULATE = ["qemu-system-riscv32", *MACHINE, *CONSOLE]

# The kernel stops at this character, because a UART has no end of file.
END_OF_INPUT = "\x04"

# A mistake in Forth can make it run for ever.
TIME_LIMIT = 10


class QemuRunner(ForthRunner):
    """A test can replace the kernel's threads with its own, to try out primitives."""

    def __init__(self, threads: str = THREADS) -> None:
        self.threads = threads

    def run(self, source: str) -> str:
        with TemporaryDirectory() as folder:
            kernel = build_kernel(self.threads, Path(folder))
            return run_tool([*EMULATE, "-kernel", str(kernel)], source + END_OF_INPUT)


def build_kernel(threads: str, folder: Path) -> Path:
    files = [(KERNEL / name).read_text() for name in KERNEL_FILES]
    assembly = "\n".join([*files, threads])
    code, kernel = folder / "kernel.o", folder / "kernel.elf"
    run_tool([*ASSEMBLE, "-", "-o", str(code)], assembly)
    run_tool([*LINK, str(code), "-o", str(kernel)])
    return kernel


def run_tool(command: list[str], input_text: str = "") -> str:
    result = subprocess.run(
        command, input=input_text, capture_output=True, text=True, timeout=TIME_LIMIT
    )
    if result.returncode != 0:
        raise RuntimeError(f"{command[0]} failed:\n{result.stderr}")
    return result.stdout
