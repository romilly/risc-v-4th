"""Checks floating-point numbers against the PC's own, bit by bit.

Python works in double precision. For one of + - * and /, rounding its answer again to
single precision always gives the right single-precision answer.
"""

import math
import random
import shutil
import struct
from collections.abc import Callable
from pathlib import Path

import pytest
from hamcrest import assert_that, empty, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

SOURCE = Path(__file__).parent.parent / "examples" / "floating-point.fs"
# These let a test give a number, and see the answer, as the bits that hold it.
TOOLS = """create cell-1 1 floats allot  create cell-2 1 floats allot
: give ( bits1 bits2 -- ) cell-2 ! cell-1 ! cell-1 f@ cell-2 f@ ;
: bits ( -- bits ) cell-1 f! cell-1 @ ;
"""
SMALLEST = 2.0**-126


def forth(lines: list[str]) -> list[str]:
    """Load the words, type some lines, and return Forth's answer to each."""
    screen = QemuRunner().run(f"{SOURCE.read_text()}\n{TOOLS}" + "\n".join(lines) + "\n")
    shown = screen.splitlines()
    mistakes = [line for line in shown[: -len(lines)] if line.endswith("?")]
    assert_that(mistakes, empty())
    return [
        answer.removeprefix(line).strip()
        for line, answer in zip(lines, shown[-len(lines) :], strict=True)
    ]


def answer_to(line: str) -> str:
    return forth([line])[0]


def bits(number: float) -> int:
    """Return the cell that should hold a number. Very small ones become 0."""
    if math.isnan(number):
        return 0x7FC00000
    try:
        (cell,) = struct.unpack("<I", struct.pack("<f", number))
    except OverflowError:
        return 0xFF800000 if number < 0 else 0x7F800000
    return cell & 0x80000000 if abs(number) < SMALLEST else cell


def number(cell: int) -> float:
    return struct.unpack("<f", struct.pack("<I", cell))[0]


def divide(a: float, b: float) -> float:
    if b == 0:
        sign = math.copysign(1, a) * math.copysign(1, b)
        return math.nan if a == 0 or math.isnan(a) else sign * math.inf
    return a / b


AWKWARD = [
    *(0.0, -0.0, 1.0, -1.0, 1.5, 3.0, 2.0**24, SMALLEST, -SMALLEST),
    *(math.inf, -math.inf, math.nan),
    *(number(0x7F7FFFFF), number(0x3F7FFFFF), number(0x3F800001)),
    number(0x3DCCCCCD),  # 0.1e
]
OPERATIONS: dict[str, Callable[[float, float], float]] = {
    "f+": lambda a, b: a + b,
    "f-": lambda a, b: a - b,
    "f*": lambda a, b: a * b,
    "f/": divide,
}


def pairs() -> list[tuple[float, float]]:
    """Return pairs of numbers, some with similar sizes and some with very different ones."""
    chance = random.Random(2012)
    pairs = [(a, b) for a in AWKWARD for b in AWKWARD]
    for spread in (1, 12, 30, 126):
        for _ in range(100):
            middle = chance.randint(-126 + spread, 127 - spread)
            a, b = (
                number(
                    chance.getrandbits(1) << 31
                    | (middle + chance.randint(-spread, spread) + 127 or 1) << 23
                    | chance.getrandbits(23)
                )
                for _ in range(2)
            )
            pairs.append((a, b))
    return pairs


@pytest.mark.parametrize("word", OPERATIONS)
def test_arithmetic_is_right_to_the_last_bit(word: str) -> None:
    cases = pairs()
    lines = [f"{bits(a):x} {bits(b):x} give {word} bits u." for a, b in cases]
    answers = forth(["hex", *lines])[1:]
    wrong = [
        f"{a!r} {b!r} {word} gave {answer}, not {bits(OPERATIONS[word](a, b)):X}"
        for (a, b), answer in zip(cases, answers, strict=True)
        if answer != f"{bits(OPERATIONS[word](a, b)):X} ok"
    ]
    assert_that(wrong, empty())


