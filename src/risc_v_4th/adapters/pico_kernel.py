"""Makes a file that loads the Forth kernel onto a Pico 2 or a Pico Plus 2 W."""

from pathlib import Path

from risc_v_4th.adapters.board import PICO
from risc_v_4th.adapters.qemu_runner import current_kernel
from risc_v_4th.adapters.uf2 import to_uf2

# Where the RP2350's own memory begins. This must agree with constants_pico.fs.
SRAM = 0x20000000
# Where its flash begins. Flash keeps what is in it when the power is off.
FLASH = 0x10000000


# The cell after the marker in start_pico.fs is 1 if the kernel is kept in flash.
MARK = 60


def make_image(address: int = SRAM) -> bytes:
    """Return what the kernel puts in memory, if its file is for this address."""
    image = current_kernel(PICO)
    mark = int(address == FLASH).to_bytes(4, "little")
    return image[:MARK] + mark + image[MARK + 4 :]


def write_uf2(path: Path, address: int = SRAM) -> None:
    """Hold down BOOTSEL while plugging the board in, then copy this file to it.

    From SRAM, Forth runs until the power goes off. From FLASH, it also starts whenever
    the board has power, because the chip copies it into its memory. Only that one loads
    block 1 when it starts.
    """
    path.write_bytes(to_uf2(make_image(address), address))
