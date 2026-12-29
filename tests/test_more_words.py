"""Tests the words of the Core extensions. Many examples are the standard's own."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to


pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

QD = ": qd ?do i . loop ; "
QD1 = ": qd1 ?do i . 10 +loop ; "
QD2 = ": qd2 ?do i 3 > if leave else i . then loop ; "


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (QD + "789 789 qd -9876 -9876 qd", "ok"),
        (QD + "5 0 qd", "0 1 2 3 4 ok"),
        (QD1 + "50 1 qd1 50 0 qd1", "1 11 21 31 41 0 10 20 30 40 ok"),
        (QD2 + "5 -1 qd2", "-1 0 1 2 3 ok"),
        # Nothing is left behind, and a loop can be inside another.
        (QD + "7 3 3 qd .", "7 ok"),
        (": x 3 0 ?do i 0 ?do j . loop loop ; x", "1 2 2 ok"),
    ],
)
def test_question_do_may_count_nothing(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


CS1 = (
    ": cs1 case 1 of 111 endof 2 of 222 endof 3 of 333 endof"
    " >r 999 r> endcase . ; "
)
CS2 = (
    ": cs2 >r case"
    " -1 of case r@ 1 of 100 endof 2 of 200 endof >r -300 r> endcase endof"
    " -2 of case r@ 1 of -99 endof >r -199 r> endcase endof"
    " >r 299 r> endcase r> drop . ; "
)


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (CS1 + "1 cs1 2 cs1 3 cs1 4 cs1", "111 222 333 999 ok"),
        (CS2 + "-1 1 cs2 -1 2 cs2 -1 3 cs2 -2 1 cs2 -2 2 cs2 0 2 cs2",
         "100 200 -300 -99 -199 299 ok"),
        # The number is dropped, whether or not it is found.
        (": x case 1 of endof endcase ; 7 1 x . 7 2 x .", "7 7 ok"),
    ],
)
def test_case_chooses_by_a_number(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("1 2 <> . 2 2 <> . -1 1 <> .", "-1 0 -1 ok"),
        ("1 0> . 0 0> . -1 0> . -2147483648 0> .", "-1 0 0 0 ok"),
        ("1 0<> . 0 0<> . -1 0<> .", "-1 0 -1 ok"),
    ],
)
def test_comparisons(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (': x ." [" 42 5 .r ." ]" -42 5 .r ." ]" 0 1 .r ." ]" ; x',
         "[   42]  -42]0]ok"),
        # A number that does not fit is shown in full.
        (': x ." [" 12345 3 .r ." ]" -12 0 .r ." ]" ; x', "[12345]-12]ok"),
        (': x ." [" -2147483648 12 .r ." ]" ; x', "[ -2147483648]ok"),
        (': x ." [" 42 5 u.r ." ]" -1 12 u.r ." ]" ; x', "[   42]  4294967295]ok"),
    ],
)
def test_numbers_in_columns(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


def test_erase_clears_only_what_it_is_given() -> None:
    buffer = "create b 1 c, 2 c, 3 c, 4 c, "
    show = ": show b 4 + b do i c@ . loop ; "
    assert_that(answer_to(buffer + show + "b 1+ 2 erase show"), equal_to("1 0 0 4 ok"))
