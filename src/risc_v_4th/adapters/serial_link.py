"""A connection to a board, through a serial port."""

import fcntl
import os
import select
import termios
import tty
from pathlib import Path

from risc_v_4th.ports.forth_link import ForthLink

# Linux makes a link here for each USB serial port, with the device's name in it.
PORT_NAMES = Path("/dev/serial/by-id")
SERIAL_CABLE = "/dev/ttyUSB0"


def find_board(names: Path = PORT_NAMES) -> str:
    """Return the port of a board's own USB socket, or a serial cable's if none is there.

    If there are several boards, this chooses the first.
    """
    boards = sorted(names.glob("*risc-v-4th*"))
    return str(boards[0].resolve()) if boards else SERIAL_CABLE


class SerialLink(ForthLink):
    """The board must have Forth on it already, and keeps what was defined before."""

    def __init__(self, port: str) -> None:
        self.device = os.open(port, os.O_RDWR | os.O_NOCTTY)
        try:
            # Two programs would each get some of the characters.
            fcntl.flock(self.device, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.settings = termios.tcgetattr(self.device)
            set_up(self.device)
        except BaseException:
            os.close(self.device)
            raise

    def send(self, data: bytes) -> None:
        os.write(self.device, data)

    def receive(self, seconds: float) -> bytes:
        if not select.select([self.device], [], [], seconds)[0]:
            return b""
        data = os.read(self.device, 4096)
        if not data:
            raise EOFError("The serial port has gone.")
        return data

    def close(self) -> None:
        try:
            termios.tcsetattr(self.device, termios.TCSANOW, self.settings)
        finally:
            os.close(self.device)


def set_up(device: int) -> None:
    """Use 115200 bits per second, and forget anything that arrived earlier."""
    tty.setraw(device)
    settings = termios.tcgetattr(device)
    input_speed, output_speed = 4, 5
    settings[input_speed] = settings[output_speed] = termios.B115200
    # 8 bits to a character. Do not wait for a modem.
    control = 2
    settings[control] = termios.CS8 | termios.CREAD | termios.CLOCAL
    termios.tcsetattr(device, termios.TCSANOW, settings)
    termios.tcflush(device, termios.TCIOFLUSH)
