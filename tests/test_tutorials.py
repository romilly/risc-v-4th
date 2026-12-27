"""Checks that the tutorials show what Forth really does."""

import re
import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

DOCS = Path(__file__).parent.parent / "docs"

TWO_MINUTES = """1 2 + .
5 dup * .
7 8
depth .
+ .
16 base !
ff 1 + .
a base !
: square dup * ;
7 square .
: squares 6 1 do i square . loop ;
squares
: greet ." Hello, world! " ;
greet
hello
drop
"""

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


@pytest.mark.parametrize(
    ("page", "typed"),
    [
        ("two-minute-tutorial.md", TWO_MINUTES),
        ("five-minute-tutorial.md", FIVE_MINUTES),
    ],
)
def test_tutorial_shows_what_forth_does(page: str, typed: str) -> None:
    text = (DOCS / page).read_text()
    shown = "".join(re.findall(r"```text\n(.*?)```", text, flags=re.S))
    # Forth adds a space to a line that does not finish a definition.
    screen = re.sub(r" +$", "", screen_after(typed), flags=re.M)
    assert_that(shown, equal_to(screen))
