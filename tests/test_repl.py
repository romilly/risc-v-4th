"""Checks the prompt, with a real Forth under QEMU and a pretend user."""

import os
import pty
import select
import shutil
import signal
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, equal_to

from risc_v_4th.adapters.disk_files import DiskFiles
from risc_v_4th.adapters.qemu_link import QemuLink
from risc_v_4th.domain.conversation import Conversation
from risc_v_4th.domain.repl import Repl
from tests.fakes import FakeConsole

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

FORTH = [sys.executable, "-m", "risc_v_4th.adapters.terminal"]


def shown_after(*lines: str, keys: str = "") -> str:
    """Type some lines at the prompt, and return what the user sees."""
    console = FakeConsole(*lines, keys=keys)
    with closing(QemuLink()) as link:
        conversation = Conversation(link, patience=5)
        list(conversation.wait_until_ready())
        Repl(conversation, console, DiskFiles()).run()
    return console.shown


@pytest.mark.parametrize(
    ("lines", "shown"),
    [
        (["1 2 + ."], "3 ok\n"),
        (["frob", "7 ."], "frob ?\n7 ok\n"),
        # The user has seen what they typed, so an unfinished definition shows nothing.
        ([": seven", "7", ";", "seven ."], "ok\n7 ok\n"),
        ([": two-lines cr 1 . cr 2 . ;", "two-lines"], "ok\n\n1 \n2 ok\n"),
        # It waits for a program that prints a line and then does nothing for a time.
        ([": slow 1 . cr 200 ms 2 . ;", "slow", "3 ."], "ok\n1 \n2 ok\n3 ok\n"),
        ([""], "ok\n"),
        (["1 .", "bye", "2 ."], "1 ok\n"),
        (["BYE ", "2 ."], ""),
        (["x" * 257, "1 ."], "This line is longer than 256 characters.\n1 ok\n"),
    ],
)
def test_prompt_shows_the_answers(lines: list[str], shown: str) -> None:
    assert_that(shown_after(*lines), equal_to(shown))


def test_keys_go_to_a_program_that_is_running() -> None:
    assert_that(shown_after("key emit", keys="Z"), equal_to("Zok\n"))


def test_command_can_take_its_lines_from_a_file() -> None:
    command = [*FORTH, "--qemu"]
    result = subprocess.run(
        command, input="1 2 + .\n", capture_output=True, text=True, timeout=20
    )
    assert_that(result.stderr, equal_to(""))
    assert_that(result.stdout, contains_string("\n3 ok\n"))


def test_command_works_at_a_real_terminal() -> None:
    keyboard, terminal = pty.openpty()
    screen = b""

    def read_until(expected: bytes) -> None:
        nonlocal screen
        while expected not in screen:
            if not select.select([keyboard], [], [], 10)[0]:
                raise TimeoutError(f"{expected!r} is not in {screen!r}")
            screen += os.read(keyboard, 4096)

    command = [*FORTH, "--qemu"]
    with subprocess.Popen(command, stdin=terminal, stdout=terminal) as forth:
        try:
            read_until(b"> ")
            os.write(keyboard, b": shout 33 emit key emit 33 emit ;\n")
            read_until(b"ok\r\n")
            os.write(keyboard, b"shout\n")
            read_until(b"\n!")
            os.write(keyboard, b"Z")  # there is no need to press Enter
            read_until(b"!Z!ok")
            os.write(keyboard, b"\x1b[A")  # the up arrow brings back the last line
            read_until(b"> shout")
            os.write(keyboard, b"\x15bye\n")  # Ctrl-U clears it
            assert_that(forth.wait(timeout=10), equal_to(0))
        finally:
            forth.terminate()
            os.close(keyboard)
            os.close(terminal)


@pytest.mark.parametrize("ending", [signal.SIGHUP, signal.SIGTERM])
def test_qemu_stops_with_the_command(ending: signal.Signals) -> None:
    # Closing the terminal's window sends SIGHUP.
    with subprocess.Popen(
        [*FORTH, "--qemu"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as forth:
        assert forth.stdin and forth.stdout
        forth.stdin.write("1 2 + .\n")
        forth.stdin.flush()
        while "3 ok" not in forth.stdout.readline():
            pass
        children = Path(f"/proc/{forth.pid}/task/{forth.pid}/children")
        qemu = Path("/proc") / children.read_text().split()[0]
        assert_that(qemu.exists(), equal_to(True))
        forth.send_signal(ending)
        forth.wait(timeout=10)
        assert_that(qemu.exists(), equal_to(False))


def test_missing_port_is_explained() -> None:
    result = subprocess.run(
        [*FORTH, "/dev/no-such-port"], capture_output=True, text=True, timeout=20
    )
    assert_that(result.returncode, equal_to(1))
    assert_that(result.stderr, contains_string("There is no /dev/no-such-port"))
