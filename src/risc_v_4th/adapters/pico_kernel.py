"""Makes a file that loads the Forth kernel onto a Pico 2 or a Pico Plus 2 W."""

from pathlib import Path

from risc_v_4th.adapters.board import PICO
from risc_v_4th.adapters.qemu_runner import current_kernel
from risc_v_4th.adapters.uf2 import to_uf2

# Where the RP2350's own memory begins. This must agree with constants_pico.fs.
SRAM = 0x20000000
# Where its flash begins. Flash keeps what is in it when the power is off.
FLASH = 0x10000000


def make_image() -> bytes:
    """Return what the kernel puts in memory."""
    return current_kernel(PICO)


def write_uf2(path: Path, address: int = SRAM) -> None:
    """Hold down BOOTSEL while plugging the board in, then copy this file to it.

    From SRAM, Forth runs until the power goes off. From FLASH, it also starts whenever
    the board has power, because the chip copies it into its memory.
    """
    path.write_bytes(to_uf2(make_image(), address))
