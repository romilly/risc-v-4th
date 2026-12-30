"""Checks the OLED example, with a pretend display."""

import re
import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from tests.pretend_display import PretendDisplay
from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLES = Path(__file__).parent.parent / "examples"
EXAMPLE = "\n".join(
    (EXAMPLES / name).read_text() for name in ("screen-text.fs", "oled.fs")
)
BLANK = bytes(128)

# Show each message instead of sending it: the device, and then the bytes.
SHOW_MESSAGES = """hex
: i2c-start-up ;
: i2c-write ( address length device -- )
  base @ >r hex
  cr ." <" . over + swap do i c@ . loop ." > "
  r> base ! ;
"""


def display_after(line: str) -> PretendDisplay:
    screen = pretend_pico().run(f"{SHOW_MESSAGES}\n{EXAMPLE}\nhex\n{line} depth .\n")
    answer = screen.split(f"\n{line} depth . ")[-1]
    assert_that(answer.split()[-2:], equal_to(["0", "ok"]))
    display = PretendDisplay()
    for message in re.findall(r"<([^>]*)>", answer):
        device, *data = (int(number, 16) for number in message.split())
        assert_that(device, equal_to(0x3C))
        display.receive(bytes(data))
    return display


def test_starts_with_a_clear_screen() -> None:
    display = display_after("oled-start")
    assert_that(display.is_on)
    assert_that(set(map(bytes, display.pages)), equal_to({BLANK}))


A = [".###..", "#...#.", "#...#.", "#####.", "#...#.", "#...#.", "#...#.", "......"]
G = ["......", "......", ".####.", "#...#.", "#...#.", ".####.", "....#.", ".###.."]
NOTHING = ["......"] * 8
SAY = ': say s" Ag" oled-type ; '


@pytest.mark.parametrize(("column", "line"), [(0, 0), (4, 2), (19, 15)])
def test_shows_text_at_a_place(column: int, line: int) -> None:
    words = f"{SAY}oled-start decimal {column} {line} oled-at say"
    display = display_after(words)
    assert_that(display.picture(column, line), equal_to(A))
    assert_that(display.picture(column + 1, line), equal_to(G))
    marked = [number for number, page in enumerate(display.pages) if any(page)]
    assert_that(marked, equal_to([line]))


def test_carries_on_with_the_next_line() -> None:
    display = display_after(f"{SAY}oled-start decimal 20 3 oled-at say")
    assert_that(display.picture(20, 3), equal_to(A))
    assert_that(display.picture(0, 4), equal_to(G))


def test_goes_back_to_the_top_after_the_last_line() -> None:
    # The new line is cleared first, so nothing old is left on it.
    words = "oled-start decimal say say 0 15 oled-at say oled-cr char A oled-emit"
    display = display_after(SAY + words)
    assert_that(display.picture(0, 0), equal_to(A))
    assert_that(display.picture(1, 0), equal_to(NOTHING))
    assert_that(display.picture(0, 15), equal_to(A))


def test_every_character_has_a_shape_of_its_own() -> None:
    display = display_after("oled-start oled-test")
    places = [divmod(number, 21) for number in range(95)]
    shapes = ["\n".join(display.picture(column, line)) for line, column in places]
    assert_that(shapes[0], equal_to("\n".join(NOTHING)))  # the space
    assert_that(len(set(shapes)), equal_to(95))


def test_other_characters_show_as_a_block() -> None:
    display = display_after("oled-start 7 oled-emit c3 oled-emit")
    block = ["#####."] * 7 + ["......"]
    assert_that(display.picture(0, 0), equal_to(block))
    assert_that(display.picture(1, 0), equal_to(block))


def test_underscore_does_not_touch_the_line_below() -> None:
    display = display_after("oled-start char _ oled-emit")
    under = ["......"] * 6 + ["#####.", "......"]
    assert_that(display.picture(0, 0), equal_to(under))
