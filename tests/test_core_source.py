"""Checks the words that core.fs defines, which Forth compiles when it starts."""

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
        ("1 . \\ 2 .\n3 .\n", "1 . \\ 2 . 1 ok\n3 . 3 ok\n"),
        (": five \\ comment\n5 ; five .\n", ": five \\ comment \n5 ; five . 5 ok\n"),
    ],
)
def test_backslash_ignores_the_rest_of_the_line(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


def answer_to(line: str) -> str:
    """Type one line, and return what Forth writes after it."""
    screen = QemuRunner().run(f"{line}\n")
    return screen.removeprefix(f"{line} ").removesuffix("\n")


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (": six [ 2 3 * ] literal ; six .", "6 ok"),
        (": double ['] dup execute + ; 4 double .", "8 ok"),
    ],
)
def test_values_known_while_compiling(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))
