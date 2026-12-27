"""The user's own terminal."""

import os
import readline  # input() uses this for line editing, and to remember earlier lines
import select
import sys
import termios
import tty
from collections.abc import Generator
from contextlib import contextmanager

from risc_v_4th.ports.console import Console

PROMPT = "> "

readline.set_auto_history(True)
# Ask the terminal to mark text that is pasted, so that input() returns all of its lines
# together. Otherwise, the lines after the first would look like keys for a program.
readline.parse_and_bind("set enable-bracketed-paste on")
CTRL_C = "\x03"


class TerminalConsole(Console):
    def __init__(self) -> None:
        self.keyboard = sys.stdin.fileno()
        # The lines may come from a file instead.
        self.has_keys = sys.stdin.isatty()
        self.pasted_lines: list[str] = []

    def read_line(self) -> str | None:
        if self.pasted_lines:
            line = self.pasted_lines.pop(0)
            print(f"{PROMPT}{line}")  # show which line the next answer is for
            return line
        text = self.read_text()
        if text is None or "\n" not in text:
            return text
        line, *self.pasted_lines = text.splitlines()
        return line

    def read_text(self) -> str | None:
        """Ask for a line, or for several if they are pasted."""
        while True:
            try:
                return input(PROMPT if self.has_keys else "")
            except EOFError:
                return None
            except KeyboardInterrupt:
                if not self.has_keys:
                    raise
                print()  # Ctrl-C forgets the line, so ask for another

    def write(self, text: str) -> None:
        sys.stdout.write(text)
        sys.stdout.flush()

    @contextmanager
    def passing_keys(self) -> Generator[None]:
        if not self.has_keys:
            yield
            return
        settings = termios.tcgetattr(self.keyboard)
        tty.setcbreak(self.keyboard)
        self.pass_ctrl_c()
        try:
            yield
        finally:
            termios.tcsetattr(self.keyboard, termios.TCSANOW, settings)

    def pass_ctrl_c(self) -> None:
        """Make Ctrl-C a key like any other, so that it stops Forth and not this."""
        settings = termios.tcgetattr(self.keyboard)
        control_characters = settings[6]
        control_characters[termios.VINTR] = os.fpathconf(
            self.keyboard, "PC_VDISABLE"
        ).to_bytes()
        termios.tcsetattr(self.keyboard, termios.TCSANOW, settings)

    def typed_keys(self) -> str:
        if self.has_keys and select.select([self.keyboard], [], [], 0)[0]:
            keys = os.read(self.keyboard, 32).decode(errors="replace")
            if CTRL_C in keys:
                self.pasted_lines.clear()
            return keys
        return ""
