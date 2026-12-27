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
    screen = runner.run(metacompiler_source(board, text or core_text(board)))
    image = re.search(r"^show-image\s([0-9A-F\s]+) ok$", screen, flags=re.M)
    if not image:
        last_lines = "\n".join(screen.splitlines()[-5:])
        raise RuntimeError(f"Forth did not build a kernel. It ended:\n{last_lines}")
    return bytes.fromhex(image[1])


def core_text(board: Board) -> str:
    """Return the text that a board's kernel compiles when it starts."""
    shared = ["core", "assembler", "tools"]
    names = [*shared, *board.forth_files, "wait", "every", "greeting"]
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
