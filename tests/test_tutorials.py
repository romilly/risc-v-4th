"""Checks that the tutorials show what Forth really does."""

import re
import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, equal_to

from tests.answers import screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

DOCS = Path(__file__).parent.parent / "docs"

# Each example in the page, and what Forth answers.
TWO_MINUTES = [
    ("1 2 + .", "3 ok"),
    ("7 8\n.s", "7 8 ok"),
    ("5 dup * .", "25 ok"),
    (": square dup * ;\n7 square .", "49 ok"),
    (": squares 6 1 do i square . loop ;\nsquares", "1 4 9 16 25 ok"),
    (': greet ." Hello, world! " ;\ngreet', "Hello, world! ok"),
    ("hello", "hello ?"),
]

FIVE_MINUTES = """: even? 2 mod 0= ;
6 even? .
7 even? .
: parity even? if ." even " else ." odd " then ;
6 parity
7 parity
: gcd ( a b -- divisor )
begin dup while
swap over mod
repeat drop ;
48 18 gcd .
code double
tos tos tos add,
end-code
21 double .
: quadruple double double ;
5 quadruple .
code fast-gcd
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
48 18 fast-gcd .
: both 2dup gcd . fast-gcd . ;
1071 462 both
"""


def test_two_minute_tutorial_shows_what_forth_does() -> None:
    page = (DOCS / "two-minute-tutorial.md").read_text()
    # The page explains each example after it, up to the next one.
    parts = re.findall(r"```forth\n(.*?)\n```(.*?)(?=```forth|\Z)", page, flags=re.S)
    examples = [code for code, _ in TWO_MINUTES]
    assert_that([code for code, _ in parts], equal_to(examples))
    screen = screen_after("".join(f"{code}\n" for code in examples))
    for (code, answer), (_, explanation) in zip(TWO_MINUTES, parts, strict=True):
        assert_that(screen, contains_string(f"{code.splitlines()[-1]} {answer}"))
        assert_that(explanation, contains_string(f"`{answer}`"))


def test_five_minute_tutorial_shows_what_forth_does() -> None:
    page = (DOCS / "five-minute-tutorial.md").read_text()
    shown = "".join(re.findall(r"```text\n(.*?)```", page, flags=re.S))
    # Forth adds a space to a line that does not finish a definition.
    screen = re.sub(r" +$", "", screen_after(FIVE_MINUTES), flags=re.M)
    assert_that(shown, equal_to(screen))
