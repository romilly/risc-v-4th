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

DOCS = Path(__file__).parent.parent / "docs"


def use_memory(text: str) -> str:
    """Replace the address of each group of registers with some space in memory."""
    return re.sub(
        r"^[0-9a-f]{8} constant (\S+)",
        r"create \1 400 allot \1 400 0 fill",
        text,
        flags=re.M,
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


# In PRESS, the numbers are the bits that the chip sets when pin 10 or 15 changes.
PINS = """hex variable count
: add-1 1 count +! ; : add-10 10 count +! ;
: show count @ . ;
: cell-of pin-functions + @ u. ;
: press pin-functions 27c + ! run-pin-words ;
"""


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # Pins 8 to 15 share the second register of each kind. 1 of its 4 bits for each
        # pin is for falling, and 1 for rising.
        ("' add-1 f when-pin-falls 24c cell-of", "40000000 ok"),
        ("' add-1 f when-pin-rises 24c cell-of", "80000000 ok"),
        ("' add-1 0 when-pin-falls 248 cell-of", "4 ok"),
        # A pin has one word, and either falls or rises. Other pins are left alone.
        ("' add-1 f when-pin-falls ' add-1 a when-pin-falls "
         "' add-1 f when-pin-rises 24c cell-of", "80000400 ok"),
        ("' add-1 f when-pin-falls ' add-1 a when-pin-falls f ignore-pin 24c cell-of",
         "400 ok"),
        # Older changes are forgotten.
        ("' add-1 f when-pin-falls 234 cell-of", "C0000000 ok"),
        # Only the word of the pin that changed is run, and then the change is cleared.
        ("' add-1 f when-pin-falls ' add-10 a when-pin-falls 40000000 press show "
         "234 cell-of", "1 C0000000 ok"),
        ("' add-1 f when-pin-falls ' add-10 a when-pin-falls 40000400 press show",
         "11 ok"),
        ("' add-1 f when-pin-falls 0 press show depth .", "0 0 ok"),
        # The interrupt runs them.
        ("device-handler @ ' run-pin-words = .", "-1 ok"),
    ],
)
def test_word_runs_when_a_pin_changes(line: str, answer: str) -> None:
    screen = pretend_pico().run(f"{PINS}{line}\n").splitlines()[-1]
    assert_that(screen.removeprefix(f"{line} "), equal_to(answer))


BLINKING = """25 constant led
led pin-output
led pin-high
led pin-low
: blink led pin-high 200 ms led pin-low 200 ms ;
blink
: blinks 0 do blink loop ;
20 blinks
"""


BUTTON = """15 constant button
button pin-input
variable presses
: count-press 1 presses +! ;
' count-press button when-pin-falls
: is-pressed 10 ms button pin-read 0= button forget-changes ;
: count-press is-pressed if 1 presses +! then ;
0 presses !
' count-press button when-pin-falls
25 constant led
led pin-output
: change-led is-pressed if led pin-toggle then ;
' change-led button when-pin-falls
: slow 10000 ms ;
"""


@pytest.mark.parametrize(
    ("page", "typed"), [("blink.md", BLINKING), ("button.md", BUTTON)]
)
def test_tutorial_shows_what_forth_does(page: str, typed: str) -> None:
    text = (DOCS / page).read_text()
    shown = "".join(re.findall(r"```text\n(.*?)```", text, flags=re.S))
    _, screen = pretend_pico().run(typed).split("\n", 1)
    assert_that(shown, equal_to(screen))
