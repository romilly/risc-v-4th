"""Makes a file that loads the Forth kernel onto a Pico 2 or a Pico Plus 2 W."""

from pathlib import Path
from tempfile import TemporaryDirectory

from risc_v_4th.adapters.kernel_builder import PICO, build_kernel, run_tool
from risc_v_4th.adapters.uf2 import to_uf2

# Where the RP2350's own memory begins. This must agree with pico.ld.
SRAM = 0x20000000


def make_image() -> bytes:
    """Return what the kernel puts in memory."""
    with TemporaryDirectory() as folder:
        kernel, image = build_kernel(PICO, Path(folder)), Path(folder) / "kernel.bin"
        run_tool(
            ["riscv64-unknown-elf-objcopy", "-O", "binary", str(kernel), str(image)]
        )
        return image.read_bytes()


def write_uf2(path: Path) -> None:
    """Hold down BOOTSEL while plugging the board in, then copy this file to it."""
    path.write_bytes(to_uf2(make_image(), SRAM))
