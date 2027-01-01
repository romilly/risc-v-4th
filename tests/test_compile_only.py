"""Some words only work inside a definition. At the prompt, Forth says so by name."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to, screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

ONLY_INSIDE = (
    'if else then begin until while again repeat do ?do loop +loop i j leave unloop '
    'case of endof endcase exit ; recurse does> literal postpone [\'] [char] s" ." '
    'abort" >r r> r@'
).split()


def test_words_for_definitions_say_so_at_the_prompt() -> None:
    lines = screen_after("".join(f"{word}\n" for word in ONLY_INSIDE)).splitlines()
    expected = [f"{word} {word} only works inside a definition" for word in ONLY_INSIDE]
    assert_that(lines, equal_to(expected))


def test_the_rest_of_the_line_is_ignored_and_the_stack_is_emptied() -> None:
    screen = screen_after("5 0 do i . loop\ndepth .\n")
    expected = (
        "5 0 do i . loop do only works inside a definition\ndepth . 0 ok\n"
    )
    assert_that(screen, equal_to(expected))


def test_nothing_is_added_to_the_dictionary() -> None:
    screen = screen_after('variable before\nhere before !\n." hello"\nhere before @ - .\n')
    assert_that(screen.splitlines()[-1], equal_to("here before @ - . 0 ok"))


def test_evaluated_text_is_checked_too() -> None:
    typed = ': try s" 1 if 2 then" evaluate ;\ntry\n'
    assert_that(
        screen_after(typed).splitlines()[-1],
        equal_to("try if only works inside a definition"),
    )


def test_a_program_can_mark_its_own_words() -> None:
    screen = screen_after(": unless postpone 0= postpone if ; immediate compile-only\n"
                          ": try unless 7 . then ; 0 try\nunless\n")
    assert_that(
        screen.splitlines()[1:],
        equal_to([": try unless 7 . then ; 0 try 7 ok",
                  "unless unless only works inside a definition"]),
    )


def test_an_ordinary_word_is_marked_without_becoming_immediate() -> None:
    answer = answer_to(": twice dup + ; compile-only : try 4 twice . ; try twice")
    assert_that(answer, equal_to("8 twice only works inside a definition"))
