"""Checks usb_pico.fs without a board, by asking what a PC asks a USB device.

QEMU does not have this USB controller, so ordinary memory takes the place of its
registers. ASK does what the chip does when a question arrives, and SENT does what it
does when the PC has taken a packet. Only a board can show that a PC understands.
"""

import shutil

import pytest
from hamcrest import assert_that, contains_string, empty, equal_to, not_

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
    """Type a line in hexadecimal at a Pico's Forth that has pretend registers."""
    screen = pretend_pico().run(f"{CHIP}{more_words}{line}\n")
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
        ("ff0409 3010680 ask control 6 packet-bytes", "A420 20 3 72 0 69 0 ok"),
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


def test_each_board_has_its_own_name() -> None:
    """The name ends with part of the chip's number, which pretend_pico chooses."""
    letters = ": letters 0 do usb-memory 102 + i 2* + c@ emit loop ; "
    line = "ff0409 3010680 ask f letters"
    assert_that(last_line(line, letters + "\n"), equal_to("risc-v-4th 3C4Dok"))


# The PC chooses the configuration, then a program there opens the serial port.
CONNECT = "0 10900 ask sent 0 12221 ask sent"
CLOSE = "0 2221 ask sent"

# Input from the test itself is in the same buffer as characters from USB. So ALONE
# empties it, holds the interrupts while a word runs, then adds the 4 that ends a test.
CHARACTERS = """hex
: to-pc ( -- ) usb-memory 90 + @ u. ;
: from-pc ( -- ) usb-memory 94 + @ u. ;
: taken ( -- ) usb-memory 90 + dup @ 400 invert and swap ! 10 usb 58 + ! 10 happen ;
: arrive ( address length -- )
  dup >r usb-memory 1c0 + swap move  r> 8000 or usb-memory 94 + !
  20 usb 58 + ! 10 happen ;
: many ( n -- ) 0 do s" 0123456789012345678901234567890123456789" arrive loop ;
: keys ( n -- ) 0 do key emit loop ;
variable subject
: by-itself ( -- )
  input-end @ input-start !  subject @ execute  input-end @ input-start !
  4 input-end @ input-buffer + c!  input-end @ 1+ ff and input-end ! ;
: alone ( word -- ) subject ! ['] by-itself critical ;
: greet ( -- ) s" hello" type ;
: show-packet ( length -- ) usb-memory 200 + swap type ;
: xs ( n -- ) 0 do [char] x emit loop ;
: one ( -- ) s" abc" arrive from-pc 3 keys ;
: two ( -- ) s" ab" arrive s" c" arrive from-pc 3 keys ;
: too-many ( -- ) 5 many from-pc 8 keys 0 happen from-pc 1 keys 0 happen from-pc ;
create ctrl-c-then-4 3 c, 4 c,
: press-ctrl-c ( -- ) ctrl-c-then-4 2 arrive ;
"""


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # 400 means that the controller can use the buffer, and 40 is its size. 2000
        # changes with each packet, and the first one does not have it.
        (f"{CONNECT} from-pc", "440 ok"),
        (f"{CONNECT} ' one alone depth .", "2440 abc0 ok"),
        (f"{CONNECT} ' two alone", "440 abcok"),
        # There are 40 characters, 28 in hexadecimal, in each packet. After 5 of them
        # there is no room for a whole packet, so the PC must wait until some are read.
        (f"{CONNECT} ' too-many alone", "8028 012345678028 82440 ok"),
        # Forth types on the screen as usual, and the PC gets a copy.
        (f"{CONNECT} greet 0 happen to-pc 5 show-packet depth .",
         "hello8405 hello0 ok"),
        # The second packet has 8005 and a space as well.
        (f"{CONNECT} greet 0 happen taken to-pc greet 0 happen to-pc",
         "hello8005 helloA40A ok"),
        # 63 characters are 3f. Then come the other 7, and 5 from TO-PC.
        (f"{CONNECT} 46 xs 0 happen to-pc taken to-pc",
         f"{'x' * 70}843F A40C ok"),
        # If no program on the PC has the port open, nobody would take the packet.
        ("0 10900 ask sent greet 0 happen to-pc depth .", "hello0 0 ok"),
        (f"{CONNECT} {CLOSE} greet 0 happen to-pc", "hello0 ok"),
        # The same is true if the cable is unplugged, or the PC is asleep. 10 in the
        # status says so. The 4000 says that this has changed, and 8000 that it is over.
        (f"{CONNECT} 10 usb 50 + ! 4000 happen copying-output @ .", "0 ok"),
        (f"{CONNECT} 10 usb 50 + ! 4000 happen 0 usb 50 + ! 8000 happen "
         "copying-output @ .", "-1 ok"),
        # A word that runs without interrupts cannot wait for USB. It must still finish.
        (f"{CONNECT} : flood 200 xs ; ' flood critical {CLOSE} depth .",
         f"{'x' * 512}0 ok"),
        # A PC that starts again expects the first packet not to have the 2000.
        (f"{CONNECT} greet 0 happen taken 1000 happen {CONNECT} greet 0 happen "
         "to-pc from-pc", "hellohello8405 440 ok"),
    ],
)
def test_characters_go_to_the_pc_and_back(line: str, answer: str) -> None:
    assert_that(last_line(line, CHARACTERS), equal_to(answer))


def test_ctrl_c_from_the_pc_stops_a_program() -> None:
    # It must arrive in an interrupt, so let the timer make one.
    line = f"{CONNECT} ' press-ctrl-c 1 every : forever begin 0 until ; forever"
    screen = pretend_pico().run(f"{CHIP}{CHARACTERS}{line}\n")
    assert_that(screen, not_(contains_string("?")))
    assert_that(screen.splitlines()[-1], equal_to("stopped"))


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
