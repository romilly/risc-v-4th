"""Shows what a list of words leaves on the data stack."""

from pathlib import Path

from risc_v_4th.adapters.qemu_runner import QemuRunner

PRINT_STACK = (Path(__file__).parent / "data" / "print_stack.s").read_text()


def stack_after(words: str) -> list[int]:
    """Run some words, given by their labels in the kernel. The top item is last."""
    thread = ["literal, " + word if is_number(word) else word for word in words.split()]
    first_thread = f"first_thread: .word {', '.join([*thread, 'print_stack'])}\n"
    output = QemuRunner(threads=PRINT_STACK + first_thread).run("")
    return [signed(int(item, 16)) for item in output.split()]


def is_number(word: str) -> bool:
    return word.lstrip("-")[0].isdigit()


def signed(cell: int) -> int:
    return cell - 2**32 if cell >= 2**31 else cell
