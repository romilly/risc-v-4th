"""Checks that Forth can build parts of its own kernel.

Each part must have the same bytes as in the kernel that the GNU assembler builds.
"""

import shutil
import struct
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.kernel_builder import (
    PICO,
    QEMU,
    Board,
    build_kernel,
    find_labels,
    run_tool,
)
from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

SOURCE = Path(__file__).parent.parent / "src" / "risc_v_4th" / "metacompiler"
SHOW = ": show begin dup here < while dup @ u. cell+ repeat drop ;\n"

# The first and last words in each file.
PARTS = {
    "primitives.fs": ("next", "synchronise"),
    "logic.fs": ("bit_and", "zero_less_than"),
    "memory.fs": ("fetch", "c_store"),
    "arithmetic.fs": ("plus", "add_to_loop"),
}
# Labels that the parts use from other files.
SHARED = [
    "next",
    "branch_code",
    "unloop_code",
    "send_character",
    "receive_character",
    "stop",
]


def gnu_part(board: Board, words: tuple[str, str], folder: Path) -> tuple[int, bytes]:
    """Return the address and the bytes of some words that are next to each other."""
    kernel, binary = build_kernel(board, folder), folder / "kernel.bin"
    objcopy = ["riscv64-unknown-elf-objcopy", "-O", "binary"]
    run_tool([*objcopy, str(kernel), str(binary)])
    labels = find_labels(kernel)
    # A header begins with its link, 6 bytes before the name.
    headers = sorted(
        address - 6
        for label, address in labels.items()
        if label.startswith("name_") and not label.startswith("name_end")
    )
    first, last = (labels[word] for word in words)
    # The kernel's first code comes before any header.
    start = max((header for header in headers if header < first), default=first)
    end = min(header for header in headers if header > last)
    memory = min(labels["start"], labels.get("start_board", labels["start"]))
    return start, binary.read_bytes()[start - memory : end - memory]


@pytest.mark.parametrize("board", [QEMU, PICO], ids=["qemu", "pico"])
@pytest.mark.parametrize("name", PARTS)
def test_part_is_the_same_as_the_kernels(
    name: str, board: Board, tmp_path: Path
) -> None:
    start, expected = gnu_part(board, PARTS[name], tmp_path)
    labels = find_labels(tmp_path / "kernel.elf")
    outside = " ".join(
        f"{labels[label]} known-label {label}"
        for label in SHARED
        if not start <= labels[label] < start + len(expected)
    )
    # The first header in a part has a link to the one before, or 0 if it is the first.
    link = 0 if labels["next"] == start else struct.unpack_from("<I", expected)[0]
    image_words, part = ((SOURCE / file).read_text() for file in ("image.fs", name))
    # The part needs to know what comes before it in the kernel.
    before = f"{start} image {link} last-header ! {outside}"
    typed = f"{SHOW}{image_words}\nalso assembler\n{before}\nhere\n{part}\nshow\n"
    screen = QemuRunner().run(typed).splitlines()
    assert_that([line for line in screen if line.endswith("?")], equal_to([]))
    built = [int(cell) for cell in screen[-1].split()[1:-1]]
    assert_that(built, equal_to([cell for (cell,) in struct.iter_unpack("<I", expected)]))
