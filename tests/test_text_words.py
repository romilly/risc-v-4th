import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner
from tests.stack import stack_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

BUFFER = "\nbuffer: .space 16\n"


def output_of(thread: str) -> str:
    threads = f"\n        .balign 4\nfirst_thread: .word {thread}, bye\n"
    return QemuRunner(threads=threads).run("")


@pytest.mark.parametrize(
    ("typed", "line"),
    [
        ("abc\n", "abc"),
        # A terminal sends a carriage return instead of a new line.
        ("abc\r", "abc"),
        ("\n", ""),
        # Backspace and delete both rub out a character, if there is one.
        ("abx\bc\n", "abc"),
        ("abx\x7fc\n", "abc"),
        ("\babc\n", "abc"),
        # There is only room for 5 characters.
        ("abcdefgh\n", "abcde"),
    ],
)
def test_accept_reads_a_line(typed: str, line: str) -> None:
    expected = [7, len(line), *line.encode()]
    characters = " ".join(f"'buffer+{i} c_fetch" for i in range(len(line)))
    words = f"7 'buffer 5 accept {characters}"
    assert_that(stack_after(words, BUFFER, typed), equal_to(expected))


def test_accept_shows_what_is_typed() -> None:
    thread = "literal, line_buffer, literal, 16, accept, drop, bye"
    threads = f"\n        .balign 4\nfirst_thread: .word {thread}\n"
    output = QemuRunner(threads=threads).run("ab\bc\n")
    assert_that(output, equal_to("ab\b \bc"))


@pytest.mark.parametrize(
    ("line", "names"),
    [
        ("one", ["one"]),
        ("  one   two ", ["one", "two"]),
        ("one\ttwo", ["one", "two"]),
        ("", []),
        ("   ", []),
    ],
)
def test_parse_name_splits_a_line(line: str, names: list[str]) -> None:
    # Leave only the length of each name, then its first character.
    parse = "parse_name swap c_fetch " * len(names) + "parse_name swap drop"
    read = f"'line_buffer {len(line)} accept 'source_length store"
    expected = [n for name in names for n in (len(name), ord(name[0]))]
    assert_that(stack_after(f"{read} {parse}", "", line + "\n"), equal_to([*expected, 0]))


@pytest.mark.parametrize(
    ("text", "base", "number"),
    [
        ("0", 10, 0),
        ("1234", 10, 1234),
        ("-1234", 10, -1234),
        ("-2147483648", 10, -2147483648),
        ("4294967295", 10, -1),
        ("ff", 16, 255),
        ("FF", 16, 255),
        ("-101", 2, -5),
    ],
)
def test_text_is_converted_to_a_number(text: str, base: int, number: int) -> None:
    words = f"7 {base} base store 'text {len(text)} number"
    result = stack_after(words, f'\ntext: .ascii "{text}"\n')
    assert_that(result, equal_to([7, number, -1]))


@pytest.mark.parametrize("text", ["12x", "x", "-", "1a", "12-", "1:", "1/"])
def test_other_text_is_not_a_number(text: str) -> None:
    words = f"7 'text {len(text)} number rot 'text equals rot rot"
    result = stack_after(words, f'\ntext: .ascii "{text}"\n')
    # The text is still there, with a flag that says so.
    assert_that(result, equal_to([7, -1, len(text), 0]))


def test_to_number_carries_into_the_high_cell() -> None:
    # 2 to the power of 32, plus 1.
    words = "0 0 'text 10 to_number swap drop"
    result = stack_after(words, '\ntext: .ascii "4294967297"\n')
    assert_that(result, equal_to([1, 1, 0]))


@pytest.mark.parametrize(
    ("thread", "output"),
    [
        ("literal, 0, dot", "0 "),
        ("literal, 1203, dot", "1203 "),
        ("literal, -45, dot", "-45 "),
        ("literal, -2147483648, dot", "-2147483648 "),
        ("literal, -1, u_dot", "4294967295 "),
        ("literal, 16, base, store, literal, 0xBEEF, dot", "BEEF "),
    ],
)
def test_numbers_are_printed(thread: str, output: str) -> None:
    assert_that(output_of(thread), equal_to(output))


@pytest.mark.parametrize(
    ("words", "expected"),
    [("depth", [0]), ("5 6 depth", [5, 6, 2])],
)
def test_depth_counts_the_items(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))
