"""Checks that new words can be written in assembly language."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner
from tests.answers import answer_to

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

DOUBLE = "code double tos tos tos add, end-code "


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (DOUBLE + "21 double .", "42 ok"),
        (DOUBLE + ": quadruple double double ; 5 quadruple .", "20 ok"),
        # The registers' names are only known inside a code word.
        (DOUBLE + "tos", "tos ?"),
        (DOUBLE + "get-order . drop depth .", "1 0 ok"),
        # This takes the item below the top from memory, as the kernel's + does.
        ("code plus x 0 psp lw, psp psp 4 addi, tos x tos add, end-code 30 12 plus .",
         "42 ok"),
        # It can call part of the kernel by jumping to NEXT early.
        ("code nothing next j, tos zero mv, end-code 5 nothing .", "5 ok"),
    ],
)
def test_code_words_run(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


def test_unfinished_code_word_cannot_be_found() -> None:
    typed = "code bad frob\nonly bad\n5 .\n"
    expected = "code bad frob frob ?\nonly bad bad ?\n5 . 5 ok\n"
    assert_that(QemuRunner().run(typed), equal_to(expected))


# The greatest number that divides two others. It jumps both forwards and back.
GCD = """code gcd
a0 0 psp lw,
psp psp 4 addi,
label again
tos to done beqz,
t2 a0 tos remu,
a0 tos mv,
tos t2 mv,
to again j,
label done
tos a0 mv,
end-code
"""


def last_answer(typed: str) -> str:
    """Type some lines, and return what Forth shows for the last one."""
    return QemuRunner().run(typed).splitlines()[-1]


def test_code_word_can_loop_and_decide() -> None:
    assert_that(last_answer(GCD + "48 18 gcd .\n"), equal_to("48 18 gcd . 6 ok"))


def test_labels_belong_to_one_code_word() -> None:
    # This uses the name DONE again, before saying where it is.
    absolute = "code absolute\ntos to done bgez,\ntos tos neg,\nlabel done\nend-code\n"
    typed = GCD + absolute + "-5 absolute . 6 absolute . 9 6 gcd .\n"
    assert_that(
        last_answer(typed),
        equal_to("-5 absolute . 6 absolute . 9 6 gcd . 5 6 3 ok"),
    )


def test_cell_can_hold_the_address_of_a_label() -> None:
    # The code gets a number from a table, whose address is in a cell. The first cell
    # is filled in later, because its label has not been placed yet.
    typed = """code seven
x to over jal,
address-of table
label over
x 0 x lw,
psp psp -4 addi,
tos 0 psp sw,
tos 0 x lw,
to finish j,
label table 7 ,
address-of table
label finish
end-code
"""
    assert_that(last_answer(typed + "seven .\n"), equal_to("seven . 7 ok"))


def test_missing_label_is_reported() -> None:
    typed = "code bad to nowhere j, label here-it-is end-code\nonly bad\n"
    expected = (
        "code bad to nowhere j, label here-it-is end-code nowhere ?\nonly bad bad ?\n"
    )
    assert_that(QemuRunner().run(typed), equal_to(expected))


def test_label_cannot_be_in_two_places() -> None:
    answer = answer_to("code bad label twice label twice end-code")
    assert_that(answer, equal_to("this label has been used already"))


@pytest.mark.parametrize(
    "code",
    [
        "tos here 4096 + beqz,",
        "tos here 4098 - beqz,",
        "tos to far beqz, 4096 allot label far",
        "here 1048576 + j,",
        "here 1048578 - j,",
    ],
)
def test_place_that_is_too_far_away_is_reported(code: str) -> None:
    assert_that(answer_to(f"code bad {code}"), equal_to("this is too far away"))
