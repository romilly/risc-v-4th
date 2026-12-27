import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# The inner word calls nothing. The outer word must carry on after calling it.
NESTED_WORDS = """
        .balign 4
print_b:
        .word   enter, literal, 'B', emit, exit
print_b_and_c:
        .word   enter, print_b, literal, 'C', emit, exit
first_thread:
        .word   literal, 'A', emit
        .word   print_b_and_c
        .word   literal, 'D', emit
        .word   bye
"""


def test_kernel_runs_a_thread_that_prints_a_character() -> None:
    assert_that(QemuRunner().run(""), equal_to("A"))


def test_word_returns_to_the_word_that_called_it() -> None:
    assert_that(QemuRunner(threads=NESTED_WORDS).run(""), equal_to("ABCD"))
