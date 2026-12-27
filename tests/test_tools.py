"""Checks the words for looking around inside Forth."""

import shutil

import pytest
from hamcrest import (
    all_of,
    assert_that,
    equal_to,
    has_item,
    has_length,
    less_than_or_equal_to,
)

from tests.answers import answer_to, screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("7 8 9 0 pick . . . .", "9 9 8 7 ok"),
        ("7 8 9 2 pick . . . .", "7 9 8 7 ok"),
    ],
)
def test_pick_copies_an_item(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (".s", "ok"),
        ("1 -2 3 .s", "1 -2 3 ok"),
        # The numbers are still there afterwards.
        ("1 2 .s + .s", "1 2 3 ok"),
        ("255 16 base ! .s", "FF ok"),
    ],
)
def test_stack_is_shown(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


def test_words_lists_the_first_vocabulary() -> None:
    line = "vocabulary mine also mine definitions : one ; : two ; words"
    assert_that(answer_to(line), equal_to("\ntwo one ok"))


def test_words_fits_on_the_screen() -> None:
    lines = answer_to("words").splitlines()
    names = " ".join(lines).split()
    assert_that(names, all_of(has_item("DUP"), has_item("words"), has_item("EXIT")))
    # The last line also has ok on it.
    assert_that(max(len(line) for line in lines), less_than_or_equal_to(75))


TEXT = ': text s" Hello, Forth\t2012!" ;\n'


def test_dump_shows_bytes_and_characters() -> None:
    screen = screen_after(TEXT + "16 base ! text drop u.\ntext dump\n").splitlines()
    start = int(screen[1].split()[-2], 16)
    assert_that(
        screen[3:],
        equal_to(
            [
                f"{start:08X} 48 65 6C 6C 6F 2C 20 46 6F 72 74 68 09 32 30 31 "
                "Hello, Forth.201 ",
                f"{start + 16:08X} 32 21 " + " " * 42 + "2! ok",
            ]
        ),
    )


def test_dump_of_nothing_shows_nothing() -> None:
    assert_that(answer_to("here 0 dump"), equal_to("ok"))


def test_dump_leaves_the_base_and_stack_alone() -> None:
    last_line = screen_after(TEXT + "7 text dump\n10 . . depth .\n").splitlines()[-1]
    assert_that(last_line, equal_to("10 . . depth . 10 7 0 ok"))


def test_every_byte_can_be_shown() -> None:
    line = ": bytes 256 0 do i c, loop ; here bytes 256 dump"
    rows = answer_to(line).splitlines()[1:]
    shown = [int(byte, 16) for row in rows for byte in row[9:56].split()]
    assert_that(rows, has_length(16))
    assert_that(shown, equal_to(list(range(256))))
