"""Checks what can be checked without a board."""

import struct
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.pico_kernel import FLASH, SRAM, make_image, write_uf2
from risc_v_4th.adapters.uf2 import to_uf2

# The marker that the chip looks for. Table numbers are from the RP2350 datasheet.
START_OF_MARKER = 0xFFFFDED3
RISCV_PROGRAM = 0x11010142  # table 504
LOAD_MAP = 0x01000406  # one entry, with a relative address (table 505)
ENTRY_POINT = 0x00000344  # where to start, and the first stack pointer (table 497)
END_OF_ITEMS = 0x000008FF  # the items above take 8 words
END_OF_MARKER = 0xAB123579

OUTPUT = Path(__file__).parent / "output"
DOWNLOADS = Path(__file__).parent.parent / "docs" / "downloads"


def marker() -> tuple[int, ...]:
    """Return the cells of the marker, which follows the first three instructions."""
    return struct.unpack("<12I", make_image()[12:60])


def test_chip_can_recognise_the_kernel() -> None:
    # It must be in the first 4096 bytes.
    cells = marker()
    assert_that(cells[:2], equal_to((START_OF_MARKER, RISCV_PROGRAM)))
    assert_that(cells[9:], equal_to((END_OF_ITEMS, 0, END_OF_MARKER)))


def test_chip_starts_the_copy_in_memory() -> None:
    # Without this, the chip would run the copy that is still in flash. That cannot
    # work, because Forth changes its own variables.
    assert_that(marker()[2:4], equal_to((ENTRY_POINT, SRAM)))


def test_chip_can_copy_the_kernel_from_flash() -> None:
    """Follow the load map, as the chip does when it starts from flash."""
    image = make_image()
    place = image.index(struct.pack("<I", LOAD_MAP))
    distance, destination, length = struct.unpack("<iII", image[place + 4 : place + 16])
    # The kernel starts this far from the load map, wherever it is stored.
    assert_that(place + distance, equal_to(0))
    assert_that(destination, equal_to(SRAM))
    assert_that(length, equal_to(len(image)))
    assert_that(length % 4, equal_to(0))


@pytest.mark.parametrize(("place", "mark"), [(SRAM, 0), (FLASH, 1)])
def test_forth_can_tell_whether_it_is_kept_in_flash(place: int, mark: int) -> None:
    # The cell after the marker says so. Everything else is the same.
    image, usual = make_image(place), make_image()
    assert_that(struct.unpack("<I", image[60:64]), equal_to((mark,)))
    assert_that((image[:60], image[64:]), equal_to((usual[:60], usual[64:])))


def contents(uf2: bytes) -> tuple[int, bytes]:
    """Return the first address in a UF2 file, and everything that it holds."""
    blocks = [uf2[start : start + 512] for start in range(0, len(uf2), 512)]
    (address,) = struct.unpack("<I", blocks[0][12:16])
    return address, b"".join(block[32:288] for block in blocks)


UF2_FILES = [("forth.uf2", SRAM), ("forth-flash.uf2", FLASH)]


@pytest.mark.parametrize(("name", "place"), UF2_FILES)
def test_uf2_files_hold_the_kernel(name: str, place: int) -> None:
    """This leaves files that can be copied to the board."""
    OUTPUT.mkdir(exist_ok=True)
    image = make_image(place)
    write_uf2(OUTPUT / name, place)
    address, held = contents((OUTPUT / name).read_bytes())
    assert_that(address, equal_to(place))
    assert_that(held[: len(image)], equal_to(image))


@pytest.mark.parametrize(("name", "place"), UF2_FILES)
def test_downloads_are_up_to_date(name: str, place: int) -> None:
    download = DOWNLOADS / name
    is_current = download.exists() and download.read_bytes() == to_uf2(
        make_image(place), place
    )
    assert is_current, f"Copy tests/output/{name} to docs/downloads"
