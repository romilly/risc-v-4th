"""Checks examples/i2c.fs without a board.

QEMU has no I2C. So ordinary memory takes the place of the registers. A test puts there
what the chip would report, and checks what Forth writes. Only a board with a device can
show that they really talk.
"""

import re
import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

I2C = (Path(__file__).parent.parent / "examples" / "i2c.fs").read_text

# What the chip reports in its register of events.
ENDED = "200 i2c-events !"
NO_ANSWER = "240 i2c-events !"


def last_line(line: str) -> str:
    """Load i2c.fs, with pretend registers, then type a line in hexadecimal."""
    pretend = re.sub(
        r"^[0-9a-f]{8} constant (\S+)",
        r"create \1 4000 allot \1 4000 0 fill",
        I2C(),
        flags=re.M,
    )
    screen = pretend_pico().run(f"{pretend}\nhex 2 i2c-status !\n{line}\n")
    return screen.splitlines()[-1].removeprefix(f"{line} ")


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # Function 3 connects GP20 and GP21 to I2C, and 5A pulls them high.
        ("10 resets 8 + ! i2c-start-up pin-functions a4 + @ . pin-functions ac + @ .",
         "3 3 ok"),
        ("10 resets 8 + ! i2c-start-up pads 54 + @ . pads 58 + @ .", "5A 5A ok"),
        ("10 resets 8 + ! i2c-start-up resets 2000 + @ . resets 3000 + @ . depth .",
         "10 10 0 ok"),
        # The wiring test pulls GP20 low, weakly. A device with power pulls it high.
        ("100000 sio 4 + ! 14 pulled-high? . 15 pulled-high? . depth .", "-1 0 0 ok"),
        ("14 pulled-high? drop pads 54 + @ . sio 20 + @ . sio 40 + @ .",
         "46 100000 100000 ok"),
        # The chip says whether a device answered.
        (f"{ENDED} 76 i2c-answers? . i2c 4 + @ . i2c 6c + @ .", "-1 76 1 ok"),
        (f"{NO_ANSWER} 76 i2c-answers? . depth .", "0 0 ok"),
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
        # Perhaps a wire is loose, or the device has no power.
        ("0 i2c-events ! i2c-scan", "I2C is stuck: check the wires"),
    ],
)
def test_i2c_words_explain_what_went_wrong(line: str, message: str) -> None:
    assert_that(last_line(line), equal_to(message))
