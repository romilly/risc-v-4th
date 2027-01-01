"""Checks the words for blocks of source text. QEMU keeps its blocks in memory."""

import re
import shutil

import pytest
from hamcrest import assert_that, contains_string, ends_with, equal_to

from tests.answers import answer_to, screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# The tests below write "line block put text", so that each line says where it goes.
PUT = ": to ( line block -- line ) scr ! ;\n"


def typed(line: str) -> str:
    return re.sub(r"^(\d+) (\d+) put ?", r"\1 \2 to put ", line)


def answer(*lines: str) -> str:
    """Type some lines, and return the answer to the last one."""
    screen = screen_after(PUT + "\n".join(typed(line) for line in lines) + "\n")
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
        # A block can load others, but not for ever.
        (["0 1 put 1 load", "1 load"], "too many blocks are loading each other"),
        (["0 1 put 2 load", "0 2 put 1 load", "1 load"],
         "too many blocks are loading each other"),
        # It forgets how deep it was after a mistake.
        (["0 1 put 1 load", "0 2 put 7 .", *["1 load"] * 3, "2 load"], "7 ok"),
        # A mistake stops the block, and the one that loaded it.
        (["0 1 put 1 . 2 load 3 .", "0 2 put 2 . 5 0 do i . loop 4 .", "1 load"],
         "1 2 do only works inside a definition"),
        (["0 1 put 2 .", "1 load " * 20 + "depth ."], "2 " * 20 + "0 ok"),
    ],
)
def test_loads_blocks(lines: list[str], expected: str) -> None:
    assert_that(answer(*lines), equal_to(expected))


def test_typed_lines_work_after_a_mistake_in_a_block() -> None:
    lines = ["0 1 put frob", "1 load", "blk @ . \\ a comment"]
    screen = screen_after(PUT + "\n".join(typed(line) for line in lines) + "\n")
    assert_that(screen, contains_string("frob ?"))
    assert_that(screen, ends_with("0 ok\n"))


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        # It replaces the whole line, and leaves the others alone.
        (["0 1 put long text", "1 1 put next", "0 1 put new",
          "1 block 8 type 1 block 64 + 5 type"], "new     next ok"),
        (["0 1 put gone", "0 1 put", "1 block 4 type"], "    ok"),
        (["15 1 put   end", "1 block 960 + 5 type"], "  endok"),
        (["0 1 put kept", "empty-buffers 1 block 4 type"], "    ok"),
        (["0 1 put kept", "flush 1 block 4 type"], "keptok"),
        (["1 scr ! 16 put text"], "lines have numbers from 0 to 15"),
        (["1 scr ! -1 put text"], "lines have numbers from 0 to 15"),
        ([f"1 scr ! 0 put {'x' * 65}"], "a line has only 64 characters"),
        ([f"1 scr ! 0 put {'x' * 64}"], "ok"),
        (["0 scr ! 0 put text"], "no such block"),
    ],
)
def test_puts_text_in_a_line(lines: list[str], expected: str) -> None:
    assert_that(answer(*lines), equal_to(expected))


def test_index_shows_the_first_line_of_each_block_that_is_not_empty() -> None:
    shown = answer("0 2 put \\ Two", "9 12 put no title", "1 last-block index")
    lines = [line.rstrip() for line in shown.splitlines()]
    assert_that(lines, equal_to(["", "   2 \\ Two", "  12", "ok"]))
