"""Checks the words for blocks of source text. QEMU keeps its blocks in memory."""

import shutil

import pytest
from hamcrest import assert_that, contains_string, ends_with, equal_to

from tests.answers import answer_to, screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# PUT stores the rest of the typed line in one line of a block.
PUT = """: >line ( line block -- address ) block swap 64 * + ;
: put ( line block "text" -- ) >line dup 64 bl fill 10 parse rot swap move update ;
"""


def answer(*lines: str) -> str:
    """Type some lines after defining PUT, and return the answer to the last one."""
    screen = screen_after(PUT + "\n".join(lines) + "\n")
    return screen.removesuffix("\n").split("\n" + lines[-1] + " ")[-1]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("1 block 1024 + 1- c@ .", "32 ok"),
        ("0 block", "no such block"),
        ("last-block 1+ block", "no such block"),
        ("last-block block drop depth .", "0 ok"),
        # A block that has not been changed is read only once.
        ("65 1 block c! 1 block c@ .", "65 ok"),
        # Changes are kept only after UPDATE.
        ("65 1 block c! 2 block drop 1 block c@ .", "32 ok"),
        ("65 1 block c! update 2 block drop 1 block c@ .", "65 ok"),
        ("65 1 buffer c! update flush 1 block c@ .", "65 ok"),
        ("65 1 block c! update empty-buffers 1 block c@ .", "32 ok"),
        ("65 1 block c! update save-buffers empty-buffers 1 block c@ .", "65 ok"),
        # There is nothing to update yet, so do not write anything.
        ("empty-buffers update flush 1 block c@ .", "32 ok"),
        ("blk @ .", "0 ok"),
    ],
)
def test_keeps_blocks(line: str, expected: str) -> None:
    assert_that(answer_to(line), equal_to(expected))


def test_lists_a_block_with_numbered_lines() -> None:
    shown = answer("0 3 put : hi 5 . ;", "15 3 put hi", "3 list scr @ .")
    lines = [line.rstrip() for line in shown.splitlines()]
    assert_that(lines[:3], equal_to(["", "block 3", " 0 : hi 5 . ;"]))
    assert_that(lines[-2:], equal_to(["15 hi", "3 ok"]))


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        (["0 1 put 2 3 + .", "1 load depth ."], "5 0 ok"),
        (["0 1 put blk @ .", "1 load blk @ ."], "1 0 ok"),
        # A definition can continue on the next line.
        (["0 1 put : six", "1 1 put 6 ;", "1 load six ."], "6 ok"),
        (["0 1 put 1 .", "0 2 put 2 .", "0 3 put 3 .", "1 3 thru"], "1 2 3 ok"),
        # After a block that a block loads, the first one carries on.
        (["0 1 put 1 . 2 load 3 .", "0 2 put 2 .", "1 load 4 ."], "1 2 3 4 ok"),
        # So it does if the block uses other blocks, or EVALUATE.
        (["0 1 put 5 block drop 7 .", "1 load"], "7 ok"),
        (['0 1 put : t s" blk @ ." evaluate ; t blk @ .', "1 load"], "0 1 ok"),
        # A comment goes on to the end of its line of 64 characters.
        (["0 1 put 1 . \\ 2 .", "1 1 put 3 .", "1 load 4 . \\ 5 ."], "1 3 4 ok"),
        # The \ is in the last place of the first line, or the one before. A block is
        # one long line, so the next line must begin with a space if it is the last.
        ([f"0 1 put {'1 .':63}\\", "1 1 put  3 .", "1 load"], "1 3 ok"),
        ([f"0 1 put {'1 .':62}\\", "1 1 put 3 .", "1 load"], "1 3 ok"),
        (["0 load"], "no such block"),
    ],
)
def test_loads_blocks(lines: list[str], expected: str) -> None:
    assert_that(answer(*lines), equal_to(expected))


def test_typed_lines_work_after_a_mistake_in_a_block() -> None:
    lines = ["0 1 put frob", "1 load", "blk @ . \\ a comment"]
    screen = screen_after(PUT + "\n".join(lines) + "\n")
    assert_that(screen, contains_string("frob ?"))
    assert_that(screen, ends_with("0 ok\n"))
