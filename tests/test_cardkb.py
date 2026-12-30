"""Checks the CardKB example, with a list of keys in place of the keyboard."""

import re
import shutil
import time
from contextlib import closing
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, equal_to

from risc_v_4th.adapters.qemu_link import QemuLink
from risc_v_4th.domain.conversation import Conversation
from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLE = (Path(__file__).parent.parent / "examples" / "cardkb.fs").read_text()
REAL_KEY = re.compile(r"^: card-key\? .*?;$", flags=re.M | re.S)
ENTER, BACKSPACE, ESCAPE, FUNCTION_KEY = 13, 8, 27, 129
WAIT = [0] * 100

# The pretend chip finishes a restart at once.
READY_TO_START = "hex 10 resets 8 + ! decimal"


def keys_for(line: str) -> list[int]:
    return [*line.encode(), ENTER]


def screen_after(keys: list[int], last: str) -> str:
    """Turn on the keyboard, and return what Forth shows, up to some last words."""
    assert_that(len(REAL_KEY.findall(EXAMPLE)), equal_to(1))
    codes = [f"{key} c," for key in [0, *keys]]
    pretend = [
        "decimal create keys",
        *(" ".join(codes[i : i + 20]) for i in range(0, len(codes), 20)),
        f"variable used 0 used !  {len(codes)} constant all-keys",
        ": i2c-read drop 2drop ;",
        ": card-key? used @ all-keys < if keys used @ + c@ 1 used +! else 0 then ;",
    ]
    example = REAL_KEY.sub("\n".join(pretend), EXAMPLE)
    with closing(QemuLink(pretend_pico().image)) as link:
        conversation = Conversation(link, patience=5)
        list(conversation.wait_until_ready())
        for line in [*example.splitlines(), READY_TO_START]:
            answer = "".join(conversation.type_line(line))
            assert not answer.endswith(" ?\n"), answer
        link.send(b"card-on\r")
        screen = ""
        end = time.monotonic() + 5
        while last not in screen and time.monotonic() < end:
            screen += link.receive(0.1).decode(errors="replace")
    return screen.replace("\r", "").replace("\x11", "")


def test_types_at_the_prompt() -> None:
    keys = keys_for(": sq dup * ;") + keys_for("7 sq .")
    assert_that(screen_after(keys, "49 ok"), contains_string("\n7 sq . 49 ok"))


def test_carries_on_after_a_mistake() -> None:
    keys = keys_for("frob") + WAIT + keys_for("2 3 + .")
    screen = screen_after(keys, "5 ok")
    assert_that(screen, contains_string("frob frob ?\n2 3 + . 5 ok"))


def test_backspace_rubs_out_and_other_keys_do_nothing() -> None:
    keys = [55, FUNCTION_KEY, 57, BACKSPACE, *keys_for(" .")]
    assert_that(screen_after(keys, "7 ok"), contains_string("79\b \b . 7 ok"))


def test_escape_stops_a_program_and_not_the_keyboard() -> None:
    forever = keys_for(": forever begin 0 until ;") + keys_for("forever")
    keys = forever + WAIT + [ESCAPE] + WAIT + keys_for("8 .")
    screen = screen_after(keys, "8 ok")
    assert_that(screen, contains_string("stopped\n8 . 8 ok"))


def last_answer(line: str) -> str:
    """Load the example, with a keyboard that always gives an A, and type a line."""
    pretend = "hex : i2c-try-read i2c-talk-to drop 41 swap c! -1 ;"
    screen = pretend_pico().run(f"{pretend}\n{EXAMPLE}\nhex\n{line}\n")
    return screen.splitlines()[-1].removeprefix(f"{line} ")


def test_leaves_i2c_as_another_program_had_it() -> None:
    line = "1 i2c-enable ! 4 i2c-status ! 50 i2c-device ! card-key? . i2c-device @ ."
    assert_that(last_answer(line), equal_to("41 50 ok"))


def test_no_key_is_pressed_if_the_keyboard_is_unplugged() -> None:
    # The timer asks for keys, so a mistake here would stop the timer.
    pretend = "hex : i2c-try-read drop 2drop 0 ; 1 i2c-enable ! 4 i2c-status !"
    screen = pretend_pico().run(f"{pretend}\n{EXAMPLE}\ncard-key? . depth .\n")
    assert_that(screen.splitlines()[-1], equal_to("card-key? . depth . 0 0 ok"))


@pytest.mark.parametrize(
    ("enable", "status", "events"),
    [
        (0, 0x04, 0),  # about to choose a device
        (1, 0x24, 0),  # in the middle of a conversation
        (1, 0x00, 0),  # with commands still to send
        (1, 0x0C, 0),  # with a byte that nobody has read
        (1, 0x04, 0x200),  # finished, but the program has not noticed
    ],
)
def test_does_not_interrupt_a_conversation(
    enable: int, status: int, events: int
) -> None:
    line = (
        f"{enable} i2c-enable ! {status:x} i2c-status ! {events:x} i2c-events !"
        " card-key? ."
    )
    assert_that(last_answer(line), equal_to("0 ok"))
