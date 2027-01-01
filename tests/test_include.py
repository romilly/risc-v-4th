"""Checks that INCLUDE loads files from the PC."""

import shutil
from contextlib import closing
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.disk_files import DiskFiles
from risc_v_4th.adapters.qemu_link import QemuLink
from risc_v_4th.domain.conversation import Conversation
from risc_v_4th.domain.repl import Repl
from tests.fakes import FakeConsole

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


def shown_after(folder: Path, files: dict[str, str], *lines: str) -> str:
    """Write some files, then type some lines at the prompt."""
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
    console = FakeConsole(*lines)
    with closing(QemuLink()) as link:
        conversation = Conversation(link, patience=5)
        list(conversation.wait_until_ready())
        Repl(conversation, console, DiskFiles(folder)).run()
    return console.shown


SQUARE = """\\ Multiply a number by itself.
: square ( n -- n*n )
  dup * ;

7 square .
"""


@pytest.mark.parametrize(
    ("files", "lines", "shown"),
    [
        (
            {"square.fs": SQUARE},
            ["include square.fs", "5 square ."],
            "49 \nsquare.fs: 5 lines loaded\n25 ok\n",
        ),
        # Other files are found from the folder of the file that includes them.
        (
            {"all.fs": "include lib/a.fs\n2 .\n", "lib/a.fs": "INCLUDE b.fs",
             "lib/b.fs": "1 ."},
            ["include all.fs"],
            "1 \nlib/b.fs: 1 line loaded\nlib/a.fs: 1 line loaded\n2 \n"
            "all.fs: 2 lines loaded\n",
        ),
        # Loading stops at the first mistake, and the prompt still works.
        (
            {"bad.fs": ": twice\n  dupp + ;\n1 .\n"},
            ["include bad.fs", "2 ."],
            "bad.fs, line 2:   dupp + ;\ndupp ?\n2 ok\n",
        ),
        (
            {"all.fs": "1 drop\ninclude bad.fs\n3 .\n", "bad.fs": "drop"},
            ["include all.fs"],
            "bad.fs, line 1: drop\nstack underflow\n",
        ),
        # So does using a word at the prompt that only works inside a definition.
        (
            {"bad.fs": "1 constant one\n5 0 do i . loop\n2 constant one\n"},
            ["include bad.fs", "one ."],
            "bad.fs, line 2: 5 0 do i . loop\n"
            "do only works inside a definition\n1 ok\n",
        ),
        # Text that is shown in the middle of a definition is not a mistake.
        (
            {"talk.fs": ": five\n.( Hello)\n5 ;\nfive .\n"},
            ["include talk.fs"],
            "Hello\n5 \ntalk.fs: 4 lines loaded\n",
        ),
        (
            {"open.fs": ": five\n5\n"},
            ["include open.fs", "2 ."],
            "open.fs: the last definition has no ;\n2 ok\n",
        ),
        (
            {"long.fs": "1 drop\n" + "x" * 257},
            ["include long.fs", "2 ."],
            f"long.fs, line 2: {'x' * 257}\n"
            "This line is longer than 256 characters.\n2 ok\n",
        ),
        ({}, ["include none.fs", "2 ."], "There is no file called none.fs\n2 ok\n"),
        (
            {"loop.fs": "include loop.fs"},
            ["include loop.fs"],
            "loop.fs, line 1: include loop.fs\nThis file includes itself.\n",
        ),
        # Forth itself has no such word.
        ({}, ["include"], "include ?\n"),
    ],
)
def test_files_are_loaded(
    tmp_path: Path, files: dict[str, str], lines: list[str], shown: str
) -> None:
    assert_that(shown_after(tmp_path, files, *lines), equal_to(shown))


def test_examples_can_be_loaded(tmp_path: Path) -> None:
    text = (Path(__file__).parent.parent / "examples" / "gcd.fs").read_text()
    shown = shown_after(tmp_path, {"gcd.fs": text}, "include gcd.fs", "48 18 gcd .")
    assert_that(shown, equal_to("gcd.fs: 5 lines loaded\n6 ok\n"))


def test_file_that_is_not_text_is_reported(tmp_path: Path) -> None:
    (tmp_path / "forth.uf2").write_bytes(b"\xff\xfe\x00")
    shown = shown_after(tmp_path, {}, "include forth.uf2")
    assert_that(shown, equal_to("forth.uf2 is not a text file.\n"))
