from abc import ABC, abstractmethod


class ForthLink(ABC):
    """A connection to a running Forth, which carries characters both ways."""

    @abstractmethod
    def send(self, data: bytes) -> None: ...

    @abstractmethod
    def receive(self, seconds: float) -> bytes:
        """Return what has arrived, waiting up to this long for something.

        If nothing arrives, return nothing. Raise EOFError if the connection has ended.
        """

    @abstractmethod
    def close(self) -> None: ...
