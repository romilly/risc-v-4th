"""Checks the code that types at a board. QEMU takes the place of the board."""

import os
import shutil
import subprocess
import tty
from collections.abc import Iterator
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.kernel_builder import QEMU, kernel_bytes
from risc_v_4th.adapters.qemu_runner import EMULATE
from risc_v_4th.adapters.serial_runner import SerialRunner
from tests.answers import screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.fixture
def silent_port() -> Iterator[tuple[int, str]]:
    """Make a serial port. Return the end where a board would be, and its name."""
    board, computer = os.openpty()
    tty.setraw(computer)
    yield board, os.ttyname(computer)
    os.close(board)
    os.close(computer)


@pytest.fixture
def forth_port(silent_port: tuple[int, str], tmp_path: Path) -> Iterator[str]:
    board, name = silent_port
    kernel = tmp_path / "kernel.bin"
    kernel.write_bytes(kernel_bytes(QEMU))
    command = [*EMULATE, "-kernel", str(kernel)]
    with subprocess.Popen(command, stdin=board, stdout=board) as qemu:
        with open(name, "rb") as port:
            port.readline()  # the greeting shows that Forth has started
        yield name
        qemu.terminate()


def test_board_gives_the_same_screen_as_qemu(forth_port: str) -> None:
    typed = """1 2 + .
frob
: three-lines
  cr 7 .
  cr ;
three-lines

2 .
"""
    assert_that(SerialRunner(forth_port).run(typed), equal_to(screen_after(typed)))


def test_silent_board_is_reported(silent_port: tuple[int, str]) -> None:
    with pytest.raises(RuntimeError, match="The board did not answer: 1 ."):
        SerialRunner(silent_port[1], patience=0.1).run("1 .\n")