def test_comparisons() -> None:
    cases = [(a, b) for a in AWKWARD for b in AWKWARD]
    lines = [f"{bits(a):x} {bits(b):x} give f< ." for a, b in cases]
    answers = forth(["hex", *lines])[1:]
    assert_that(answers, equal_to([f"{-1 if a < b else 0} ok" for a, b in cases]))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("0e f0= . -0e f0= . 1e f0= . -0e f0< . -1e f0< . 1e f0< .", "-1 -1 0 0 -1 0 ok"),
        ("1e 2e fmax f. 1e 2e fmin f. -3e fabs f. 3e fnegate f.", "2. 1. 3. -3. ok"),
        ("1e 1.05e 0.1e f~ . 1e 1.2e 0.1e f~ . 1e 1e 0e f~ . 0e -0e 0e f~ .", "-1 0 -1 0 ok"),
        ("100e 101e -0.01e f~ . 100e 103e -0.01e f~ .", "-1 0 ok"),
        # The stack
        ("1e 2e 3e frot f. f. f.", "1. 3. 2. ok"),
        ("1e 2e fover f. f. f. 4e fdup f. f. 5e 6e fswap f. f.", "1. 2. 1. 4. 4. 5. 6. ok"),
        ("1e 2e fdepth . fdrop fdepth . fdrop fdepth .", "2 1 0 ok"),
        ("fdrop", "floating-point stack underflow"),
        (": many 40 0 do 1e loop ; many", "floating-point stack overflow"),
        # Whole numbers
        ("7 s>f f. -7 s>f f. 16777217 s>f f>s .", "7. -7. 16777216 ok"),
        ("2.9e f>s . -2.9e f>s . 1e9 f>d . . -1e9 f>d . .", "2 -2 0 1000000000 -1 -1000000000 ok"),
        ("0 1 d>f f>d . . 1e12 f>d d>f 1e12 f- f0= .", "1 0 -1 ok"),
        ("2.5e floor f. -2.5e floor f. -2e floor f. 0.5e floor f.", "2. -3. -2. 0. ok"),
        ("2.5e fround f. 3.5e fround f. -2.6e fround f. 1e20 fround 1e20 f- f.", "2. 4. -3. 0. ok"),
        ("2.9e ftrunc f. -2.9e ftrunc f.", "2. -2. ok"),
        # Memory
        ("fvariable v 2.5e v f! v f@ f. 1.25e fconstant c c f. c f.", "2.5 1.25 1.25 ok"),
        ("3 floats . 0 float+ .", "12 4 ok"),
        # In a definition
        (": area fdup f* 3.14159e f* ; 2e area f.", "12.56636 ok"),
    ],
)
def test_words(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


def test_typed_numbers_are_the_nearest_that_there_are() -> None:
    """With 10 to a power beyond 13, the last bit may be wrong, but only just."""
    chance = random.Random(314)
    texts = ["3.14e", "1e", "1.e", "+1.23E-1", "-1.23E+1", "0.1e", "1e38", "3.4028235e38"]
    texts += ["1e39", "-1e39", "1.17549435e-38", "1e-50", "123456789e", "16777217e"]
    texts += ["3.14159265358979323846e", "0.000000000001e", "100000000000000000000000e"]
    for _ in range(200):
        digits = chance.randint(1, 9)
        texts.append(f"{chance.uniform(1, 10):.{digits}f}e{chance.randint(-13 + digits, 13)}")
    nearest = len(texts)
    for _ in range(100):
        texts.append(f"{chance.uniform(1, 10):.6f}e{chance.randint(-37, 37)}")
    answers = forth([f"{text} bits u." for text in texts])
    expected = [bits(float(f"{text}0" if text.lower().endswith("e") else text)) for text in texts]
    errors = [
        abs(int(answer.removesuffix(" ok")) - cell)
        for answer, cell in zip(answers, expected, strict=True)
    ]
    wrong = [(text, error) for text, error in zip(texts, errors, strict=True) if error]
    assert_that([text for text, _ in wrong if text in texts[:nearest]], empty())
    assert_that([text for text, error in wrong if error > 1], empty())


@pytest.mark.parametrize("name", ["3.14", "e", "-e", ".e", "1e5e", "1e5x", "1x5e", "1d5", "1+5"])
def test_other_names_are_still_unknown(name: str) -> None:
    assert_that(answer_to(name), equal_to(f"{name} ?"))


def test_floating_point_numbers_need_base_ten() -> None:
    assert_that(forth(["hex", "1e ."])[1], equal_to("1E ok"))
    assert_that(forth(["hex", "1.5e"])[1], equal_to("1.5e ?"))


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("3.14e", "-1 3.14 ok"),
        ("3", "-1 3. ok"),
        (".5", "-1 0.5 ok"),
        ("1d2", "-1 100. ok"),
        ("1+2", "-1 100. ok"),
        ("", "-1 0. ok"),
        ("  ", "-1 0. ok"),
        ("x", "0 ok"),
        ("1e2e", "0 ok"),
    ],
)
def test_to_float(text: str, answer: str) -> None:
    line = f': try s" {text}" >float dup . if f. then ; try'
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("0e f. -0e f. 100e f. 0.001e f. 123.456e f.", "0. -0. 100. 0.001 123.456 ok"),
        ("1e 3e f/ f. 2e 3e f/ f. 9999999.6e f.", "0.3333333 0.6666667 10000000. ok"),
        ("1e 0e f/ f. -1e 0e f/ f. 0e 0e f/ f.", "inf -inf nan ok"),
        ("3.14e fs. 1234e fs. 0.00012e fs. -1e fs. 0e fs.", "3.14E0 1.234E3 1.2E-4 -1.E0 0.E0 ok"),
        ("3.14e fe. 1234e fe. 0.00012e fe. 12345678e fe.", "3.14E0 1.234E3 120.E-6 12.34568E6 ok"),
        ("precision . 3 set-precision 3.14159e f. 2e 3e f/ fs.", "7 3.14 6.67E-1 ok"),
        ("create t 5 allot 3.14159e t 5 represent . . . t 5 type space", "-1 0 1 31416 ok"),
        ("create t 5 allot -0.05e t 5 represent . . . t 5 type space", "-1 -1 -1 50000 ok"),
    ],
)
def test_printing(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


def test_nine_digits_are_enough_to_get_the_same_number_back() -> None:
    chance = random.Random(9)
    cells = [chance.randint(1, 254) << 23 | chance.getrandbits(23) for _ in range(150)]
    lines = [f"{cell} 0 give fdrop fs." for cell in cells]
    shown = forth(["9 set-precision", *lines])[1:]
    returned = [bits(float(text.removesuffix(" ok"))) for text in shown]
    assert_that(returned, equal_to(cells))
