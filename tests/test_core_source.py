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


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (": size 9 over < if drop 9 then . ; 5 size 12 size", "5 9 ok"),
        # Any number except 0 is true.
        (": test if 1 else 2 then . ; 0 test 5 test -1 test", "2 1 1 ok"),
        (": sign dup if 0< if -1 else 1 then then . ; 0 sign -7 sign 7 sign",
         "0 -1 1 ok"),
    ],
)
def test_if_chooses_what_to_run(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


def test_if_can_be_spread_over_several_lines() -> None:
    typed = ": test\nif 1\nelse 2 then ;\n0 test .\n"
    expected = ": test \nif 1 \nelse 2 then ; ok\n0 test . 2 ok\n"
    assert_that(QemuRunner().run(typed), equal_to(expected))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (": down begin dup . 1 - dup 0= until drop ; 3 down", "3 2 1 ok"),
        # From the standard's tests for WHILE.
        (": gi3 begin dup 5 < while dup 1 + repeat ; 3 gi3 . . .", "5 4 3 ok"),
        (": gi3 begin dup 5 < while dup 1 + repeat ; 6 gi3 .", "6 ok"),
        # A second WHILE needs an ELSE or a THEN of its own after the loop.
        (": gi5 begin 2 over < while dup 5 < while dup 1 + repeat 123"
         " else 345 then ; 4 gi5 . . . 1 gi5 . .",
         "123 5 4 345 1 ok"),
    ],
)
def test_begin_repeats_until_a_flag_changes(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))
