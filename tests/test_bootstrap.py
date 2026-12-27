"""Checks that Forth can build itself.

The first kernel is built by the GNU assembler, and never changes. It runs the
metacompiler, which builds the current kernel: the second generation. That runs the
metacompiler too, and builds the third generation.
"""

import shutil

import pytest
from hamcrest import assert_that, ends_with, equal_to

from risc_v_4th.adapters.board import PICO, QEMU, Board
from risc_v_4th.adapters.metacompiler import core_text, metacompile
from risc_v_4th.adapters.qemu_runner import (
    QemuImageRunner,
    QemuRunner,
    current_kernel,
)

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


# Comparing everything at once would show too much.
def first_difference(built: bytes, expected: bytes) -> tuple[int, bytes, bytes] | None:
    """Return the first place where two kernels differ, and some bytes from there."""
    for place in range(0, max(len(built), len(expected)), 16):
        parts = built[place : place + 16], expected[place : place + 16]
        if parts[0] != parts[1]:
            return place, *parts
    return None


@pytest.mark.parametrize("board", [QEMU, PICO], ids=["qemu", "pico"])
def test_third_generation_is_the_same_as_the_second(board: Board) -> None:
    third_generation = metacompile(board, QemuRunner())
    difference = first_difference(third_generation, current_kernel(board))
    assert_that(difference, equal_to(None))


def test_new_kernel_holds_the_text_that_was_sent() -> None:
    changed = core_text(QEMU) + ".( This is new) cr\n: thrice dup dup + + ;\n"
    kernel = metacompile(QEMU, QemuRunner(), changed)
    screen = QemuImageRunner(kernel).run("5 thrice .\n")
    assert_that(screen, ends_with("\nThis is new\n5 thrice . 15 ok\n"))
