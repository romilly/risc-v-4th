"""Runs Forth source on a board that is connected to a serial port."""

import os
import select
import termios
import time
import tty

from risc_v_4th.ports.forth_runner import ForthRunner

# Forth ends its answer to a line with ok, except while it compiles or after a mistake.
# Then the answer is complete when the board has written nothing for this long.
PAUSE = 0.04


class SerialRunner(ForthRunner):
    """Types one line at a time, and waits for the answer before typing the next.

    The board must have Forth on it already, and no other program can use the port.
    What was defined before is still there.
    """

    def __init__(self, port: str, patience: float = 5) -> None:
        """Patience is how many seconds to wait for a board that says nothing."""
        self.port = port
        self.patience = patience

    def run(self, source: str) -> str:
        device = os.open(self.port, os.O_RDWR | os.O_NOCTTY)
        settings = termios.tcgetattr(device)
        try:
            set_up(device)
            lines = [self.type_line(device, line) for line in source.splitlines()]
        finally:
            termios.tcsetattr(device, termios.TCSANOW, settings)
            os.close(device)
        return b"".join(lines).decode(errors="replace").replace("\r\n", "\n")

    def type_line(self, device: int, line: str) -> bytes:
        os.write(device, line.encode() + b"\r")
        answer = b""
        last_heard = time.monotonic()
        while True:
            is_complete = len(answer) > len(line) and answer.endswith(b"\r\n")
            wait = 0 if is_complete and answer.endswith(b" ok\r\n") else PAUSE
            if select.select([device], [], [], wait)[0]:
                answer += os.read(device, 4096)
                last_heard = time.monotonic()
            elif is_complete:
                return answer
            elif time.monotonic() - last_heard > self.patience:
                raise RuntimeError(f"The board did not answer: {line}")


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
