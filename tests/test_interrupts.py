"""Checks Ctrl-C, which interrupts whatever Forth is doing, and CRITICAL."""

import shutil
import time
from collections.abc import Generator
from contextlib import closing

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_link import QemuLink
from risc_v_4th.domain.conversation import Conversation

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

CTRL_C = "\x03"
# It shows that it has started, and then that it has finished.
SLOW = ": slow .\" start \" 300 ms .\" end \" ;"


@pytest.fixture
def forth() -> Generator[Conversation]:
    with closing(QemuLink()) as link:
        conversation = Conversation(link, patience=5)
        list(conversation.wait_until_ready())
        yield conversation


def answer(forth: Conversation, line: str) -> str:
    return "".join(forth.type_line(line)).removeprefix(f"{line} ")


def answer_when_stopped(forth: Conversation, line: str, started: str = "") -> str:
    """Press Ctrl-C once, when Forth has shown the line and any text after it."""
    shown = ""
    has_stopped = False
    for piece in forth.type_line(line):
        shown += piece
        if not has_stopped and shown.startswith(f"{line} {started}"):
            forth.send_keys(CTRL_C)
            has_stopped = True
    return shown.removeprefix(f"{line} ")


@pytest.mark.parametrize(
    "definition",
    [
        ": forever begin 0 until ;",
        ": forever begin 1000 0 do i drop loop 0 until ;",
        ": forever key drop key drop ;",
        # This never reaches the end of a primitive.
        "code forever label stuck to stuck j, end-code",
    ],
)
def test_ctrl_c_stops_a_program(forth: Conversation, definition: str) -> None:
    answer(forth, definition)
    for _ in range(2):
        assert_that(
            answer_when_stopped(forth, "1 2 forever"), equal_to("\nstopped\n")
        )
        assert_that(answer(forth, "depth ."), equal_to("0 ok\n"))


def test_ctrl_c_forgets_what_has_been_typed(forth: Conversation) -> None:
    forth.send_keys("1 2 3" + CTRL_C)
    list(forth.wait_until_ready())
    assert_that(answer(forth, "depth ."), equal_to("0 ok\n"))


def test_critical_word_is_finished_first(forth: Conversation) -> None:
    answer(forth, SLOW)
    line = "' slow critical 7 ."
    shown = answer_when_stopped(forth, line, "start ")
    assert_that(shown, equal_to("start end \nstopped\n"))


def test_critical_words_can_be_nested(forth: Conversation) -> None:
    answer(forth, SLOW)
    answer(forth, ": nothing ; : outer ['] nothing critical slow ;")
    line = "' outer critical 7 ."
    shown = answer_when_stopped(forth, line, "start ")
    assert_that(shown, equal_to("start end \nstopped\n"))


@pytest.mark.parametrize(
    "line", ["' 1+ critical .", "' abort critical", "' @ critical"]
)
def test_ctrl_c_works_after_a_critical_word(forth: Conversation, line: str) -> None:
    # The last one uses a bad address.
    answer(forth, f"-1879048192 {line}")
    answer(forth, ": forever begin 0 until ;")
    assert_that(answer_when_stopped(forth, "forever"), equal_to("\nstopped\n"))


def test_critical_word_can_use_the_stack(forth: Conversation) -> None:
    assert_that(answer(forth, "3 4 ' + critical ."), equal_to("7 ok\n"))


def test_search_order_is_never_half_changed(forth: Conversation) -> None:
    # The moment that matters is very short, so this tries many different ones.
    words = "also assembler also forth previous previous"
    answer(forth, f': busy begin s" {words}" evaluate 0 until ;')
    for attempt in range(500):
        forth.send_keys("busy\r")
        time.sleep(attempt % 50 / 10_000)
        forth.send_keys(CTRL_C)
        list(forth.wait_until_ready())
        assert_that(answer(forth, "only forth 7 ."), equal_to("7 ok\n"))
