"""Checks the SPI examples, with words in place of the devices. The real SPI words are
in test_spi.py. Only a board can show that a real device answers."""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, ends_with, equal_to, not_

from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLES = Path(__file__).parent.parent / "examples"

# An expander that keeps its registers in memory. PLACE counts the bytes in a message.
EXPANDER = """hex
create registers 20 allot  variable place  variable action  variable chosen
variable broken
: spi-start-up ;
: spi-begin ( pin -- ) drop 0 place ! ;
: spi-end ;
: third ( byte -- byte ) action @ 41 = if drop chosen @ registers + c@ exit then
  action @ 40 = if broken @ or chosen @ registers + c! else drop then 0 ;
: spi-transfer ( byte -- byte ) 1 place +!
  place @ 1 = if action ! 0 exit then  place @ 2 = if chosen ! 0 exit then third ;
decimal
"""

# A display that shows what it is sent. A command begins with a full stop.
DISPLAY = """hex
variable answers  variable sent
create replies 0 c, 0 c, 94 c, 88 c,
: spi-start-up ;
: ms ( n -- ) drop ;
: spi-begin ( pin -- ) drop sio 20 + @ 80 = if ." too early " then ;
: spi-end ;
: spi-transfer ( byte -- byte ) sio 20 + @ 80 = if ." ." 0 sio 20 + ! then
  base @ swap hex u. base !  answers @ 3 and replies + c@ 1 answers +! ;
: spi-write ( address length -- ) sent +! c@ drop ;
decimal
"""


def last_line(devices: str, example: str, line: str) -> str:
    text = (EXAMPLES / example).read_text()
    screen = pretend_pico().run(f"{devices}{text}\n{line}\n")
    assert_that(screen, not_(contains_string(" ?\n")))
    return screen.splitlines()[-1].removeprefix(f"{line} ")


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("hex a5 14 expander! 14 expander@ . 12 expander@ . depth .", "A5 0 0 ok"),
        # The test leaves every pin as an input, which is how the chip starts.
        ("expander-start expander-test 0 expander@ .", "The expander works. 255 ok"),
        ("1 broken ! expander-test", "Sent 0 but 1 came back. ok"),
    ],
)
def test_port_expander(line: str, answer: str) -> None:
    assert_that(last_line(EXPANDER, "port-expander.fs", line), equal_to(answer))


def test_display_says_which_chip_it_has() -> None:
    answer = last_line(DISPLAY, "tft.fs", "0 answers ! -1 answers +! tft-id")
    assert_that(answer, equal_to(".D3 0 0 0 0 0 94 0 88 ok"))


def test_display_starts_with_the_right_settings() -> None:
    # 66 is for 3 bytes a pixel. 28 swaps rows and columns, and red and blue.
    answer = last_line(DISPLAY, "tft.fs", "tft-start")
    assert_that(answer, equal_to(".1 .11 .3A 66 .36 28 .29 ok"))


def test_display_fills_the_screen() -> None:
    answer = last_line(DISPLAY, "tft.fs", "255 128 0 tft-fill sent @ . depth .")
    assert_that(answer, contains_string(".2A 0 0 1 DF .2B 0 0 1 3F .2C"))
    assert_that(answer, ends_with("460800 0 ok"))
    row = "tft-row c@ . tft-row 1+ c@ . tft-row 1439 + c@ ."
    answer = last_line(DISPLAY, "tft.fs", f"255 128 0 tft-fill {row}")
    assert_that(answer, ends_with("255 128 0 ok"))
