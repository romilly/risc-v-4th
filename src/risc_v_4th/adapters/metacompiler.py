"""Builds a kernel by typing its source at a running Forth."""

import re
from pathlib import Path

from risc_v_4th.adapters.board import Board
from risc_v_4th.ports.forth_runner import ForthRunner

SOURCE = Path(__file__).parent.parent / "metacompiler"
SHARED_FILES = [
    "start",
    "primitives",
    "arithmetic",
    "logic",
    "memory",
    "text",
    "numbers",
    "interpreter",
    "traps",
    "interrupts",
    "copy",
    "compiler",
    "core_source",
    "dictionary",
]

# What the kernel compiles when it starts.
FORTH_SOURCE = Path(__file__).parent.parent / "forth"


def metacompile(
    board: Board, runner: ForthRunner, text: str | None = None
) -> bytes:
    """Type the kernel's source at a running Forth, and return the new kernel.

    Forth must have just started, because this changes the meaning of some words. The
    text is what the new kernel compiles when it starts, if it is not the usual one.
    """
    source = metacompiler_source(board, text or core_text(board))
    screen = runner.run(source)
    if mistakes := find_mistakes(source, screen):
        raise RuntimeError("Forth found mistakes:\n" + "\n".join(mistakes))
    image = re.search(r"^show-image\s([0-9A-F\s]+) ok$", screen, flags=re.M)
    if not image:
        last_lines = "\n".join(screen.splitlines()[-5:])
        raise RuntimeError(f"Forth did not build a kernel. It ended:\n{last_lines}")
    return bytes.fromhex(image[1])


def find_mistakes(source: str, screen: str) -> list[str]:
    """Return the lines where Forth says something other than ok.

    After a mistake, Forth ignores the rest of the line and carries on with the next.
    So it would still build a kernel, but with something missing. In the middle of a
    definition, Forth shows only the line that was typed. At the end of a long one,
    there is no space before ok.
    """
    typed = {line.rstrip() for line in source.splitlines()}
    shown = screen.partition("\nshow-image")[0].splitlines()
    return [
        line
        for line in shown[1:]  # the first line is the greeting
        if not line.endswith(" ok")
        and line.removesuffix("ok").rstrip() not in typed
    ]


def core_text(board: Board) -> str:
    """Return the text that a board's kernel compiles when it starts."""
    shared = ["core", "assembler", "tools"]
    after_board = ["random", "blocks", "wait", "every"]
    names = [*shared, *board.forth_files, *after_board, *board.device_files, "greeting"]
    return "".join((FORTH_SOURCE / f"{name}.fs").read_text() for name in names)


def metacompiler_source(board: Board, text: str) -> str:
    """Return everything that must be typed. The kernel's first code comes first."""
    names = [*board.start_files, *SHARED_FILES, board.console_file, "threads"]
    return "\n".join(
        [
            read_source("image"),
            read_source(f"constants_{board.name}"),
            "also assembler",
            f"{len(text)} receive-text\n{text}memory-start image",
            *(read_source(name) for name in names),
            "end-image",
            "show-image\n",
        ]
    )


def read_source(name: str) -> str:
    return (SOURCE / f"{name}.fs").read_text()
