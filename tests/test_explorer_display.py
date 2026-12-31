"""Checks the words for the Pimoroni Explorer's display, without a display.

The pretend display does what the real one does: each time the write pin goes high, it
takes a byte from the 8 data pins. Only a board can show that a picture appears.
"""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

DISPLAY = Path(__file__).parent.parent / "examples" / "explorer-display.fs"

# Show a full stop before each command, then its first bytes, and how many there were in
# all. In hexadecimal, pin 1A is the light, 1B selects the display, 1C is low for a
# command, 1E writes and 1F reads. SIO 1C and 24 set the data pins high and low.
PRETEND = """hex
create pin-levels 40 allot  pin-levels 40 0 fill
variable how-many  0 how-many !
: high? ( pin -- flag ) pin-levels + c@ ;
: show ( n -- ) base @ swap hex u. base ! ;
: take-byte ( -- )
  1b high? if exit then  1f high? 0= if ." reading " then
  sio 24 + @ ff <> if ." mixed " then
  1c high? 0= if ." . " 0 how-many ! then
  how-many @ 6 < if sio 1c + @ show then  1 how-many +!
  0 sio 1c + !  0 sio 24 + ! ;
: finish ( -- ) how-many @ if ." = " how-many @ show 0 how-many ! then ;
: pin-high ( pin -- )
  dup high? if drop exit then  1 over pin-levels + c!
  dup 1e = if take-byte then  dup 1b = if finish then  1a = if ." light " then ;
: pin-low ( pin -- ) 0 swap pin-levels + c! ;
decimal
"""

WHOLE_SCREEN = ". 2A 0 0 1 3F = 5 . 2B 0 0 0 EF = 5 "
# Each of the 320 by 240 pixels has two bytes. The command makes it one more.
ALL_PIXELS = "= 25801 "


def answer_to(line: str) -> str:
    screen = pretend_pico().run(f"{PRETEND}{DISPLAY.read_text()}\n{line}\n")
    mistakes = [shown for shown in screen.splitlines() if shown.endswith(" ?")]
    assert_that(mistakes, equal_to([]))
    return screen.splitlines()[-1].removeprefix(f"{line} ")


def test_starts_the_display_and_then_its_light() -> None:
    """The screen is black before the light comes on, so that no old picture shows."""
    assert_that(
        answer_to("lcd-start depth ."),
        equal_to(
            ". 1 = 1 . 11 = 1 . 3A 5 = 2 . 36 70 = 2 . 21 = 1 . 29 = 1 "
            f"{WHOLE_SCREEN}. 2C 0 0 0 0 0 {ALL_PIXELS}light 0 ok"
        ),
    )


@pytest.mark.parametrize(
    ("colour", "pixels"),
    [
        # The two bytes have 5 bits of red, then 6 of green, then 5 of blue.
        ("255 0 0", "F8 0 F8 0 F8"),
        ("0 255 0", "7 E0 7 E0 7"),
        ("0 0 255", "0 1F 0 1F 0"),
        ("255 255 255", "FF FF FF FF FF"),
    ],
)
def test_fills_the_screen_with_a_colour(colour: str, pixels: str) -> None:
    assert_that(
        answer_to(f"lcd-start-pins {colour} lcd-fill depth ."),
        equal_to(f"{WHOLE_SCREEN}. 2C {pixels} {ALL_PIXELS}0 ok"),
    )


def test_uses_the_eight_data_pins() -> None:
    """These are GP32 to GP39, which have their own registers."""
    line = (
        "hex lcd-start-pins sio 3c + @ . pin-functions 104 + @ . "
        "pin-functions 13c + @ . pads 84 + @ . pads a0 + @ . depth ."
    )
    assert_that(answer_to(line), equal_to("FF 5 5 52 52 0 ok"))
