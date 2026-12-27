import shutil

import pytest
from hamcrest import assert_that, equal_to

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
        ("1 2 to_r 3 r_from", [1, 3, 2]),
        ("1 2 to_r r_fetch r_from", [1, 2, 2]),
    ],
)
def test_stack_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("2 3 plus", [5]),
        ("2147483647 1 plus", [-2147483648]),
        ("3 5 minus", [-2]),
        ("-3 5 times", [-15]),
        ("65536 65536 times", [0]),
        ("1 31 left_shift", [-2147483648]),
        ("-1 28 right_shift", [15]),
        # The largest cell times itself needs all 64 bits.
        ("-1 -1 um_times", [1, -2]),
        ("7 0 2 um_divide", [1, 3]),
        # These need the 33rd bit while dividing.
        ("-1 2147483647 -2147483648 um_divide", [2147483647, -1]),
        ("1 -2 -1 um_divide", [0, -1]),
    ],
)
def test_arithmetic_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("12 10 bit_and", [8]),
        ("12 10 bit_or", [14]),
        ("12 10 bit_xor", [6]),
        ("5 5 equals", [-1]),
        ("5 6 equals", [0]),
        ("-1 1 less_than", [-1]),
        ("1 1 less_than", [0]),
        # Subtracting to compare these would overflow.
        ("-2147483648 1 less_than", [-1]),
        ("1 -1 u_less_than", [-1]),
        ("-1 1 u_less_than", [0]),
        ("0 zero_equals", [-1]),
        ("3 zero_equals", [0]),
        ("-5 zero_less_than", [-1]),
        ("0 zero_less_than", [0]),
    ],
)
def test_logic_and_comparison_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("9 1234 test_cell store test_cell fetch", [9, 1234]),
        # Storing a character must leave the rest of the cell alone.
        ("9 -1 test_cell store 5 test_cell c_store test_cell fetch", [9, -251]),
        ("-1 test_cell store test_cell c_fetch", [255]),
    ],
)
def test_memory_words(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))
