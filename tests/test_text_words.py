import shutil

import pytest
from hamcrest import assert_that, ends_with, equal_to

from tests.answers import answer_to, screen_after
from tests.stack import stack_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

BUFFER = "create buffer 16 allot\n"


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
    show = "[char] < emit buffer swap type [char] > emit ."
    read = f"{BUFFER}: try 7 buffer 5 accept {show} ; try\n"
    assert_that(screen_after(read + typed), ends_with(f"<{line}>7 ok\n"))


def test_accept_shows_what_is_typed() -> None:
    read = f"{BUFFER}: try buffer 16 accept drop ; try\n"
    assert_that(screen_after(read + "ab\bc\n"), ends_with("; try ab\b \bcok\n"))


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
    show = "begin parse-name dup while type [char] | emit repeat 2drop"
    expected = "".join(f"{name}|" for name in names)
    screen = screen_after(f": names {show} ;\nnames {line}\n")
    assert_that(screen, ends_with(f"\nnames {line} {expected}ok\n"))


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
    result = stack_after(f"7 {base} base ! text number?", f': text s" {text}" ;')
    assert_that(result, equal_to([7, number, -1]))


@pytest.mark.parametrize("text", ["12x", "x", "-", "1a", "12-", "1:", "1/"])
def test_other_text_is_not_a_number(text: str) -> None:
    words = "7 text number? rot text drop = rot rot"
    result = stack_after(words, f': text s" {text}" ;')
    # The text is still there, with a flag that says so.
    assert_that(result, equal_to([7, -1, len(text), 0]))


def test_to_number_carries_into_the_high_cell() -> None:
    # 2 to the power of 32, plus 1.
    result = stack_after('0 0 s" 4294967297" >number swap drop')
    assert_that(result, equal_to([1, 1, 0]))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("0 .", "0 ok"),
        ("1203 .", "1203 ok"),
        ("-45 .", "-45 ok"),
        ("-2147483648 .", "-2147483648 ok"),
        ("-1 u.", "4294967295 ok"),
        ("48879 16 base ! .", "BEEF ok"),
    ],
)
def test_numbers_are_printed(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("words", "expected"),
    [("depth", [0]), ("5 6 depth", [5, 6, 2])],
)
def test_depth_counts_the_items(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))
