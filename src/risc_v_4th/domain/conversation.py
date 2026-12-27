"""Types lines at Forth, and knows when each answer is complete."""

import codecs
import time
from collections.abc import Iterator

from risc_v_4th.ports.forth_link import ForthLink

# Forth sends this control character, XON, each time that it is ready for a line.
READY = b"\x11"
# Forth ignores the rest of a longer line.
LINE_LENGTH = 256
# How long to wait for more before doing something else.
PAUSE = 0.02


class LineEnds:
    """Changes each carriage return and new line into a new line, as Python expects.

    The two can arrive in separate pieces, so wait for the next piece after the first.
    """

    def __init__(self) -> None:
        self.waiting = ""

    def convert(self, text: str) -> str:
        whole = self.waiting + text
        self.waiting = "\r" if text and whole.endswith("\r") else ""
        return whole.removesuffix(self.waiting).replace("\r\n", "\n")


class Conversation:
    def __init__(self, link: ForthLink, patience: float | None = None) -> None:
        """Patience is how many seconds of silence to allow. None is for ever."""
        self.link = link
        self.patience = patience

    def type_line(self, line: str) -> Iterator[str]:
        """Type a line, and give the answer in pieces, as they arrive.

        The answer begins with the line itself, because Forth shows what is typed. A
        piece is empty if Forth is silent, so that the caller can do something else.
        """
        data = line.encode()
        if len(data) > LINE_LENGTH:
            raise ValueError(f"This line is longer than {LINE_LENGTH} characters.")
        # Keys that a program did not use may have been answered since the last line.
        while self.link.receive(0):
            pass
        self.link.send(data + b"\r")
        yield from self.wait_until_ready()

    def wait_until_ready(self) -> Iterator[str]:
        """Give what Forth writes, until it is ready for a line."""
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        line_ends = LineEnds()
        something_came = False
        last_heard = time.monotonic()
        while True:
            data = self.link.receive(PAUSE)
            if data:
                last_heard = time.monotonic()
            elif self.patience is not None:
                if time.monotonic() - last_heard > self.patience:
                    raise TimeoutError("Forth did not answer.")
            if not something_came:
                data = data.lstrip(READY)  # this was for the line before
            something_came = something_came or bool(data)
            text, ready, _ = data.partition(READY)
            yield line_ends.convert(decoder.decode(text))
            if ready:
                yield line_ends.convert("")
                return

    def send_keys(self, keys: str) -> None:
        self.link.send(keys.encode())
