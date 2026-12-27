"""Makes a file that loads the Forth kernel onto a Pico 2 or a Pico Plus 2 W."""

from pathlib import Path

from risc_v_4th.adapters.board import PICO
from risc_v_4th.adapters.qemu_runner import current_kernel
from risc_v_4th.adapters.uf2 import to_uf2

# Where the RP2350's own memory begins. This must agree with constants_pico.fs.
SRAM = 0x20000000


def make_image() -> bytes:
    """Return what the kernel puts in memory."""
    return current_kernel(PICO)


def write_uf2(path: Path) -> None:
    """Hold down BOOTSEL while plugging the board in, then copy this file to it."""
    path.write_bytes(to_uf2(make_image(), SRAM))
