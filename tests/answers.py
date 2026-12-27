"""Shows how Forth answers what is typed."""

from risc_v_4th.adapters.qemu_runner import QemuRunner

GREETING = "risc-v-4th "


def screen_after(typed: str) -> str:
    """Type some lines, and return everything that Forth shows after its greeting."""
    greeting, _, screen = QemuRunner().run(typed).partition("\n")
    if not greeting.startswith(GREETING):
        raise ValueError(f"Forth did not start properly: {greeting}")
    return screen


def answer_to(line: str) -> str:
    """Type one line, and return what Forth writes after it."""
    return screen_after(f"{line}\n").removeprefix(f"{line} ").removesuffix("\n")
