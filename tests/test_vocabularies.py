"""Checks the words that choose where Forth looks for names."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# A vocabulary with its own meaning for X. The usual one gives 1.
TWO_MEANINGS = ": x 1 ; vocabulary mine also mine definitions : x 2 ; "


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (TWO_MEANINGS + "x .", "2 ok"),
        (TWO_MEANINGS + "previous x .", "1 ok"),
        (TWO_MEANINGS + "forth x .", "1 ok"),
        (TWO_MEANINGS + "only x . also mine x .", "1 2 ok"),
        # New words go into the first vocabulary only after DEFINITIONS.
        (TWO_MEANINGS + "previous definitions : y 3 ; only y .", "3 ok"),
        (TWO_MEANINGS + "previous : y 3 ; only y .", "y ?"),
    ],
)
def test_vocabularies_keep_names_apart(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("get-order . forth-wordlist = . get-current forth-wordlist = .", "1 -1 -1 ok"),
        ("also also get-order . 2drop drop previous get-order .", "3 2 ok"),
        ("wordlist wordlist = .", "0 ok"),
        ("bl word dup count wordlist search-wordlist .", "0 ok"),
        # The stack is not disturbed.
        ("7 definitions also previous only forth . depth .", "7 0 ok"),
    ],
)
def test_search_order_words(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))
