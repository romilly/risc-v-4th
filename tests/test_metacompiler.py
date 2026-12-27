"""Checks the words that build a new kernel, with small images.

test_bootstrap.py checks whole kernels.
"""

import shutil
import struct

import pytest
from hamcrest import assert_that, ends_with, equal_to

from risc_v_4th.adapters.board import PICO
from risc_v_4th.adapters.metacompiler import SOURCE, metacompile
from risc_v_4th.ports.forth_runner import ForthRunner
from tests.answers import screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

IMAGE_WORDS = (SOURCE / "image.fs").read_text()
START = f"{IMAGE_WORDS}\nalso assembler\n4096 image\n"


def test_loops_go_to_the_right_places() -> None:
    # These addresses are easy to recognise.
    known = """1 known-label enter
2 known-word EXIT
3 known-word BRANCH
4 known-word 0BRANCH
5 known-word DUP
"""
    loops = ":internal loops begin dup until\nbegin dup while dup repeat ;\n"
    screen = screen_after(f"{START}{known}{loops}end-image\nshow-image\n")
    built = bytes.fromhex("".join(screen.splitlines()[-2:]).removesuffix("ok"))
    first_loop, second_loop = (5, 4, 4100), (5, 4, 4136, 5, 3, 4112)
    expected = 1, *first_loop, *second_loop, 2
    assert_that(struct.unpack(f"<{len(built) // 4}I", built), equal_to(expected))


def test_definition_without_an_end_is_reported() -> None:
    # EVALUATE's text has no next line, where the end could be.
    typed = ': try s" : BROKEN dup" evaluate ;\n' + START
    screen = screen_after(f"{typed}try\n")
    assert_that(screen, ends_with("this definition has no end\n"))


@pytest.mark.parametrize("code", ["to missing j,", "word-cell missing"])
def test_name_that_was_never_defined_is_reported(code: str) -> None:
    screen = screen_after(f"{START}{code}\nend-image\n")
    assert_that(screen, ends_with("missing ?\n"))


@pytest.mark.parametrize("code", ["label here", "internal here"])
def test_name_in_the_wrong_place_is_reported(code: str) -> None:
    # QEMU would allow this, but the board stops at a cell that is not aligned.
    screen = screen_after(f"{START}1 c, {code}\n")
    assert_that(screen, ends_with("this is not at a multiple of 4\n"))


class ForthWithAMistake(ForthRunner):
    """Shows what is typed, and ok, but has a complaint about one of the lines."""

    def run(self, source: str) -> str:
        lines = [f"{line} ok" for line in source.splitlines()]
        lines[100] = lines[100].removesuffix("ok") + "this is too far away"
        lines[-1] = "show-image\n00 ok"
        return "\n".join(lines)


def test_mistake_in_the_source_stops_the_build() -> None:
    # Forth leaves out the rest of the line and carries on, so the kernel would be wrong.
    with pytest.raises(RuntimeError, match="this is too far away"):
        metacompile(PICO, ForthWithAMistake())
