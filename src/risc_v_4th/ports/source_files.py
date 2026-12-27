from abc import ABC, abstractmethod


class SourceFiles(ABC):
    """Files of Forth source."""

    @abstractmethod
    def read(self, name: str) -> str:
        """Return a file's text. Raise ValueError, with a message, if that fails."""
