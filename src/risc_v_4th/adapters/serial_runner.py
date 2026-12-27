"""Runs Forth source on a board that is connected to a serial port."""

from contextlib import closing

from risc_v_4th.adapters.serial_link import SerialLink
from risc_v_4th.domain.conversation import Conversation
from risc_v_4th.ports.forth_runner import ForthRunner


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
        with closing(SerialLink(self.port)) as link:
            conversation = Conversation(link, self.patience)
            answers = [
                "".join(conversation.type_line(line)) for line in source.splitlines()
            ]
        return "".join(answers)
