"""Checks that Forth reports a mistake that the processor finds, and carries on."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.mark.parametrize(
    ("line", "message"),
    [
        # Neither QEMU's computer nor the Pico has anything at this address.
        ("hex 90000000 @", "bad address"),
        ("hex 5 90000000 !", "bad address"),
        ("hex 90000000 c@", "bad address"),
        ("hex 90000000 execute", "bad address"),
        # The code field holds an address where there is no code.
        ("create place hex 90000000 , here 4 - execute", "bad address"),
        ("code wrong 0 , end-code wrong", "bad instruction"),
        # A mistake inside a definition, and one that spoils the stacks.
        (": deep hex 90000000 @ ; : deeper deep ; deeper", "bad address"),
        ("code lost psp zero mv, rsp zero mv, tos 0 psp lw, end-code lost",
         "bad address"),
    ],
)
def test_mistake_is_reported(line: str, message: str) -> None:
    # Afterwards the stack is empty, and the words that were defined still work.
    typed = f": seven 7 ;\n1 2 {line}\ndecimal depth . seven .\n"
    expected = (
        f": seven 7 ; ok\n1 2 {line} {message}\ndecimal depth . seven . 0 7 ok\n"
    )
    assert_that(screen_after(typed), equal_to(expected))


def test_mistakes_can_be_reported_again_and_again() -> None:
    typed = "2415919104 @\n" * 3 + "1 .\n"
    expected = "2415919104 @ bad address\n" * 3 + "1 . 1 ok\n"
    assert_that(screen_after(typed), equal_to(expected))
