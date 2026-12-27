"""Builds a kernel with Forth itself, instead of the GNU assembler."""

import re
from pathlib import Path

from risc_v_4th.adapters.kernel_builder import FORTH_SOURCE, SHARED_FILES, Board
from risc_v_4th.ports.forth_runner import ForthRunner

SOURCE = Path(__file__).parent.parent / "metacompiler"

# What the kernel compiles when it starts, in the same order as in core_source.s.
CORE_FILES = ["core.fs", "assembler.fs", "greeting.fs"]
CORE_TEXT = "".join((FORTH_SOURCE / name).read_text() for name in CORE_FILES)


def metacompile(
    board: Board, runner: ForthRunner, core_text: str = CORE_TEXT
) -> bytes:
    """Type the kernel's source at a running Forth, and return the new kernel.

    Forth must have just started, because this changes the meaning of some words.
    """
    screen = runner.run(metacompiler_source(board, core_text))
    image = re.search(r"^show-image\s([0-9A-F\s]+) ok$", screen, flags=re.M)
    if not image:
        last_lines = "\n".join(screen.splitlines()[-5:])
        raise RuntimeError(f"Forth did not build a kernel. It ended with:\n{last_lines}")
    return bytes.fromhex(image[1])


def metacompiler_source(board: Board, core_text: str = CORE_TEXT) -> str:
    """Return the kernel's source, in the same order as for the GNU assembler."""
    constants = board.console_file.replace("console", "constants")
    parts = [*board.start_files, *SHARED_FILES, board.console_file, "threads.s"]
    files = ["image.fs", *(name.replace(".s", ".fs") for name in [constants, *parts])]
    image_words, numbers, *kernel = [(SOURCE / name).read_text() for name in files]
    text = f"also assembler\n{len(core_text)} receive-text\n{core_text}"
    begin, end = "memory-start image\n", "end-image\nshow-image\n"
    return "\n".join([image_words, numbers, text + begin, *kernel, end])
