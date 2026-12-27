"""Checks that Forth can build parts of its own kernel.

Each part must have the same bytes as in the kernel that the GNU assembler builds.
"""

import re
import shutil
import struct
from pathlib import Path

import pytest
from hamcrest import assert_that, ends_with, equal_to, has_items

from risc_v_4th.adapters.kernel_builder import (
    KERNEL,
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


def gnu_kernel(board: Board, folder: Path) -> tuple[dict[str, int], int, bytes]:
    """Return the kernel's labels, the address where it begins, and its bytes."""
    kernel, binary = build_kernel(board, folder), folder / "kernel.bin"
    objcopy = ["riscv64-unknown-elf-objcopy", "-O", "binary"]
    run_tool([*objcopy, str(kernel), str(binary)])
    labels = find_labels(kernel)
    memory = min(labels["start"], labels.get("start_board", labels["start"]))
    return labels, memory, binary.read_bytes()


def find_headers(labels: dict[str, int]) -> list[int]:
    """Return where each header begins: at its link, 6 bytes before the name."""
    return sorted(
        address - 6
        for label, address in labels.items()
        if re.fullmatch(r"name_\d+", label)
    )


def gnu_part(board: Board, words: tuple[str, str], folder: Path) -> tuple[int, bytes]:
    """Return the address and the bytes of some words that are next to each other."""
    labels, memory, code = gnu_kernel(board, folder)
    headers = find_headers(labels)
    first, last = (labels[word] for word in words)
    # The kernel's first code comes before any header.
    start = max((header for header in headers if header < first), default=first)
    end = min(header for header in headers if header > last)
    return start, code[start - memory : end - memory]


def build_with_forth(
    part: str, start: int, link: int, outside: dict[str, int], board: Board
) -> bytes:
    """Assemble part of the kernel, given the labels that it needs from the rest."""
    known = "\n".join(f"{place} known-label {name}" for name, place in outside.items())
    before = f"also assembler\n{start} image {link} last-header !\n{known}\nhere"
    constants = "constants_qemu.fs" if board == QEMU else "constants_pico.fs"
    image_words = "".join(
        (SOURCE / name).read_text() for name in ["image.fs", constants]
    )
    typed = f"{SHOW}{image_words}\n{before}\n{part}\nshow\n"
    screen = QemuRunner().run(typed).splitlines()
    messages = (" ?", "underflow", "away", "already", "end")
    mistakes = [line for line in screen if line.endswith(messages)]
    assert_that(mistakes, equal_to([]))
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
    assert_that(build_with_forth(part, start, link, outside, board), equal_to(expected))


# Other files also have data, and words that are lists of addresses. Those are not
# written for Forth's assembler, so each piece of machine code is checked on its own.
# Pieces are separated by blank lines, and each has a label.
MIXED_FILES = [
    "text",
    "numbers",
    "interpreter",
    "dictionary",
    "compiler",
    "core_source",
    "start",
    "console_qemu",
    "start_pico",
    "clock_pico",
    "uart_pico",
    "console_pico",
]


def find_pieces() -> list[tuple[Board, str, str]]:
    """Return the board, the first label and the code of every piece."""
    pieces: list[tuple[Board, str, str]] = []
    for name in MIXED_FILES:
        boards = [
            board
            for board, other in [(QEMU, "pico"), (PICO, "qemu")]
            if not name.endswith(other)
        ]
        source = SOURCE / f"{name}.fs"
        text = source.read_text() if source.exists() else ""
        for part in text.split("\n\n"):
            if labels := placed_labels(part):
                pieces += [(board, labels[0], part) for board in boards]
    return pieces


def placed_labels(forth: str) -> list[str]:
    return re.findall(r"^label (\w+)", forth, flags=re.M)


PIECES = find_pieces()
PIECE_NAMES = [
    f"{label}-{'qemu' if board == QEMU else 'pico'}" for board, label, _ in PIECES
]


def find_words(
    labels: dict[str, int], memory: int, code: bytes
) -> dict[str, tuple[int, int]]:
    """Return where the header and the code field of each word are, by name."""
    words: dict[str, tuple[int, int]] = {}
    for header in find_headers(labels):
        name = header - memory + 6
        length = code[name - 1]
        code_field = (header + 6 + length + 3) & -4
        words[code[name : name + length].decode()] = header, code_field
    return words


# Words that are written in ordinary Forth, which the new kernel's compiler turns into
# lists of addresses.
DEFINITIONS = [
    (board, name, part)
    for path in sorted(SOURCE.glob("*.fs"))
    if path.stem in MIXED_FILES
    for part in path.read_text().split("\n\n")
    for name in re.findall(r"^:(?:internal)? (\S+)", part, flags=re.M)
    for board in (QEMU, PICO)
]
DEFINITION_NAMES = [
    f"{name}-{'qemu' if board == QEMU else 'pico'}" for board, name, _ in DEFINITIONS
]


def test_some_words_are_written_in_forth() -> None:
    names = [name for _, name, _ in DEFINITIONS]
    assert_that(names, has_items("CR", "SPACE", "NUMBER?", "print-digits", "U.", "."))


def find_ends(labels: dict[str, int]) -> list[int]:
    """Return every place where a word can end, because something else begins there.

    In the kernel's files, blank lines separate the words. So a label that is not the
    first after a blank line is inside a word.
    """
    parts = [
        part for path in KERNEL.glob("*.s") for part in path.read_text().split("\n\n")
    ]
    first = [re.search(r"^(\w+):", part, flags=re.M) for part in parts]
    starts = [labels[label[1]] for label in first if label and label[1] in labels]
    return [*find_headers(labels), *starts]


@pytest.mark.parametrize(("board", "name", "part"), DEFINITIONS, ids=DEFINITION_NAMES)
def test_definition_is_the_same_as_the_kernels(
    board: Board, name: str, part: str, tmp_path: Path
) -> None:
    labels, memory, code = gnu_kernel(board, tmp_path)
    words = find_words(labels, memory, code)
    # An internal word has no header. Its name is like its label in the kernel.
    internal = labels.get(name.replace("-", "_"), 0)
    start, code_field = words.get(name, (internal, internal))
    end = min(place for place in find_ends(labels) if place > code_field)
    link = struct.unpack_from("<I", code, start - memory)[0]
    places = {word: code_field for word, (_, code_field) in words.items()}
    for word in set(part.split()) - set(places):
        if label := labels.get(word.replace("-", "_")):
            places[word] = label
    compiled = {"LIT", "EXIT", "BRANCH", "0BRANCH"}
    used = (compiled | set(part.split()) | set(part.upper().split())) - {name}
    known = "\n".join(
        f"{places[word]} known-word {word}" for word in sorted(used & set(places))
    )
    enter = {"enter": labels["enter"]}
    built = build_with_forth(f"{known}\n{part}", start, link, enter, board)
    assert_that(built, equal_to(code[start - memory : end - memory]))


@pytest.mark.parametrize(("board", "first", "part"), PIECES, ids=PIECE_NAMES)
def test_piece_is_the_same_as_the_kernels(
    board: Board, first: str, part: str, tmp_path: Path
) -> None:
    labels, memory, code = gnu_kernel(board, tmp_path)
    headers = find_headers(labels)
    start, link = labels[first], 0
    if re.search("^header ", part, flags=re.M):
        start = max(header for header in headers if header < start)
        link = struct.unpack_from("<I", code, start - memory)[0]
    placed = placed_labels(part)
    # The piece ends at the next header, or at the next label that it does not have.
    # CODE-FIELD does the work of the first word's label for its code.
    ours = {*placed, f"{first}_code"}
    others = [address for label, address in labels.items() if label not in ours]
    end = min(place for place in [*headers, *others] if place > labels[first])
    needed = re.findall(r"\b(?:to|address-of) (\w+)", re.sub(r"\\ .*", "", part))
    outside = {label: labels[label] for label in sorted(set(needed) - set(placed))}
    built = build_with_forth(part, start, link, outside, board)
    assert_that(built, equal_to(code[start - memory : end - memory]))


def machine_code_labels(assembly: str) -> set[str]:
    """Return the labels in a file that are followed by an instruction."""
    found: set[str] = set()
    waiting: set[str] = set()
    for line in re.sub(r"#.*", "", assembly).splitlines():
        if label := re.match(r"(\w+):", line):
            waiting.add(label[1])
        elif line.strip():
            if not line.split()[0].startswith((".", "header")):
                found |= waiting
            waiting = set()
    return found


FILES = [path.stem for path in sorted(KERNEL.glob("*.s")) if path.stem != "headers"]


@pytest.mark.parametrize("name", FILES)
def test_no_machine_code_is_missing(name: str) -> None:
    source = SOURCE / f"{name}.fs"
    placed = set(placed_labels(source.read_text() if source.exists() else ""))
    placed |= {f"{label}_code" for label in placed}
    missing = machine_code_labels((KERNEL / f"{name}.s").read_text()) - placed
    assert_that(sorted(missing), equal_to([]))


def test_new_kernels_loops_go_to_the_right_places(tmp_path: Path) -> None:
    labels, memory, code = gnu_kernel(QEMU, tmp_path)
    words = find_words(labels, memory, code)
    exit_word, branch, zero_branch, dup = (
        words[name][1] for name in ("EXIT", "BRANCH", "0BRANCH", "DUP")
    )
    known = f"""{branch} known-word BRANCH
{zero_branch} known-word 0BRANCH
{exit_word} known-word EXIT
{dup} known-word DUP
"""
    loops = ":internal loops begin dup until\nbegin dup while dup repeat ;\n"
    built = build_with_forth(known + loops, 4096, 0, {"enter": labels["enter"]}, QEMU)
    assert_that(
        struct.unpack(f"<{len(built) // 4}I", built),
        equal_to(
            (
                labels["enter"],
                *(dup, zero_branch, 4100),
                *(dup, zero_branch, 4136, dup, branch, 4112),
                exit_word,
            )
        ),
    )


def test_definition_without_an_end_is_reported() -> None:
    # EVALUATE's text has no next line, where the end could be.
    typed = ': try s" : BROKEN dup" evaluate ;\n' + (SOURCE / "image.fs").read_text()
    screen = QemuRunner().run(f"{typed}\nalso assembler\n4096 image\ntry\n")
    assert_that(screen, ends_with("this definition has no end\n"))
