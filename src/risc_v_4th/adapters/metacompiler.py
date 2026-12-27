"""Builds a kernel with Forth itself, instead of the GNU assembler."""

import re
from pathlib import Path

from risc_v_4th.adapters.kernel_builder import SHARED_FILES, Board
from risc_v_4th.ports.forth_runner import ForthRunner

SOURCE = Path(__file__).parent.parent / "metacompiler"


def metacompile(board: Board, runner: ForthRunner) -> bytes:
    """Type the kernel's source at a running Forth, and return the kernel it builds."""
    screen = runner.run(metacompiler_source(board))
    image = re.search(r"^show-image\s([0-9A-F\s]+) ok$", screen, flags=re.M)
    if not image:
        last_lines = "\n".join(screen.splitlines()[-5:])
        raise RuntimeError(f"Forth did not build a kernel. It ended with:\n{last_lines}")
    return bytes.fromhex(image[1])


def metacompiler_source(board: Board) -> str:
    """Return the kernel's source, in the same order as for the GNU assembler."""
    constants = board.console_file.replace("console", "constants")
    parts = [*board.start_files, *SHARED_FILES, board.console_file, "threads.s"]
    files = ["image.fs", *(name.replace(".s", ".fs") for name in [constants, *parts])]
    image_words, numbers, *kernel = [(SOURCE / name).read_text() for name in files]
    begin, end = "also assembler\nmemory-start image\n", "end-image\nshow-image\n"
    return "\n".join([image_words, numbers, begin, *kernel, end])
