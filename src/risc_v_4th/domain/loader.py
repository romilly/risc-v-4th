"""Loads files of Forth source, by typing them a line at a time."""

from collections.abc import Callable
from pathlib import PurePath

from risc_v_4th.ports.source_files import SourceFiles

OK = "ok\n"
# Forth stops compiling, and empties its stacks.
ABANDON_DEFINITION = "[ abort"


def file_to_include(line: str) -> str | None:
    """Return the name in a line that says INCLUDE and a name, and nothing else."""
    words = line.split()
    if len(words) == 2 and words[0].lower() == "include":
        return words[1]
    return None


class Loader:
    def __init__(
        self,
        files: SourceFiles,
        type_line: Callable[[str], str],
        write: Callable[[str], None],
    ) -> None:
        """TYPE_LINE types a line at Forth, and returns the answer without the line."""
        self.files = files
        self.type_line = type_line
        self.write = write

    def load(self, name: str, including: tuple[str, ...] = ()) -> None:
        """Load a file. Raise ValueError, with a message, at the first mistake.

        INCLUDING has the files that are being loaded already, which led to this one.
        """
        lines = self.files.read(name).splitlines()
        for number, line in enumerate(lines, start=1):
            if other := file_to_include(line):
                self.load_other(other, (*including, name), number, line)
            else:
                self.load_line(line, f"{name}, line {number}: {line}")
        if self.is_compiling():
            self.type_line(ABANDON_DEFINITION)
            raise ValueError(f"{name}: the last definition has no ;")
        count = "1 line" if len(lines) == 1 else f"{len(lines)} lines"
        self.write(f"{name}: {count} loaded\n")

    def load_other(
        self, other: str, including: tuple[str, ...], number: int, line: str
    ) -> None:
        path = str(PurePath(including[-1]).parent / other)
        if path in including:
            raise ValueError(
                f"{including[-1]}, line {number}: {line}\nThis file includes itself."
            )
        self.load(path, including)

    def load_line(self, line: str, place: str) -> None:
        try:
            answer = self.type_line(line)
        except ValueError as problem:
            raise ValueError(f"{place}\n{problem}") from None
        shown = answer.removesuffix(OK).removesuffix("\n")
        # Without ok, this is either a mistake or some text inside a definition.
        if shown and not answer.endswith(OK) and not self.is_compiling():
            raise ValueError(f"{place}\n{shown}")
        if shown:
            self.write(f"{shown}\n")

    def is_compiling(self) -> bool:
        """Is a definition unfinished? If not, Forth says ok to an empty line."""
        return not self.type_line("").endswith(OK)
