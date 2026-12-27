"""Checks the words that add to the dictionary, by typing at Forth."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        ("here 7 , here swap - .\n", "here 7 , here swap - . 4 ok\n"),
        ("here 7 , 8 , dup @ .\n4 + @ .\n",
         "here 7 , 8 , dup @ . 7 ok\n4 + @ . 8 ok\n"),
    ],
)
def test_comma_adds_a_cell_to_the_dictionary(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        # The new word gives the address of whatever is added next.
        ("create x here x - .\n", "create x here x - . 0 ok\n"),
        ("create x 7 , 8 ,\nx @ . x 4 + @ .\n",
         "create x 7 , 8 , ok\nx @ . x 4 + @ . 7 8 ok\n"),
        # The space for a name is a multiple of 4, whatever its length.
        ("create abc 5 , create abcd 6 ,\nabc @ . abcd @ .\n",
         "create abc 5 , create abcd 6 , ok\nabc @ . abcd @ . 5 6 ok\n"),
        # The kernel's words can still be found, and can be redefined.
        ("create dup 9 , 3 dup @ + .\n", "create dup 9 , 3 dup @ + . 12 ok\n"),
        # The name is kept, although the line that it was in is not.
        ("create first 1 ,\n2 2 2 2 2 2 2 2\nFIRST @ .\n",
         "create first 1 , ok\n2 2 2 2 2 2 2 2 ok\nFIRST @ . 1 ok\n"),
    ],
)
def test_create_makes_a_word_for_some_data(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))
