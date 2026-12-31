"""The kinds of board that a kernel can be built for."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Board:
    """The name is at the end of the names of the board's own files.

    A board runs the first of its start-up files first. If it has none, it runs the
    file called start, which all boards share. Its Forth files hold words that only it
    has, or that are different on each board. Its device files are the same, but they
    can use MS, which needs the board's timer.
    """

    name: str
    start_files: tuple[str, ...]
    forth_files: tuple[str, ...]
    device_files: tuple[str, ...]

    @property
    def console_file(self) -> str:
        return f"console_{self.name}"


QEMU = Board("qemu", (), ("timer_qemu", "storage_qemu", "seed_qemu"), ())
PICO = Board(
    "pico",
    ("start_pico", "clock_pico", "uart_pico"),
    (
        "timer_pico",
        "pins_pico",
        "pin_changes_pico",
        "usb_pico",
        "rom_pico",
        "storage_pico",
        "seed_pico",
    ),
    ("i2c_pico", "spi_pico"),
)
