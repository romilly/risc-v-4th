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
