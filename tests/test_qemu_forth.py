import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

PRINT_A = """
        .balign 4
first_thread:
        .word   literal, 'A', emit, bye
"""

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

BRANCH_PAST_B = """
        .balign 4
first_thread:
        .word   literal, 'A', emit
        .word   branch, past_b
        .word   literal, 'B', emit
past_b:
        .word   literal, 'C', emit
        .word   bye
"""

# Print the digits from 3 down to 1.
COUNT_DOWN = """
        .balign 4
first_thread:
        .word   literal, 3
next_number:
        .word   dup, literal, '0', plus, emit
        .word   literal, 1, minus
        .word   dup, zero_equals, zero_branch, next_number
        .word   bye
"""

EXECUTE_EMIT = """
        .balign 4
first_thread:
        .word   literal, 'A', literal, emit, execute
        .word   literal, 'B', emit
        .word   bye
"""

ECHO_TWO_CHARACTERS = """
        .balign 4
first_thread:
        .word   key, emit, key, emit
        .word   bye
"""


def test_kernel_runs_a_thread_that_prints_a_character() -> None:
    assert_that(QemuRunner(threads=PRINT_A).run(""), equal_to("A"))


def test_word_returns_to_the_word_that_called_it() -> None:
    assert_that(QemuRunner(threads=NESTED_WORDS).run(""), equal_to("ABCD"))


def test_branch_skips_words() -> None:
    assert_that(QemuRunner(threads=BRANCH_PAST_B).run(""), equal_to("AC"))


def test_zero_branch_repeats_until_flag_is_true() -> None:
    assert_that(QemuRunner(threads=COUNT_DOWN).run(""), equal_to("321"))


def test_execute_runs_the_word_on_the_stack() -> None:
    assert_that(QemuRunner(threads=EXECUTE_EMIT).run(""), equal_to("AB"))


def test_key_reads_what_is_typed() -> None:
    assert_that(QemuRunner(threads=ECHO_TWO_CHARACTERS).run("xy"), equal_to("xy"))
