"""Checks usb_pico.fs without a board, by asking what a PC asks a USB device.

QEMU does not have this USB controller, so ordinary memory takes the place of its
registers. ASK does what the chip does when a question arrives, and SENT does what it
does when the PC has taken a packet. Only a board can show that a PC understands.
"""

import re
import shutil

import pytest
from hamcrest import assert_that, contains_string, empty, equal_to

from risc_v_4th.adapters.metacompiler import FORTH_SOURCE
from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# The offsets and bits are from the RP2350 datasheet, section 12.7.
CHIP = """hex
: happen ( events -- ) usb 8c + ! run-usb 0 usb 8c + ! ;
: ask ( second first -- ) usb-memory ! usb-memory 4 + ! 10000 happen ;
: sent ( -- ) 1 usb 58 + ! 10 happen ;
: received ( -- ) 2 usb 58 + ! 10 happen ;
: control ( -- ) usb-memory 80 + @ u. ;
: packet-bytes ( length -- ) 0 do usb-memory 100 + i + c@ . loop ;
"""


def last_line(line: str, more_words: str = "") -> str:
    """Load the USB words, with pretend registers, then type a line in hexadecimal."""
    pretend = re.sub(
        r"^[0-9a-f]{8} constant (\S+)",
        r"create \1 4000 allot \1 4000 0 fill",
        (FORTH_SOURCE / "usb_pico.fs").read_text(),
        flags=re.M,
    )
    screen = pretend_pico().run(f"{pretend}\n{CHIP}{more_words}{line}\n")
    mistakes = [shown for shown in screen.splitlines() if shown.endswith(" ?")]
    assert_that(mistakes, empty())
    return screen.splitlines()[-1].removeprefix(f"{line} ")


# Each question is 8 bytes. The last two say how many bytes the PC wants. In CONTROL,
# 8400 means that a packet is ready to send, 2000 is a bit that changes with each
# packet, and the rest is the length.
GET_DEVICE = "400000 1000680 ask"
GET_CONFIGURATION = "ff0000 2000680 ask"


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (f"{GET_DEVICE} control 12 packet-bytes depth .",
         "A412 12 1 0 2 2 0 0 40 9 12 1 0 0 1 0 1 0 1 0 ok"),
        # A PC first asks for 9 bytes, to find the length of the rest.
        ("90000 2000680 ask control 9 packet-bytes", "A409 9 2 43 0 2 1 0 80 32 ok"),
        # 43 bytes, in hexadecimal, need two packets.
        (f"{GET_CONFIGURATION} control sent control 3 packet-bytes",
         "A440 8403 40 0 0 ok"),
        ("ff0409 3010680 ask control 6 packet-bytes", "A416 16 3 72 0 69 0 ok"),
        ("ff0000 3000680 ask control 4 packet-bytes", "A404 4 3 9 4 ok"),
        # The new address must wait until the PC has taken our reply from the old one.
        ("0 70500 ask control usb @ . sent usb @ . depth .", "A400 0 7 0 ok"),
        # A PC sets the speed of a serial port, and may ask for it again.
        ("70000 2021 ask control 25 usb-memory 100 + c! received control "
         "0 usb-memory 100 + c! 70000 21a1 ask control 1 packet-bytes",
         "0 A400 A407 25 ok"),
        ("0 10900 ask control 10000 880 ask 1 packet-bytes", "A400 1 ok"),
        # Other questions are refused.
        ("a0000 6000680 ask control usb 68 + @ . depth .", "800 3 0 ok"),
        # The PC resets a device before giving it an address.
        ("0 70500 ask sent 1000 happen usb @ .", "0 ok"),
    ],
)
def test_forth_answers_what_a_pc_asks(line: str, answer: str) -> None:
    assert_that(last_line(line), equal_to(answer))


# The PC chooses the configuration, then a program there opens the serial port.
CONNECT = "0 10900 ask sent 0 12221 ask sent"
CHARACTERS = """hex
: to-pc ( -- ) usb-memory 90 + @ u. ;
: from-pc ( -- ) usb-memory 94 + @ u. ;
: taken ( -- ) usb-memory 90 + dup @ 400 invert and swap ! 10 usb 58 + ! 10 happen ;
: arrive ( address length -- )
  dup >r usb-memory 1c0 + swap move  r> 8000 or usb-memory 94 + !
  20 usb 58 + ! 10 happen ;
: typed ( "text" -- ) parse-name arrive ;
: many ( n -- ) 0 do s" 0123456789012345678901234567890123456789" arrive loop ;
: keys ( n -- ) 0 do usb-key emit loop ;
: greet ( -- ) s" hello" usb-type ;
: show-packet ( length -- ) usb-memory 200 + swap type ;
"""


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # 400 means that the controller can use the buffer, and 40 is its size. 2000
        # changes with each packet, and the first one does not have it.
        (f"{CONNECT} from-pc", "440 ok"),
        (f"{CONNECT} typed abc from-pc 3 keys depth .", "2440 abc0 ok"),
        (f"{CONNECT} typed ab typed c from-pc 3 keys", "440 abcok"),
        # There are 40 characters, 28 in hexadecimal, in each packet. After 5 of them
        # there is no room for a whole packet, so the PC must wait until some are read.
        (f"{CONNECT} 5 many from-pc 8 keys from-pc 1 keys from-pc",
         "8028 012345678028 82440 ok"),
        (f"{CONNECT} greet to-pc 5 show-packet depth .", "8405 hello0 ok"),
        (f"{CONNECT} greet taken greet to-pc", "A405 ok"),
        # If no program on the PC has the port open, nobody would take the packet.
        ("0 10900 ask sent greet greet to-pc depth .", "0 0 ok"),
        (f"{CONNECT} greet taken 0 2221 ask sent greet to-pc", "8005 ok"),
        # A PC that starts again expects the first packet not to have the 2000.
        (f"{CONNECT} greet taken typed a 1000 happen {CONNECT} greet to-pc from-pc",
         "8405 440 ok"),
    ],
)
def test_characters_go_to_the_pc_and_back(line: str, answer: str) -> None:
    assert_that(last_line(line, CHARACTERS), equal_to(answer))


def test_configuration_describes_itself_correctly() -> None:
    """Each part begins with its length, and the total is near the start."""
    line = (
        ": show 43 0 do configuration-description i + c@ . loop ; show"
    )
    answer = last_line(line)
    assert_that(answer, contains_string(" ok"))
    description = bytes(int(byte, 16) for byte in answer.removesuffix(" ok").split())
    kinds: list[int] = []
    place = 0
    while place < len(description):
        kinds.append(description[place + 1])
        place += description[place]
    assert_that(place, equal_to(int.from_bytes(description[2:4], "little")))
    # Configuration, control interface, 4 notes about it, its endpoint, data interface,
    # and its two endpoints.
    assert_that(kinds, equal_to([2, 4, 0x24, 0x24, 0x24, 0x24, 5, 4, 5, 5]))
