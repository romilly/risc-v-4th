"""Checks the words that measure time, with a pretend clock."""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

TIMING = Path(__file__).parent.parent / "examples" / "timing.fs"

# This clock only moves when WORK says so, and by 7 each time that someone looks at it,
# because looking takes time too. QEMU's clock has 10 ticks in a microsecond.
CLOCK = """variable now  0 now !
: timer ( -- n ) 7 now +!  now @ ;
: work ( ticks -- ) now +! ;
: add-slowly ( a b -- c ) 1500 work + ;
"""


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("1500 ' work how-long", "1500 ticks, 150 microseconds ok"),
        # The word uses the stack as usual, and its result is still there.
        ("9 3 4 ' add-slowly how-long . . depth .",
         "1500 ticks, 150 microseconds 7 9 0 ok"),
        ("0 ' work how-long", "0 ticks, 0 microseconds ok"),
        # TIMER goes back to 0 after its highest number.
        ("-100 now ! 1500 ' work how-long", "1500 ticks, 150 microseconds ok"),
        # More than half of the highest number is not negative.
        ("3000000000 ' work how-long", "3000000000 ticks, 300000000 microseconds ok"),
    ],
)
def test_shows_how_long_a_word_takes(line: str, answer: str) -> None:
    screen = QemuRunner().run(f"{CLOCK}{TIMING.read_text()}\n{line}\n")
    assert_that(
        screen.splitlines()[-1].removeprefix(f"{line} "), equal_to(answer)
    )
