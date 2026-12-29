"""Checks the CardKB example, with a list of keys in place of the keyboard."""

import re
import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, empty, equal_to

from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLE = Path(__file__).parent.parent / "examples" / "cardkb.fs"
REAL_KEY = re.compile(r"^: card-key\? .*;$", flags=re.M)
ENTER, RUB_OUT, ESCAPE, FUNCTION_KEY = 13, 8, 27, 129


def answer(line: str, keys: list[int]) -> str:
    """Load the example and type a line. The keyboard gives 0 between the keys."""
    example = EXAMPLE.read_text()
    assert_that(len(REAL_KEY.findall(example)), equal_to(1))
    codes = "\n".join(f"0 c, {key} c," for key in keys)
    pretend = (
        f"create keys\n{codes}\nvariable next-key keys next-key !\n"
        ": card-key? ( -- char | 0 ) next-key @ c@ 1 next-key +! ;"
    )
    example = REAL_KEY.sub(lambda _: pretend, example)
    screen = pretend_pico().run(f"{example}\n{line}\n")
    complaints = [text for text in screen.splitlines() if text.endswith(" ?")]
    assert_that(complaints, empty())
    return screen.split(f"\n{line} ")[-1].rstrip("\n")


def keys_for(text: str) -> list[int]:
    return [*text.encode(), ENTER]


READ = (
    "create b 9 c, 9 c, 9 c, 9 c, b 3 card-accept ."
    " b c@ . b 1+ c@ . b 3 + c@ . depth ."
)


@pytest.mark.parametrize(
    ("keys", "shown"),
    [
        (keys_for("Hi"), "Hi2 72 105 9 0 ok"),
        # Keys without a character are ignored.
        ([ESCAPE, 72, FUNCTION_KEY, 9, 105, ENTER], "Hi2 72 105 9 0 ok"),
        # Backspace rubs out, but only what was typed here.
        ([RUB_OUT, 72, 111, RUB_OUT, 105, ENTER], "Ho\b \bi2 72 105 9 0 ok"),
        # There is only room for 3.
        (keys_for("Hiyas"), "Hiy3 72 105 9 0 ok"),
    ],
)
def test_reads_a_line_from_the_keyboard(keys: list[int], shown: str) -> None:
    assert_that(answer(READ, keys), equal_to(shown))


def test_does_what_is_typed_on_the_keyboard() -> None:
    keys = keys_for(": sq dup * ;") + keys_for("7 sq .") + [ENTER]
    shown = "\n> : sq dup * ; \n> 7 sq . 49 \n> ok"
    assert_that(answer("card-forth", keys), equal_to(shown))
