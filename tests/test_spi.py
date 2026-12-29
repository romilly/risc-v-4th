"""Checks spi_pico.fs without a board, with ordinary memory in place of the registers.

The register that sends bytes also receives them. So in memory, each byte
that is sent comes back, as it does from the real chip if it listens to itself.
"""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# The chip has finished its reset, and is ready to send and to receive.
READY = "hex 80000 resets 8 + ! 6 spi c + ! create bytes 4 allot"
START = "spi-start-up"


def last_line(line: str) -> str:
    """Type a line in hexadecimal at a Pico's Forth that has pretend registers."""
    screen = pretend_pico().run(f"{READY}\n{line}\n")
    return screen.splitlines()[-1].removeprefix(f"{line} ")


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # Function 1 connects GP8, GP10 and GP11 to SPI. Only GP8 is pulled high.
        (f"{START} pin-functions 44 + @ . pin-functions 54 + @ . "
         "pin-functions 5c + @ .", "1 1 1 ok"),
        (f"{START} pads 24 + @ . pads 2c + @ . pads 30 + @ .", "5A 52 52 ok"),
        # 8 bits at a time. 150 MHz is divided by 2, and then by 8.
        (f"{START} spi @ . spi 10 + @ . spi 4 + @ . depth .", "707 2 2 0 ok"),
        (f"{START} resets 2000 + @ . resets 3000 + @ .", "80000 80000 ok"),
        # The speed is never more than what was asked for.
        (f"{START} decimal 20 spi-speed hex spi @ .", "307 ok"),
        (f"{START} decimal 75 spi-speed hex spi @ .", "7 ok"),
        (f"{START} 1 spi-speed spi @ . depth .", "4A07 0 ok"),
        # A device's pin is an output, and starts high.
        ("9 spi-device sio 38 + @ . sio 18 + @ . pin-functions 4c + @ .",
         "200 200 5 ok"),
        # Pull it low to begin, and high to end.
        ("9 spi-begin sio 20 + @ . 0 sio 18 + ! spi-end sio 18 + @ . depth .",
         "200 200 0 ok"),
        ("a5 spi-transfer . spi 8 + @ . depth .", "A5 A5 0 ok"),
        ("create text 1 c, 2 c, 3 c, text 3 spi-write spi 8 + @ . depth .", "3 0 ok"),
        ("bytes 3 7 fill bytes 2 spi-read bytes c@ . bytes 1+ c@ . "
         "bytes 2 + c@ . depth .",
         "0 0 7 0 ok"),
        ("bytes 0 spi-write bytes 0 spi-read depth .", "0 ok"),
    ],
)
def test_spi_words_use_the_right_registers(line: str, answer: str) -> None:
    assert_that(last_line(line), equal_to(answer))
