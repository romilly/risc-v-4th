"""Checks the words for the Pico's pins, without a board.

QEMU does not have these pins. So this runs the same Forth, but with ordinary memory in
place of the registers, and checks what is written there.
"""

import re
import shutil
from functools import cache
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.board import PICO, QEMU
from risc_v_4th.adapters.metacompiler import FORTH_SOURCE, core_text, metacompile
from risc_v_4th.adapters.qemu_runner import QemuImageRunner, QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

BLINK = Path(__file__).parent.parent / "docs" / "blink.md"


def use_memory(text: str) -> str:
    """Replace the address of each group of registers with some space in memory."""
    return re.sub(
        r"^[0-9a-f]{8} constant (\S+)", r"create \1 200 allot", text, flags=re.M
    )


@cache
def pretend_pico() -> QemuImageRunner:
    """Return the Pico's Forth, with pretend pins, and QEMU's timer made to run fast."""
    pico_timer = (FORTH_SOURCE / "timer_pico.fs").read_text()
    qemu_timer = (FORTH_SOURCE / "timer_qemu.fs").read_text()
    fast_timer = qemu_timer.replace("10000 constant", "100 constant")
    before, after = core_text(PICO).split(pico_timer)
    pins = use_memory(pico_timer) + fast_timer + use_memory(after)
    return QemuImageRunner(metacompile(QEMU, QemuRunner(), before + pins))


def last_answer(line: str) -> str:
    greeting, screen = pretend_pico().run(f"{line}\n").split("\n", 1)
    assert_that(greeting, equal_to(QemuRunner().run("").strip()))
    return screen.removeprefix(f"{line} ").removesuffix("\n")


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # The offsets are from the RP2350 datasheet. 5 connects a pin to SIO.
        ("hex 19 pin-output pin-functions cc + @ .", "5 ok"),
        ("hex 19 pin-output pads 68 + @ .", "52 ok"),
        ("hex 19 pin-output sio 38 + @ .", "2000000 ok"),
        ("hex 0 pin-input pin-functions 4 + @ . pads 4 + @ .", "5 5A ok"),
        ("hex 0 pin-input sio 40 + @ .", "1 ok"),
        ("hex 19 pin-high sio 18 + @ .", "2000000 ok"),
        ("hex 19 pin-low sio 20 + @ .", "2000000 ok"),
        ("hex 19 pin-toggle sio 28 + @ .", "2000000 ok"),
        ("hex 8 sio 4 + ! 3 pin-read . 2 pin-read .", "-1 0 ok"),
        ("7 25 pin-output 25 pin-high 25 pin-low 25 pin-toggle 25 pin-input . depth .",
         "7 0 ok"),
        # The timer counts every tick of the processor's clock, and is turned on.
        ("hex sio 1a4 + @ .", "3 ok"),
    ],
)
def test_pin_words_use_the_right_registers(line: str, answer: str) -> None:
    assert_that(last_answer(line), equal_to(answer))


BLINKING = """25 constant led
led pin-output
led pin-high
led pin-low
: blink led pin-high 200 ms led pin-low 200 ms ;
blink
: blinks 0 do blink loop ;
20 blinks
"""


def test_blink_tutorial_shows_what_forth_does() -> None:
    shown = "".join(re.findall(r"```text\n(.*?)```", BLINK.read_text(), flags=re.S))
    _, screen = pretend_pico().run(BLINKING).split("\n", 1)
    assert_that(shown, equal_to(screen))
