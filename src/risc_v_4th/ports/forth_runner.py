from abc import ABC, abstractmethod


class ForthRunner(ABC):
    """Runs Forth source on a kernel. Every implementation must give the same output."""

    @abstractmethod
    def run(self, source: str) -> str:
        """Type the source at the kernel, and return everything that it writes."""
