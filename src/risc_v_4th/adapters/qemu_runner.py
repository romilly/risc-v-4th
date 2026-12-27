"""Runs a Forth kernel on an emulated RISC-V processor."""

from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from risc_v_4th.adapters.board import QEMU, Board
from risc_v_4th.adapters.first_kernel import first_kernel, run_tool
from risc_v_4th.adapters.metacompiler import metacompile
from risc_v_4th.ports.forth_runner import ForthRunner

# Leaving out unused devices and memory makes QEMU start much faster.
MACHINE = ["-machine", "virt", "-bios", "none", "-nodefaults", "-m", "8M"]
# Connect the emulated UART to standard input and output, and nothing else.
CONSOLE = ["-display", "none", "-monitor", "none", "-serial", "stdio"]
EMULATE = ["qemu-system-riscv32", *MACHINE, *CONSOLE]

# The kernel stops at this character, because a UART has no end of file.
END_OF_INPUT = "\x04"
# It sends this each time that it is ready for a line. It is not for people to see.
READY = "\x11"


class QemuImageRunner(ForthRunner):
    """Runs a kernel that is given as the bytes that go in memory."""

    def __init__(self, image: bytes) -> None:
        self.image = image

    def run(self, source: str) -> str:
        with TemporaryDirectory() as folder:
            kernel = Path(folder) / "kernel.bin"
            kernel.write_bytes(self.image)
            command = [*EMULATE, "-kernel", str(kernel)]
            return run_tool(command, source + END_OF_INPUT).replace(READY, "")


@cache
def current_kernel(board: Board) -> bytes:
    """Return the current kernel for a board, which the first kernel builds."""
    return metacompile(board, QemuImageRunner(first_kernel(QEMU)))


class QemuRunner(QemuImageRunner):
    """Runs the current kernel."""

    def __init__(self) -> None:
        super().__init__(current_kernel(QEMU))
