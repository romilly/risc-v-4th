"""Checks the prompt, with a real Forth under QEMU and a pretend user."""

import os
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import time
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

# Ctrl-C only reaches a program that has a terminal of its own. It is ignored if the
# tests were started in the background, so turn it on again.
START_LIKE_A_SHELL = """
import os, signal, sys
signal.signal(signal.SIGINT, signal.SIG_DFL)
os.login_tty(0)
os.execv(sys.argv[1], sys.argv[1:])
"""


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


# These ask a terminal to mark text that is pasted, and to stop doing that.
PASTE_CODES = (b"\x1b[?2004h", b"\x1b[?2004l\r")


class Screen:
    """What a program shows on a terminal, as seen from the keyboard's end."""

    def __init__(self, keyboard: int) -> None:
        self.keyboard = keyboard
        self.unread = b""

    def read_until(self, expected: bytes) -> None:
        """Wait for some text, and forget everything up to there."""
        while expected not in self.unread:
            if not select.select([self.keyboard], [], [], 10)[0]:
                raise TimeoutError(f"{expected!r} is not in {self.unread!r}")
            self.unread += os.read(self.keyboard, 4096)
            for code in PASTE_CODES:
                self.unread = self.unread.replace(code, b"")
        self.unread = self.unread.split(expected, 1)[1]


def test_command_works_at_a_real_terminal() -> None:
    keyboard, terminal = pty.openpty()
    read_until = Screen(keyboard).read_until
    command = [*FORTH, "--qemu"]
    with subprocess.Popen(command, stdin=terminal, stdout=terminal) as forth:
        try:
            read_until(b"> ")
            os.write(keyboard, b": shout 33 emit key emit 33 emit ;\n")
            read_until(b"ok\r\n> ")
            os.write(keyboard, b"shout\n")
            read_until(b"\n!")
            os.write(keyboard, b"Z")  # there is no need to press Enter
            read_until(b"Z!ok\r\n> ")  # keys go to Forth until the prompt is back
            os.write(keyboard, b"\x1b[A")  # the up arrow brings back the last line
            read_until(b"shout")
            os.write(keyboard, b"\x15bye\n")  # Ctrl-U clears it
            assert_that(forth.wait(timeout=10), equal_to(0))
        finally:
            forth.terminate()
            os.close(keyboard)
            os.close(terminal)


def test_ctrl_c_stops_the_program_but_not_the_command() -> None:
    keyboard, terminal = pty.openpty()
    read_until = Screen(keyboard).read_until
    command = [sys.executable, "-c", START_LIKE_A_SHELL, *FORTH, "--qemu"]
    with subprocess.Popen(command, stdin=terminal, stdout=terminal) as forth:
        try:
            read_until(b"> ")
            os.write(keyboard, b": forever 33 emit begin 0 until ;\n")
            read_until(b"ok\r\n> ")
            os.write(keyboard, b"forever\n")
            read_until(b"\n!")
            os.write(keyboard, b"\x03")
            read_until(b"stopped\r\n> ")
            os.write(keyboard, b"1 2 3")
            read_until(b"1 2 3")
            # On a busy computer, input() can miss Ctrl-C straight after another key.
            time.sleep(0.2)
            os.write(keyboard, b"\x03")  # at the prompt, it forgets the line
            read_until(b"\n> ")
            os.write(keyboard, b"depth .\n")
            read_until(b"\n0 ok\r\n> ")
            os.write(keyboard, b"forever\n")
            read_until(b"\n!")
            os.write(keyboard, b"\x1c")  # Ctrl-\\ ends the command, whatever happens
            assert_that(forth.wait(timeout=10), equal_to(1))
        finally:
            forth.terminate()
            os.close(keyboard)
            os.close(terminal)


def test_pasted_lines_are_run_one_at_a_time() -> None:
    keyboard, terminal = pty.openpty()
    read_until = Screen(keyboard).read_until
    command = [sys.executable, "-c", START_LIKE_A_SHELL, *FORTH, "--qemu"]
    environment = {**os.environ, "TERM": "xterm"}
    with subprocess.Popen(
        command, stdin=terminal, stdout=terminal, env=environment
    ) as forth:
        try:
            # The terminal only marks pasted text if it has been asked to.
            assert_that(select.select([keyboard], [], [], 10)[0], equal_to([keyboard]))
            asked = b""
            while PASTE_CODES[0] not in asked:
                assert_that(bool(select.select([keyboard], [], [], 5)[0]))
                asked += os.read(keyboard, 4096)
            lines = b": seven 7 ;\rseven .\r: forever 33 emit begin 0 until ;\r"
            os.write(keyboard, b"\x1b[200~" + lines + b"\x1b[201~")
            read_until(b"until ;")
            os.write(keyboard, b"\r")
            read_until(b"\nok\r\n> seven .\r\n7 ok\r\n> : forever")
            read_until(b"\nok\r\n> ")
            # Ctrl-C forgets the lines that have not been run.
            os.write(keyboard, b"\x1b[200~forever\r8 .\x1b[201~\r")
            read_until(b"\n!")
            os.write(keyboard, b"\x03")
            read_until(b"stopped\r\n> ")
            os.write(keyboard, b"9 .\r")
            read_until(b"9 .\r\n9 ok\r\n> ")
        finally:
            forth.terminate()
            os.close(keyboard)
            os.close(terminal)


def child_of(process: subprocess.Popen[str] | subprocess.Popen[bytes]) -> Path:
    """Return a path that exists for as long as the process's child is running."""
    children = Path(f"/proc/{process.pid}/task/{process.pid}/children")
    return Path("/proc") / children.read_text().split()[0]


def test_qemu_stops_when_a_terminal_vanishes() -> None:
    # The command sees the end of its input, and then the signal.
    keyboard, terminal = pty.openpty()
    with subprocess.Popen(
        [*FORTH, "--qemu"], stdin=terminal, stdout=terminal, stderr=subprocess.DEVNULL
    ) as forth:
        screen = b""
        while b"> " not in screen:
            screen += os.read(keyboard, 4096)
        qemu = child_of(forth)
        time.sleep(0.3)  # until it is waiting for a line
        os.close(terminal)
        os.close(keyboard)
        forth.send_signal(signal.SIGHUP)
        forth.wait(timeout=10)
        for _ in range(20):  # it can take a moment to go
            if qemu.exists():
                time.sleep(0.05)
        assert_that(qemu.exists(), equal_to(False))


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
        qemu = child_of(forth)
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


def test_metacompiler_page_shows_what_forth_does() -> None:
    page = Path(__file__).parent.parent / "docs" / "metacompiler.md"
    text = "".join(re.findall(r"```text\n(.*?)```", page.read_text(), flags=re.S))
    typed = [line[2:] for line in text.splitlines() if line.startswith("> ")]
    shown = re.sub(r"^> .*\n", "", text, flags=re.M)
    assert_that(shown_after(*typed), equal_to(shown))
