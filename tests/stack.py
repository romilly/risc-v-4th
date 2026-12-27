"""Shows what a list of words leaves on the data stack."""

from pathlib import Path

from risc_v_4th.adapters.qemu_runner import QemuRunner

PRINT_STACK = (Path(__file__).parent / "data" / "print_stack.s").read_text()


def stack_after(words: str, definitions: str = "", input_text: str = "") -> list[int]:
    """Run some words, given by their labels in the kernel. The top item is last.

    A number is pushed on the stack, and so is the address of a label that has a
    quote before it, such as 'dup. The definitions are extra lines of assembly.
    """
    thread = ", ".join(to_thread(word) for word in words.split())
    first_thread = f"\n        .balign 4, 0\nfirst_thread: .word {thread}, print_stack\n"
    output = QemuRunner(threads=PRINT_STACK + definitions + first_thread).run(input_text)
    # Anything that the words write comes before the last line.
    return [signed(int(item, 16)) for item in output.split("\n")[-1].split()]


def to_thread(word: str) -> str:
    if word.startswith("'"):
        return f"literal, {word[1:]}"
    if word.lstrip("-")[0].isdigit():
        return f"literal, {word}"
    return word


def signed(cell: int) -> int:
    return cell - 2**32 if cell >= 2**31 else cell
