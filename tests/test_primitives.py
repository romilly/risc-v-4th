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
