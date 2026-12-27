"""The kinds of board that a kernel can be built for."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Board:
    """The name is at the end of the names of the board's own files.

    A board runs the first of its start-up files first. If it has none, it runs the
    file called start, which all boards share.
    """

    name: str
    start_files: tuple[str, ...]

    @property
    def console_file(self) -> str:
        return f"console_{self.name}"


QEMU = Board("qemu", ())
PICO = Board("pico", ("start_pico", "clock_pico", "uart_pico"))
