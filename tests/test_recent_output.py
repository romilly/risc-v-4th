"""Checks that the kernel keeps what it has shown, even if nobody takes the copy."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

LAST = ": last output-end @ 1- 255 and output-buffer + c@ ; "


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (LAST + ": t [char] A emit last ; t .", "A65 ok"),
        # It goes on after the ring has been filled many times.
        (LAST + ": t 1000 0 do 8 emit loop [char] B emit last ; t .",
         "\b" * 1000 + "B66 ok"),
        # There is nothing old for USB to send when a program opens it.
        (": t output-start @ output-end @ = ; 1 . t .", "1 -1 ok"),
    ],
)
def test_keeps_recent_output(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))
