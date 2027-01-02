"""Checks EVERY, which runs a word at regular intervals."""

import shutil
import time
from collections.abc import Generator
from contextlib import closing

import pytest
from hamcrest import (
    all_of,
    assert_that,
    equal_to,
    greater_than_or_equal_to,
    less_than_or_equal_to,
)

from risc_v_4th.adapters.qemu_link import QemuLink
from risc_v_4th.domain.conversation import Conversation

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


class Prompt:
    def __init__(self, link: QemuLink) -> None:
        self.conversation = Conversation(link, patience=5)
        list(self.conversation.wait_until_ready())
        self.answer("variable ticks : tick 1 ticks +! ;")

    def answer(self, line: str) -> str:
        shown = "".join(self.conversation.type_line(line))
        return shown.removeprefix(f"{line} ").removesuffix("\n")

    def number(self, line: str) -> int:
        return int(self.answer(line).removesuffix(" ok"))


@pytest.fixture
def forth() -> Generator[Prompt]:
    with closing(QemuLink()) as link:
        yield Prompt(link)


def test_word_runs_at_regular_intervals(forth: Prompt) -> None:
    ticks = forth.number("' tick 10 every 305 ms timer-off ticks @ .")
    # A busy computer can lose a few.
    assert_that(ticks, all_of(greater_than_or_equal_to(20), less_than_or_equal_to(31)))


def test_ms_makes_up_for_the_time_that_a_word_takes(forth: Prompt) -> None:
    """BUSY takes 3 milliseconds out of every 4. A browser that pauses the simulated
    Pico does the same, and waits must not become longer."""
    forth.answer(": since ( start -- milliseconds )")
    forth.answer("  timer swap - ticks-per-millisecond / ;")
    forth.answer(": busy timer begin dup since 2 > until drop ;")
    forth.answer(": time-ms ( milliseconds -- ) timer swap ms since ;")
    waited = forth.number("' busy 4 every 200 time-ms timer-off .")
    assert_that(waited, greater_than_or_equal_to(200))
    assert_that(waited, less_than_or_equal_to(230))


def test_word_runs_while_forth_waits_for_a_line(forth: Prompt) -> None:
    forth.answer("' tick 10 every")
    time.sleep(0.2)
    assert_that(forth.number("timer-off ticks @ ."), greater_than_or_equal_to(10))


def test_timer_off_stops_it(forth: Prompt) -> None:
    forth.answer("' tick 5 every 50 ms timer-off 0 ticks !")
    assert_that(forth.number("50 ms ticks @ ."), equal_to(0))


def test_word_can_stop_itself(forth: Prompt) -> None:
    forth.answer(": three-times tick ticks @ 3 = if timer-off then ;")
    assert_that(forth.number("' three-times 2 every 100 ms ticks @ ."), equal_to(3))


def test_other_programs_do_not_notice(forth: Prompt) -> None:
    # This uses both stacks, a loop, strings and multiplication, in the word too.
    work = "0 20000 0 do i 7 * 3 / i xor + loop"
    forth.answer(f": work {work} ;")
    forth.answer(": busy-tick tick 9 0 do i dup * drop loop s\" abc\" 2drop ;")
    expected = forth.answer("1 2 work . . .")
    forth.answer("' busy-tick 1 every")
    for _ in range(20):
        assert_that(forth.answer("1 2 work . . ."), equal_to(expected))
    assert_that(forth.number("timer-off ticks @ ."), greater_than_or_equal_to(5))


def test_slow_word_leaves_time_for_other_programs(forth: Prompt) -> None:
    forth.answer(": slow 5 ms tick ;")
    forth.answer("' slow 1 every")
    assert_that(forth.answer("1 2 + ."), equal_to("3 ok"))
    assert_that(forth.answer("' tick 0 every 7 ."), equal_to("7 ok"))


@pytest.mark.parametrize(
    ("mistake", "message"),
    [("-1879048192 @ drop", "bad address"), ("true abort\" oh dear\"", "oh dear")],
)
def test_mistake_stops_the_timer(forth: Prompt, mistake: str, message: str) -> None:
    forth.answer(f": wrong tick {mistake} ;")
    shown = forth.answer("' wrong 5 every 1000 ms")
    assert_that(shown, equal_to(message))
    assert_that(forth.number("50 ms ticks @ ."), equal_to(1))
    # It can be used again afterwards.
    forth.answer("' tick 5 every 50 ms timer-off")
    assert_that(forth.number("ticks @ ."), greater_than_or_equal_to(3))


def test_critical_word_is_not_interrupted(forth: Prompt) -> None:
    forth.answer("variable during : hold 50 ms ticks @ during ! ;")
    forth.answer("' tick 5 every 0 ticks ! ' hold critical 20 ms timer-off")
    # One tick can come between the two words.
    assert_that(forth.number("during @ ."), less_than_or_equal_to(1))
    assert_that(forth.number("ticks @ ."), greater_than_or_equal_to(2))


def test_long_interval_does_not_overflow(forth: Prompt) -> None:
    # This is more than 32 bits can count, on either board.
    assert_that(
        forth.number("' tick 86400000 every 50 ms timer-off ticks @ ."), equal_to(0)
    )


def test_ctrl_c_stops_a_program_and_not_the_timer(forth: Prompt) -> None:
    forth.answer(": forever begin 0 until ;")
    forth.answer("' tick 5 every")
    forth.conversation.send_keys("forever\r")
    time.sleep(0.1)
    forth.conversation.send_keys("\x03")
    list(forth.conversation.wait_until_ready())
    forth.answer("0 ticks !")
    assert_that(forth.number("100 ms ticks @ ."), greater_than_or_equal_to(5))
