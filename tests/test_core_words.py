"""Checks the standard's Core words that core.fs defines."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("( a comment)1234 .", "1234 ok"),
        (": pc1 ( a comment)1234 ; pc1 .", "1234 ok"),
        ("() 5 .", "() ?"),
        ("( ) 5 . ( 6 . ", "5 ok"),
    ],
)
def test_parentheses_hold_a_comment(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("here 5 allot here swap - .", "5 ok"),
        ("here 8 allot -8 allot here - .", "0 ok"),
        ("here 1 c, 2 c, 3 c, 4 c, @ 67305985 - .", "0 ok"),
        ("8 aligned . 9 aligned . 11 aligned .", "8 12 12 ok"),
        ("1 allot align here 3 and .", "0 ok"),
        # A new word is aligned, even if the last data was not. The Pico needs it.
        ("1 c, create x 2 c, create y 3 , : z y @ ; x 3 and . y 3 and . z .",
         "0 0 3 ok"),
        ("3 cells . 8 cell+ . 3 chars . 8 char+ .", "12 12 3 9 ok"),
        ("create x here ' x >body - .", "0 ok"),
    ],
)
def test_words_for_data_space(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("variable v 123 v ! v @ .", "123 ok"),
        ("variable v 5 v ! -7 v +! v @ .", "-2 ok"),
        ("123 constant x : equ constant ; x equ y y .", "123 ok"),
        # The top number is stored first.
        ("create p 2 cells allot 1 2 p 2! p @ . p cell+ @ . p 2@ . .", "2 1 2 1 ok"),
    ],
)
def test_words_that_store_numbers(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


SMALLEST = "-2147483648"
LARGEST = "2147483647"


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # The top item is printed first.
        ("1 2 3 2drop . depth .", "1 0 ok"),
        ("1 2 2dup . . . .", "2 1 2 1 ok"),
        ("1 2 3 4 2swap . . . .", "2 1 4 3 ok"),
        ("1 2 3 4 2over . . . . . .", "2 1 4 3 2 1 ok"),
        ("7 0 ?dup . .", "0 7 ok"),
        ("7 -1 ?dup . . .", "-1 -1 7 ok"),
    ],
)
def test_words_for_pairs_of_items(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("5 1+ . 5 1- .", "6 4 ok"),
        ("5 negate . -5 negate .", "-5 5 ok"),
        ("0 invert . 5 invert .", "-1 -6 ok"),
        ("5 abs . -5 abs . 0 abs .", "5 5 0 ok"),
        (f"{SMALLEST} abs u.", "2147483648 ok"),
        ("4000 2* . -1 2* .", "8000 -2 ok"),
        # The sign is kept, and the result is rounded down.
        ("4000 2/ . 1 2/ . -1 2/ . -7 2/ .", "2000 0 -1 -4 ok"),
        ("5 s>d . . -5 s>d . .", "0 5 -1 -5 ok"),
    ],
)
def test_words_that_change_one_number(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("1 0 > . 0 1 > . 1 1 > .", "-1 0 0 ok"),
        (f"{LARGEST} {SMALLEST} > . {SMALLEST} {LARGEST} > .", "-1 0 ok"),
        ("1 2 max . 2 1 max . -1 1 max . 1 1 max .", "2 2 1 1 ok"),
        ("1 2 min . 2 1 min . -1 1 min . 1 1 min .", "1 1 -1 1 ok"),
        (f"{LARGEST} {SMALLEST} max . {LARGEST} {SMALLEST} min .",
         f"{LARGEST} {SMALLEST} ok"),
    ],
)
def test_words_that_compare_two_numbers(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))
