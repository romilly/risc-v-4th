import shutil

import pytest
from hamcrest import assert_that, ends_with, equal_to

from tests.answers import screen_after


pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


# What a user sees: the line as it is typed, then Forth's answer.
@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        ("", ""),
        ("\n", " ok\n"),
        ("1 2 + .\n", "1 2 + . 3 ok\n"),
        ("5 dup * .\n", "5 dup * . 25 ok\n"),
        # The stack lasts from one line to the next.
        ("1 2\n+ .\n", "1 2 ok\n+ . 3 ok\n"),
        ("65 emit\n", "65 emit Aok\n"),
        # An unknown word stops the line and empties the stack.
        ("7 frob 8 .\ndepth .\n", "7 frob 8 . frob ?\ndepth . 0 ok\n"),
        # So does taking too much from the stack.
        ("drop 8 .\ndepth .\n", "drop 8 . stack underflow\ndepth . 0 ok\n"),
        # A name that has been found is not looked for as a number.
        ("16 base ! ff .\n", "16 base ! ff . FF ok\n"),
        ("1 . bye 2 .\n", "1 . bye 2 . 1 "),
    ],
)
def test_typed_lines_are_interpreted(typed: str, screen: str) -> None:
    assert_that(screen_after(typed), equal_to(screen))


# These store text as a number, whose lowest byte is the first character.
ONE_TWO = int.from_bytes(b"1 2 ", "little")
UNKNOWN = int.from_bytes(b"zz  ", "little")


def test_evaluate_runs_text_then_the_rest_of_the_line() -> None:
    typed = f"create t {ONE_TWO} , t 4 evaluate + .\n"
    assert_that(screen_after(typed), equal_to(f"{typed[:-1]} 3 ok\n"))


def test_typed_lines_are_read_after_a_mistake_in_evaluated_text() -> None:
    typed = f"create t {UNKNOWN} , t 4 evaluate 1 ."
    expected = f"{typed} zz ?\n2 . 2 ok\n"
    assert_that(screen_after(f"{typed}\n2 .\n"), equal_to(expected))


def test_refill_reads_the_next_line() -> None:
    screen = screen_after("5 refill . .\n. 6 . .\n")
    # What is left of the first line is forgotten.
    assert_that(screen, equal_to("5 refill . . . 6 . .-1 6 5 ok\n"))


def test_refill_gives_false_for_evaluated_text() -> None:
    typed = ': try s" refill 7" evaluate ; try . .\n'
    assert_that(screen_after(typed), ends_with("7 0 ok\n"))


def test_a_program_can_deal_with_unknown_names() -> None:
    """The word in NOT-FOUND gets the name. It can do anything with it."""
    screen = screen_after(
        ": shout type [char] ! emit space ;\n' shout not-found !\nhello 3 .\n"
    )
    assert_that(screen.splitlines()[-1], equal_to("hello 3 . hello! 3 ok"))
