"""Stand-ins for a user and for a connection to Forth."""

from collections.abc import Generator
from contextlib import contextmanager

from risc_v_4th.ports.console import Console
from risc_v_4th.ports.forth_link import ForthLink


class FakeLink(ForthLink):
    """Gives some pieces of text, one each time that it is asked. b"" is a silence."""

    def __init__(self, *pieces: bytes) -> None:
        self.pieces = list(pieces)
        self.sent = b""

    def send(self, data: bytes) -> None:
        self.sent += data

    def receive(self, seconds: float) -> bytes:
        # Nothing arrives until something has been sent.
        return self.pieces.pop(0) if self.sent and self.pieces else b""

    def close(self) -> None:
        pass


class FakeConsole(Console):
    """A user who types some lines, and some keys while Forth is busy."""

    def __init__(self, *lines: str, keys: str = "") -> None:
        self.lines = list(lines)
        self.keys = keys
        self.shown = ""

    def read_line(self) -> str | None:
        return self.lines.pop(0) if self.lines else None

    def write(self, text: str) -> None:
        self.shown += text

    @contextmanager
    def passing_keys(self) -> Generator[None]:
        yield

    def typed_keys(self) -> str:
        keys, self.keys = self.keys, ""
        return keys
