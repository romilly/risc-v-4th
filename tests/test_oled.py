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

EXAMPLE = (Path(__file__).parent.parent / "examples" / "oled.fs").read_text()
BLANK = bytes(128)

# Show each message instead of sending it: the device, and then the bytes.
SHOW_MESSAGES = """hex
: i2c-start-up ;
: i2c-write ( address length device -- )
  cr ." <" . over + swap do i c@ . loop ." > " ;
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


def test_draws_a_bar_that_shows_which_way_up_it_is() -> None:
    display = display_after("oled-start oled-test")
    assert_that(bytes(display.pages[0]), equal_to(b"\xff" * 64 + bytes(64)))
    assert_that(set(map(bytes, display.pages[1:])), equal_to({BLANK}))
