from abc import ABC, abstractmethod
from contextlib import AbstractContextManager


class Console(ABC):
    """Where the user types, and sees the answers."""

    @abstractmethod
    def read_line(self) -> str | None:
        """Ask for a line. Return None if the user has finished."""

    @abstractmethod
    def write(self, text: str) -> None: ...

    @abstractmethod
    def passing_keys(self) -> AbstractContextManager[None]:
        """While this lasts, take keys one at a time, and do not show them."""

    @abstractmethod
    def typed_keys(self) -> str:
        """Return any keys that have been pressed, without waiting."""
