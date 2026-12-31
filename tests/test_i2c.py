"""Checks i2c_pico.fs without a board.

QEMU has no I2C. So ordinary memory takes the place of the registers. A test puts there
what the chip would report, and checks what Forth writes. Only a board with a device can
show that they really talk.
"""

import re
import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.metacompiler import FORTH_SOURCE
from tests.test_pins import pretend_pico, use_memory

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# What the chip reports in its register of events.
ENDED = "200 i2c-events !"
NO_ANSWER = "240 i2c-events !"


def last_line(line: str) -> str:
    """Type a line in hexadecimal at a Pico's Forth that has pretend registers."""
    screen = pretend_pico().run(f"hex 2 i2c-status !\n{line}\n")
    return screen.splitlines()[-1].removeprefix(f"{line} ")


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # Function 3 connects GP4 and GP5 to I2C, and 5A pulls them high.
        ("10 resets 8 + ! i2c-start-up pin-functions 24 + @ . pin-functions 2c + @ .",
         "3 3 ok"),
        ("10 resets 8 + ! i2c-start-up pads 14 + @ . pads 18 + @ .", "5A 5A ok"),
        ("10 resets 8 + ! i2c-start-up resets 2000 + @ . resets 3000 + @ . depth .",
         "10 10 0 ok"),
        # SDA can be on another pin, and SCL is on the one after it. These are 20 and 21.
        ("10 resets 8 + ! 14 i2c-pins i2c-start-up "
         "pin-functions a4 + @ . pin-functions ac + @ . pads 54 + @ . pads 58 + @ .",
         "3 3 5A 5A ok"),
        ("10 resets 8 + ! 14 i2c-pins i2c-start-up pin-functions 24 + @ . depth .",
         "0 0 ok"),
        # If it was using GP4 and GP5, they become ordinary inputs, with function 5.
        ("10 resets 8 + ! i2c-start-up 14 i2c-pins i2c-start-up "
         "pin-functions 24 + @ . pin-functions 2c + @ . pin-functions a4 + @ .",
         "5 5 3 ok"),
        # It leaves them alone if a program uses them for something else.
        ("4 pin-output 14 i2c-pins sio 40 + @ . pads 14 + @ .", "0 52 ok"),
        # The same pins can be chosen again.
        ("10 resets 8 + ! i2c-start-up 4 i2c-pins i2c-start-up "
         "pin-functions 24 + @ . pin-functions 2c + @ .", "3 3 ok"),
        # The wiring test pulls GP4 low, weakly. A device with power pulls it high.
        ("10 sio 4 + ! 4 pulled-high? . 5 pulled-high? . depth .", "-1 0 0 ok"),
        ("4 pulled-high? drop pads 14 + @ . sio 20 + @ . sio 40 + @ .",
         "46 10 10 ok"),
        # The chip says whether a device answered.
        (f"{ENDED} 76 i2c-answers? . i2c 4 + @ . i2c 6c + @ .", "-1 76 1 ok"),
        (f"{NO_ANSWER} 76 i2c-answers? . depth .", "0 0 ok"),
        # It asks for a byte, with 300. If nothing answers, it sends a 0, with 200.
        (f"{ENDED} 76 i2c-answers? . i2c-data @ .", "-1 300 ok"),
        (f"{NO_ANSWER} 76 i2c-answers? . i2c-data @ .", "0 200 ok"),
        # Addresses below 8 and above 77 have special meanings.
        (f"{NO_ANSWER} i2c-scan", "ok"),
        (f"decimal {ENDED.replace('200', '512')} i2c-scan",
         " ".join(str(n) for n in range(8, 120)) + " ok"),
        # The last command reads a byte, and then ends the conversation.
        (f"{ENDED} d0 76 i2c@ drop i2c 4 + @ . depth .", "76 0 ok"),
        (f"{ENDED} 5 74 76 i2c! i2c 10 + @ . depth .", "205 0 ok"),
    ],
)
def test_i2c_words_use_the_right_registers(line: str, answer: str) -> None:
    assert_that(last_line(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "message"),
    [
        (f"{NO_ANSWER} d0 76 i2c@ .", "no device answered"),
        (f"{NO_ANSWER} 5 74 76 i2c! .", "no device answered"),
        # Only every fourth pin can be SDA, and our words for pins stop at 31.
        ("15 i2c-pins", "SDA must be 0, 4, 8, 12, 16, 20, 24 or 28"),
        ("2 i2c-pins", "SDA must be 0, 4, 8, 12, 16, 20, 24 or 28"),
        ("20 i2c-pins", "SDA must be 0, 4, 8, 12, 16, 20, 24 or 28"),
        ("-4 i2c-pins", "SDA must be 0, 4, 8, 12, 16, 20, 24 or 28"),
        # Perhaps a wire is loose, or the device has no power.
        ("0 i2c-events ! i2c-scan", "I2C is stuck: check the wires"),
    ],
)
def test_i2c_words_explain_what_went_wrong(line: str, message: str) -> None:
    assert_that(last_line(line), equal_to(message))


def test_finds_a_device_that_does_not_answer_a_read() -> None:
    """Pimoroni's Qw/ST Pad ignores one until it has been sent a register's number."""
    i2c = use_memory((FORTH_SOURCE / "i2c_pico.fs").read_text())
    real_word = re.compile(r"^: i2c-answered\? .*?;$", flags=re.M | re.S)
    assert_that(len(real_word.findall(i2c)), equal_to(1))
    # Only answer if the last command was not to read, which has a 100 in it.
    pretend = real_word.sub(": i2c-answered? i2c-data @ 100 and 0= ;", i2c)
    line = "21 i2c-answers? . depth ."
    screen = pretend_pico().run(f"{pretend}\nhex 2 i2c-status !\n{line}\n")
    answer = screen.splitlines()[-1].removeprefix(f"{line} ")
    assert_that(answer, equal_to("-1 0 ok"))


def test_connects_the_pins_before_turning_i2c_on() -> None:
    i2c = use_memory((FORTH_SOURCE / "i2c_pico.fs").read_text())
    real_word = re.compile(r"^: connect-to-i2c .*;$", flags=re.M)
    assert_that(len(real_word.findall(i2c)), equal_to(1))
    # Say whether I2C is on as each pin is connected.
    pretend = real_word.sub(": connect-to-i2c drop i2c-enable @ . ;", i2c)
    setup = "hex 10 resets 8 + ! 1 i2c-enable !"
    line = "i2c-start-up i2c-enable @ ."
    screen = pretend_pico().run(f"{pretend}\n{setup}\n{line}\n").splitlines()[-1]
    assert_that(screen.removeprefix(f"{line} "), equal_to("0 0 1 ok"))
