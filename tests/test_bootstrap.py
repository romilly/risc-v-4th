"""Checks that Forth can build itself.

Generation 1 is the kernel that the GNU assembler builds. It runs the metacompiler,
which builds generation 2. Then generation 2 runs the metacompiler too, which builds
generation 3.
"""

import shutil
from functools import cache

import pytest
from hamcrest import assert_that, ends_with, equal_to

from risc_v_4th.adapters.kernel_builder import PICO, QEMU, Board, kernel_bytes
from risc_v_4th.adapters.metacompiler import CORE_TEXT, metacompile
from risc_v_4th.adapters.qemu_runner import QemuImageRunner, QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

BOARDS = pytest.mark.parametrize("board", [QEMU, PICO], ids=["qemu", "pico"])


@cache
def second_generation(board: Board) -> bytes:
    return metacompile(board, QemuRunner())


# Comparing hashes would hide where the first difference is, and comparing everything
# would show too much.
def first_difference(built: bytes, expected: bytes) -> tuple[int, bytes, bytes] | None:
    """Return the first place where two kernels differ, and some bytes from there."""
    for place in range(0, max(len(built), len(expected)), 16):
        parts = built[place : place + 16], expected[place : place + 16]
        if parts[0] != parts[1]:
            return place, *parts
    return None


@BOARDS
def test_second_generation_is_the_same_as_the_first(board: Board) -> None:
    difference = first_difference(second_generation(board), kernel_bytes(board))
    assert_that(difference, equal_to(None))


@BOARDS
def test_third_generation_is_the_same_as_the_second(board: Board) -> None:
    runner = QemuImageRunner(second_generation(QEMU))
    difference = first_difference(metacompile(board, runner), second_generation(board))
    assert_that(difference, equal_to(None))


def test_second_generation_runs_forth() -> None:
    typed = ": square dup * ; 7 square ."
    screen = QemuImageRunner(second_generation(QEMU)).run(f"{typed}\n")
    assert_that(screen, ends_with(f"\n{typed} 49 ok\n"))


def test_new_text_does_not_need_the_gnu_assembler() -> None:
    changed = CORE_TEXT.replace("risc-v-4th 0.1.0", "This is new")
    changed += ": thrice dup dup + + ;\n"
    kernel = metacompile(QEMU, QemuRunner(), changed)
    screen = QemuImageRunner(kernel).run("5 thrice .\n")
    assert_that(screen, equal_to("This is new\n5 thrice . 15 ok\n"))
