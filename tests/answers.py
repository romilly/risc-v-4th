"""Shows how Forth answers a line that is typed."""

from risc_v_4th.adapters.qemu_runner import QemuRunner


def answer_to(line: str) -> str:
    """Type one line, and return what Forth writes after it."""
    screen = QemuRunner().run(f"{line}\n")
    return screen.removeprefix(f"{line} ").removesuffix("\n")
