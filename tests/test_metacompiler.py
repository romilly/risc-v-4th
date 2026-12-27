"""Checks the words that build a new kernel, with small images.

test_bootstrap.py checks whole kernels.
"""

import shutil
import struct

import pytest
from hamcrest import assert_that, ends_with, equal_to

from risc_v_4th.adapters.metacompiler import SOURCE
from risc_v_4th.adapters.qemu_runner import QemuRunner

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
    screen = QemuRunner().run(f"{START}{known}{loops}end-image\nshow-image\n")
    built = bytes.fromhex("".join(screen.splitlines()[-2:]).removesuffix("ok"))
    first_loop, second_loop = (5, 4, 4100), (5, 4, 4136, 5, 3, 4112)
    expected = 1, *first_loop, *second_loop, 2
    assert_that(struct.unpack(f"<{len(built) // 4}I", built), equal_to(expected))


def test_definition_without_an_end_is_reported() -> None:
    # EVALUATE's text has no next line, where the end could be.
    typed = ': try s" : BROKEN dup" evaluate ;\n' + START
    screen = QemuRunner().run(f"{typed}try\n")
    assert_that(screen, ends_with("this definition has no end\n"))


@pytest.mark.parametrize("code", ["to missing j,", "word-cell missing"])
def test_name_that_was_never_defined_is_reported(code: str) -> None:
    screen = QemuRunner().run(f"{START}{code}\nend-image\n")
    assert_that(screen, ends_with("missing ?\n"))
