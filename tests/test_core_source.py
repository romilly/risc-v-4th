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


# Counts with any step, but stops after 6 turns. From the standard's tests.
GD7 = (
    "create turns 0 , create step 0 ,"
    " : gd7 step ! 0 turns ! do turns @ 1 + turns ! i . turns @ 6 = if leave then"
    " step @ +loop turns @ . ; "
)


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (": gd1 do i . loop ; 4 1 gd1 2 -1 gd1", "1 2 3 -1 0 1 ok"),
        # From the largest signed number to the smallest.
        (": gd1 do i . loop ; -2147483648 2147483647 gd1", "2147483647 ok"),
        (": gd2 do i . -1 +loop ; 1 4 gd2 -1 2 gd2", "4 3 2 1 2 1 0 -1 ok"),
        (": evens do i . 2 +loop ; 5 0 evens 6 0 evens", "0 2 4 0 2 4 ok"),
        (GD7 + "4 4 -1 gd7", "4 1 ok"),
        (GD7 + "4 1 -1 gd7", "1 0 -1 -2 -3 -4 6 ok"),
        (GD7 + "4 1 0 gd7", "1 1 1 1 1 1 6 ok"),
        (GD7 + "1 4 1 gd7", "4 5 6 7 8 9 6 ok"),
    ],
)
def test_do_counts_up_to_a_limit(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (": x 3 1 do 12 10 do i j . . loop loop ; x", "1 10 1 11 2 10 2 11 ok"),
        # LEAVE ends only the inner loop.
        (": x 2 0 do 9 0 do i . i 1 = if leave then loop loop 7 . ; x",
         "0 1 0 1 7 ok"),
        (": x 9 0 do i 3 = if i unloop exit then loop 7 ; x .", "3 ok"),
    ],
)
def test_do_loops_can_be_nested_and_left(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


CONSTANT = ": const create , does> @ ; "


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (CONSTANT + "7 const x 8 const y x . y .", "7 8 ok"),
        (CONSTANT + "7 const x : twice x x + ; twice .", "14 ok"),
        # Words made by CREATE alone are not changed.
        ("create z 5 , " + CONSTANT + "7 const x z @ .", "5 ok"),
        # The action can call other words, and use what is on the stack.
        (": array create does> swap 4 * + ; array a 10 , 11 , 12 , 2 a @ .",
         "12 ok"),
        (": now create , immediate does> @ . ; 3 now x : y x 4 ; y .", "3 4 ok"),
        # From the standard's tests: the first use of a word changes its action.
        (": weird: create does> 1 + does> 2 + ; weird: w here w swap - . w here - .",
         "1 2 ok"),
    ],
)
def test_does_gives_new_words_an_action(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))
