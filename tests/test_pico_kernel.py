"""Checks what can be checked without a board."""

import struct
from pathlib import Path

from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.pico_kernel import make_image, write_uf2

# The smallest marker for a RISC-V program, from table 504 in the RP2350 datasheet.
MARKER = struct.pack("<5I", 0xFFFFDED3, 0x11010142, 0x000001FF, 0, 0xAB123579)

OUTPUT = Path(__file__).parent / "output"


def test_chip_can_recognise_the_kernel() -> None:
    # It must be in the first 4096 bytes. The chip starts running at the first address,
    # so the three instructions that start the board come before the marker.
    assert_that(make_image().index(MARKER), equal_to(12))


def test_uf2_file_holds_the_kernel() -> None:
    """This leaves a file that can be copied to the board."""
    OUTPUT.mkdir(exist_ok=True)
    write_uf2(OUTPUT / "forth.uf2")
    uf2 = (OUTPUT / "forth.uf2").read_bytes()
    payloads = [uf2[start + 32 : start + 288] for start in range(0, len(uf2), 512)]
    image = make_image()
    assert_that(b"".join(payloads)[: len(image)], equal_to(image))
