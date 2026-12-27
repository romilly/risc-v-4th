"""Runs the Forth kernel on an emulated RISC-V processor."""

from pathlib import Path
from tempfile import TemporaryDirectory

from risc_v_4th.adapters.kernel_builder import QEMU, THREADS, build_kernel, run_tool
from risc_v_4th.ports.forth_runner import ForthRunner

# Leaving out unused devices and memory makes QEMU start much faster.
MACHINE = ["-machine", "virt", "-bios", "none", "-nodefaults", "-m", "8M"]
# Connect the emulated UART to standard input and output, and nothing else.
CONSOLE = ["-display", "none", "-monitor", "none", "-serial", "stdio"]
EMULATE = ["qemu-system-riscv32", *MACHINE, *CONSOLE]

# The kernel stops at this character, because a UART has no end of file.
END_OF_INPUT = "\x04"


class QemuRunner(ForthRunner):
    """A test can replace the kernel's threads with its own, to try out primitives."""

    def __init__(self, threads: str = THREADS) -> None:
        self.threads = threads

    def run(self, source: str) -> str:
        with TemporaryDirectory() as folder:
            kernel = build_kernel(QEMU, Path(folder), self.threads)
            return run_tool([*EMULATE, "-kernel", str(kernel)], source + END_OF_INPUT)


class QemuImageRunner(ForthRunner):
    """Runs a kernel that is given as the bytes that go in memory."""

    def __init__(self, image: bytes) -> None:
        self.image = image

    def run(self, source: str) -> str:
        with TemporaryDirectory() as folder:
            kernel = Path(folder) / "kernel.bin"
            kernel.write_bytes(self.image)
            return run_tool([*EMULATE, "-kernel", str(kernel)], source + END_OF_INPUT)
