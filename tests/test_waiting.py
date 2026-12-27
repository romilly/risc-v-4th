"""Checks MS, which waits. The timer under QEMU runs in real time."""

import shutil

import pytest
from hamcrest import assert_that, equal_to, greater_than_or_equal_to, less_than

from tests.answers import answer_to

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


def test_ms_waits_for_long_enough() -> None:
    line = ": time timer swap ms timer swap - ticks-per-millisecond / ; 300 time ."
    waited = int(answer_to(line).removesuffix(" ok"))
    assert_that(waited, greater_than_or_equal_to(300))
    # A busy computer can make this longer, but not by much.
    assert_that(waited, less_than(600))


def test_waiting_for_no_time_ends() -> None:
    assert_that(answer_to("7 0 ms ."), equal_to("7 ok"))
