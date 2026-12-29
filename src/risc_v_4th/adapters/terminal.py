"""The forth command: a prompt for a Forth on a board, or under QEMU."""

import argparse
import signal
import sys
from contextlib import closing
from types import FrameType

from risc_v_4th.adapters.disk_files import DiskFiles
from risc_v_4th.adapters.qemu_link import QemuLink
from risc_v_4th.adapters.serial_link import SERIAL_CABLE, SerialLink, find_board
from risc_v_4th.adapters.terminal_console import TerminalConsole
from risc_v_4th.domain.conversation import Conversation
from risc_v_4th.domain.repl import Repl
from risc_v_4th.ports.forth_link import ForthLink

# How many seconds Forth may take to say that it is ready.
START_TIME = 3
ENDINGS = (signal.SIGHUP, signal.SIGTERM, signal.SIGQUIT)


def main() -> None:
    parser = argparse.ArgumentParser(description="Type at Forth, and see its answers.")
    parser.add_argument(
        "port",
        nargs="?",
        default=find_board(),
        help=f"the board's USB cable if there is one, or else {SERIAL_CABLE}",
    )
    parser.add_argument("--qemu", action="store_true", help="run without a board")
    choices = parser.parse_args()
    # Tidy up as usual if the terminal's window is closed, so that QEMU stops too.
    # Ctrl-\ sends SIGQUIT, for when Forth does not answer Ctrl-C.
    for ending in ENDINGS:
        signal.signal(ending, stop)
    try:
        with closing(QemuLink() if choices.qemu else open_port(choices.port)) as link:
            greet(link, choices.port, choices.qemu)
            Repl(Conversation(link), TerminalConsole(), DiskFiles()).run()
    except KeyboardInterrupt:
        sys.exit("\nStopped.")
    except (EOFError, OSError) as problem:
        sys.exit(f"The connection has ended: {problem}")


def stop(number: int, frame: FrameType | None) -> None:
    # Another signal must not interrupt the tidying up.
    for ending in ENDINGS:
        signal.signal(ending, signal.SIG_IGN)
    sys.exit(1)


def open_port(port: str) -> SerialLink:
    try:
        return SerialLink(port)
    except FileNotFoundError:
        sys.exit(f"There is no {port}. Is the board plugged in?")
    except PermissionError:
        sys.exit(f"You may not use {port}. You may need to join the dialout group.")
    except BlockingIOError:
        sys.exit(f"Another program is using {port}. Close it first.")


def greet(link: ForthLink, port: str, is_new: bool) -> None:
    """Wait for Forth. A new one says its name, but a board has already done so."""
    conversation = Conversation(link, patience=START_TIME)
    try:
        if is_new:
            print("".join(conversation.wait_until_ready()), end="")
        else:
            list(conversation.type_line(""))
            print(f"Connected to the Forth on {port}. Type bye to finish.")
    except TimeoutError:
        sys.exit(
            f"Forth did not answer on {port}. The board needs version 0.2.6 or later. "
            "If it has that, unplug it and plug it in again."
        )


if __name__ == "__main__":
    main()
