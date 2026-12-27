"""Checks that the PC knows when Forth has finished with a line."""

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.domain.conversation import Conversation
from tests.fakes import FakeLink

READY = b"\x11"


@pytest.mark.parametrize(
    "pieces",
    [
        [b"1 . 1 ok\r\n" + READY],
        [b"1 ", b". 1", b" ok\r\n", READY],
        # A silence in the middle does not mean that Forth has finished.
        [b"1 . 1 ok\r\n", b"", b"", READY],
        # This was sent before the line was typed.
        [READY, b"1 . 1 ok\r\n" + READY],
    ],
)
def test_answer_ends_when_forth_is_ready(pieces: list[bytes]) -> None:
    link = FakeLink(*pieces, b"this is not part of the answer")
    answer = "".join(Conversation(link).type_line("1 ."))
    assert_that(answer, equal_to("1 . 1 ok\n"))
    assert_that(link.sent, equal_to(b"1 .\r"))


@pytest.mark.parametrize(
    ("pieces", "answer"),
    [
        ([b"1\r", b"\n2\r\n" + READY], "1\n2\n"),
        # A carriage return alone lets a program write over a line. Do not delay it.
        ([b"1%\r", b"", b"2%\r" + READY], "1%\r2%\r"),
    ],
)
def test_ends_of_lines_are_converted(pieces: list[bytes], answer: str) -> None:
    shown = Conversation(FakeLink(*pieces)).type_line("x")
    assert_that("".join(shown), equal_to(answer))


def test_character_can_arrive_in_two_pieces() -> None:
    link = FakeLink(b"\xc2", b"\xa3" + READY)
    assert_that("".join(Conversation(link).type_line("x")), equal_to("£"))


def test_silence_is_reported_if_patience_runs_out() -> None:
    conversation = Conversation(FakeLink(), patience=0)
    with pytest.raises(TimeoutError, match="Forth did not answer"):
        list(conversation.type_line("1 ."))


def test_line_that_forth_would_cut_short_is_not_sent() -> None:
    link = FakeLink()
    with pytest.raises(ValueError, match="longer than 256"):
        list(Conversation(link).type_line("£" * 129))
    assert_that(link.sent, equal_to(b""))
