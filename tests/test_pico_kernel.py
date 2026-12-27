"""Checks what can be checked without a board."""

import struct
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to, less_than

from risc_v_4th.adapters.kernel_builder import PICO, build_kernel, find_labels
from risc_v_4th.adapters.pico_kernel import SRAM, make_image, write_uf2

# The smallest marker for a RISC-V program, from table 504 in the RP2350 datasheet.
MARKER = struct.pack("<5I", 0xFFFFDED3, 0x11010142, 0x000001FF, 0, 0xAB123579)

OUTPUT = Path(__file__).parent / "output"


def test_chip_can_recognise_the_kernel() -> None:
    place = make_image().index(MARKER)
    assert_that(place % 4, equal_to(0))
    assert_that(place, less_than(4096))


def test_start_up_code_is_first(tmp_path: Path) -> None:
    # The chip starts running at the first address that the UF2 file loads.
    labels = find_labels(build_kernel(PICO, tmp_path))
    assert_that(labels["start_board"], equal_to(SRAM))


@pytest.mark.parametrize(
    "label",
    [
        "forth_words",
        "first_thread",
        "base_contents",
        "state_contents",
        "here_contents",
        "make_header",
        "reveal",
        "find_name",
        "set_source",
        "unknown_name",
        "load_core",
        "split_line",
        "dictionary_space",
    ],
)
def test_cells_are_aligned(label: str, tmp_path: Path) -> None:
    labels = find_labels(build_kernel(PICO, tmp_path))
    assert_that(labels[label] % 4, equal_to(0))


def test_uf2_file_holds_the_kernel() -> None:
    """This leaves a file that can be copied to the board."""
    OUTPUT.mkdir(exist_ok=True)
    write_uf2(OUTPUT / "forth.uf2")
    uf2 = (OUTPUT / "forth.uf2").read_bytes()
    payloads = [uf2[start + 32 : start + 288] for start in range(0, len(uf2), 512)]
    image = make_image()
    assert_that(b"".join(payloads)[: len(image)], equal_to(image))
