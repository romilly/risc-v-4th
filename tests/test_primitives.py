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
