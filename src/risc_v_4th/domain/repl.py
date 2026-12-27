"""The prompt: reads a line from the user, types it at Forth, and shows the answer."""

from collections.abc import Iterator

from risc_v_4th.domain.conversation import Conversation
from risc_v_4th.domain.loader import Loader, file_to_include
from risc_v_4th.ports.console import Console
from risc_v_4th.ports.source_files import SourceFiles


class Repl:
    def __init__(
        self, conversation: Conversation, console: Console, files: SourceFiles
    ) -> None:
        self.conversation = conversation
        self.console = console
        self.loader = Loader(files, self.answer_to, console.write)

    def run(self) -> None:
        """Answer lines until the user has finished, or types BYE.

        BYE is not sent, because it would stop the Forth on a board until it is reset.
        """
        while (line := self.console.read_line()) is not None:
            if line.strip().lower() == "bye":
                return
            try:
                with self.console.passing_keys():
                    self.do(line)
            except ValueError as problem:
                self.console.write(f"{problem}\n")

    def do(self, line: str) -> None:
        if name := file_to_include(line):
            self.loader.load(name)
            return
        for piece in without_echo(line, self.answer_pieces(line)):
            self.console.write(piece)

    def answer_to(self, line: str) -> str:
        """Return the whole answer, without the line itself."""
        return "".join(self.answer_pieces(line)).removeprefix(f"{line} ")

    def answer_pieces(self, line: str) -> Iterator[str]:
        """Give the answer, and pass on any keys that the user presses meanwhile."""
        for piece in self.conversation.type_line(line):
            yield piece
            if keys := self.console.typed_keys():
                self.conversation.send_keys(keys)


def without_echo(line: str, pieces: Iterator[str]) -> Iterator[str]:
    """Leave out the line that the user typed, which is already on the screen.

    If Forth adds nothing but the end of the line, leave that out too.
    """
    echo = f"{line} "
    start = ""
    for piece in pieces:
        start += piece
        if not f"{echo}\n".startswith(start):
            yield start.removeprefix(echo)
            break
    yield from pieces
