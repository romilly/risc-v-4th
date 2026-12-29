"""Checks how words are found by name."""

import shutil
from collections.abc import Sequence

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to, screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# The kernel's words, except for the immediate ones.
NAMES = """
    EXIT EXECUTE BRANCH 0BRANCH LIT EMIT KEY BYE DUP DROP SWAP OVER ROT >R R> R@
    (DO) (+LOOP) LEAVE UNLOOP I J + - * LSHIFT RSHIFT 2/ UM* UM/MOD AND OR XOR =
    < U< 0= 0< @ ! C@ C! SEARCH-WORDLIST FIND-IN-ORDER GET-ORDER SET-ORDER TYPE
    CR SPACE ACCEPT SOURCE >IN PARSE-NAME DEPTH BASE >NUMBER NUMBER? U. . HERE ,
    ALLOT CREATE MAKE-HEADER REVEAL NEWEST NEXT FENCE.I GET-CURRENT SET-CURRENT
    DOES> : ] IMMEDIATE ' STATE INTERPRET EVALUATE REFILL CORE-SOURCE QUIT ABORT
    CRITICAL TIMER-HANDLER DEVICE-HANDLER STOP-PROGRAM INPUT-BUFFER INPUT-START
    INPUT-END OUTPUT-BUFFER OUTPUT-START OUTPUT-END COPYING-OUTPUT
""".split()

# This shows -1 for an ordinary word, 1 for an immediate word, and 0 if there is none.
FIND = ": find-it parse-name forth-wordlist search-wordlist dup if swap drop then . ;\n"


def find_all(names: Sequence[str]) -> dict[str, str]:
    lines = [f"find-it {name}" for name in names]
    answers = screen_after(FIND + "\n".join(lines) + "\n").splitlines()[1:]
    return {
        name: answer.removeprefix(f"{line} ")
        for name, line, answer in zip(names, lines, answers, strict=True)
    }


def test_kernel_words_are_found_by_name() -> None:
    assert_that(find_all(NAMES), equal_to({name: "-1 ok" for name in NAMES}))


def test_some_kernel_words_are_immediate() -> None:
    names = [";", "[", "POSTPONE", "RECURSE"]
    assert_that(find_all(names), equal_to({name: "1 ok" for name in names}))


def test_unknown_names_are_not_found() -> None:
    # The last is no name at all.
    names = ["DUPLICATE", "DU", "DUQ", ""]
    assert_that(find_all(names), equal_to({name: "0 ok" for name in names}))


def test_nothing_is_found_in_an_empty_vocabulary() -> None:
    line = "wordlist parse-name DUP rot search-wordlist ."
    assert_that(answer_to(line), equal_to("0 ok"))


@pytest.mark.parametrize("name", ["plain", "PLAIN", "pLaIn"])
def test_case_is_ignored(name: str) -> None:
    assert_that(answer_to(f": plain 7 ; {name} ."), equal_to("7 ok"))


@pytest.mark.parametrize("name", ["{", "`"])
def test_only_letters_have_case(name: str) -> None:
    # These differ from [ and @ by the same amount as a letter from its capital.
    assert_that(answer_to(name), equal_to(f"{name} ?"))


def test_newest_definition_is_found() -> None:
    line = ": twice 1 ; : twice 2 ; twice ."
    assert_that(answer_to(line), equal_to("2 ok"))
