"""Checks that Forth can build parts of its own kernel.

Each part must have the same bytes as in the kernel that the GNU assembler builds.
"""

import re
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


def build_with_forth(part: str, start: int, link: int, outside: dict[str, int]) -> bytes:
    """Assemble part of the kernel, given the labels that it needs from the rest."""
    known = "\n".join(f"{place} known-label {name}" for name, place in outside.items())
    before = f"also assembler\n{start} image {link} last-header !\n{known}\nhere"
    image_words = (SOURCE / "image.fs").read_text()
    typed = f"{SHOW}{image_words}\n{before}\n{part}\nshow\n"
    screen = QemuRunner().run(typed).splitlines()
    assert_that([line for line in screen if line.endswith("?")], equal_to([]))
    cells = [int(cell) for cell in screen[-1].split()[1:-1]]
    return struct.pack(f"<{len(cells)}I", *cells)


@pytest.mark.parametrize("board", [QEMU, PICO], ids=["qemu", "pico"])
@pytest.mark.parametrize("name", PARTS)
def test_part_is_the_same_as_the_kernels(
    name: str, board: Board, tmp_path: Path
) -> None:
    start, expected = gnu_part(board, PARTS[name], tmp_path)
    labels = find_labels(tmp_path / "kernel.elf")
    outside = {
        label: labels[label]
        for label in SHARED
        if not start <= labels[label] < start + len(expected)
    }
    # The first header in a part has a link to the one before, or 0 if it is the first.
    link = 0 if labels["next"] == start else struct.unpack_from("<I", expected)[0]
    part = (SOURCE / name).read_text()
    assert_that(build_with_forth(part, start, link, outside), equal_to(expected))


# Some files also have words that are lists of addresses, which are not written for
# Forth's assembler. So the primitives in these files are checked one at a time.
MIXED_FILES = {
    "text.fs": ["type", "accept"],
    "numbers.fs": ["to_number"],
}
PRIMITIVES = [(file, word) for file, words in MIXED_FILES.items() for word in words]


@pytest.mark.parametrize("board", [QEMU, PICO], ids=["qemu", "pico"])
@pytest.mark.parametrize(("file", "word"), PRIMITIVES)
def test_primitive_is_the_same_as_the_kernels(
    file: str, word: str, board: Board, tmp_path: Path
) -> None:
    start, expected = gnu_part(board, (word, word), tmp_path)
    labels = find_labels(tmp_path / "kernel.elf")
    # Each word starts with a line for its header, and then its label.
    words = re.split(r"^(?=header )", (SOURCE / file).read_text(), flags=re.M)
    (part,) = [text for text in words if f"\nlabel {word}\n" in text]
    code = re.sub(r"\\ .*", "", part)
    needed = set(re.findall(r"\b(?:to|address-of) (\w+)", code))
    outside = needed - set(re.findall(r"^label (\w+)", part, flags=re.M))
    link = struct.unpack_from("<I", expected)[0]
    known = {label: labels[label] for label in sorted(outside)}
    assert_that(build_with_forth(part, start, link, known), equal_to(expected))
