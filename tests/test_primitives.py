import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to, screen_after
from tests.stack import stack_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("1 2 dup", [1, 2, 2]),
        ("1 2 drop", [1]),
        ("1 2 3 swap", [1, 3, 2]),
        ("1 2 3 over", [1, 2, 3, 2]),
        ("1 2 3 4 rot", [1, 3, 4, 2]),
        ("1 2 >r 3 r>", [1, 3, 2]),
        ("1 2 >r r@ r>", [1, 2, 2]),
    ],
)
def test_stack_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("2 3 +", [5]),
        ("2147483647 1 +", [-2147483648]),
        ("3 5 -", [-2]),
        ("-3 5 *", [-15]),
        ("65536 65536 *", [0]),
        ("1 31 lshift", [-2147483648]),
        ("-1 28 rshift", [15]),
        # The largest cell times itself needs all 64 bits.
        ("-1 -1 um*", [1, -2]),
        ("7 0 2 um/mod", [1, 3]),
        # These need the 33rd bit while dividing.
        ("-1 2147483647 -2147483648 um/mod", [2147483647, -1]),
        ("1 -2 -1 um/mod", [0, -1]),
    ],
)
def test_arithmetic_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("12 10 and", [8]),
        ("12 10 or", [14]),
        ("12 10 xor", [6]),
        ("5 5 =", [-1]),
        ("5 6 =", [0]),
        ("-1 1 <", [-1]),
        ("1 1 <", [0]),
        # Subtracting to compare these would overflow.
        ("-2147483648 1 <", [-1]),
        ("1 -1 u<", [-1]),
        ("-1 1 u<", [0]),
        ("0 0=", [-1]),
        ("3 0=", [0]),
        ("-5 0<", [-1]),
        ("0 0<", [0]),
    ],
)
def test_logic_and_comparison_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("9 1234 cell ! cell @", [9, 1234]),
        # Storing a character must leave the rest of the cell alone.
        ("9 -1 cell ! 5 cell c! cell @", [9, -251]),
        ("-1 cell ! cell c@", [255]),
    ],
)
def test_memory_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words, "variable cell"), equal_to(expected))


def test_word_returns_to_the_word_that_called_it() -> None:
    typed = ": b 66 emit ; : b-and-c b 67 emit ; : all 65 emit b-and-c 68 emit ; all"
    assert_that(answer_to(typed), equal_to("ABCDok"))


def test_execute_runs_the_word_on_the_stack() -> None:
    assert_that(answer_to("65 ' emit execute 66 emit"), equal_to("ABok"))


def test_key_reads_what_is_typed() -> None:
    screen = screen_after(": echo key emit key emit ; echo\nxy")
    assert_that(screen, equal_to(": echo key emit key emit ; echo xyok\n"))
