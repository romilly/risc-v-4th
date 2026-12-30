"""Checks that the OLED can show everything that Forth shows."""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from tests.test_oled import A, EXAMPLE, G, NOTHING, display_after
from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLES = Path(__file__).parent.parent / "examples"
SCREEN = "hex screen-clear : lines 0 do dup type-on-screen 0a type-on-screen loop ; "


def text_after(line: str) -> list[str]:
    """Load the example, type a line, and return the text of the 16 lines."""
    show = ": show 16 0 do cr [char] < emit i screen-line 21 type loop ;"
    screen = pretend_pico().run(f"{EXAMPLE}\n{show}\n{line} decimal show\n")
    lines = screen.splitlines()
    return [text[1:22].rstrip() for text in lines[-16:]]


def test_goes_down_the_screen_and_then_scrolls() -> None:
    # 14 letters A, then a B, a C and a D on the last line.
    line = SCREEN + "41 e lines 42 1 lines drop 43 1 lines drop 44 type-on-screen drop"
    assert_that(text_after(line)[:3], equal_to(["A", "A", "A"]))
    assert_that(text_after(line)[-3:], equal_to(["B", "C", "D"]))


def test_long_lines_continue_on_the_next() -> None:
    line = SCREEN + ": x 16 0 do 41 type-on-screen loop ; x 42 type-on-screen"
    assert_that(text_after(line)[:3], equal_to(["A" * 21, "AB", ""]))


@pytest.mark.parametrize(
    ("text", "rows"),
    [
        # The screen has 21 columns. A word that does not fit goes on the next line.
        ("Forth is small and simple", ["Forth is small and", "simple", ""]),
        ("Forth is small and it is", ["Forth is small and it", "is", ""]),
        # Spaces that do not fit are left out, so they never take a line of their own.
        ("Forth is small and it" + " " * 40, ["Forth is small and it", "", ""]),
    ],
)
def test_starts_new_lines_between_words(text: str, rows: list[str]) -> None:
    say = f': say s" {text}" 0 do dup i + c@ type-on-screen loop drop ;'
    assert_that(text_after(f"screen-clear {say} say")[:3], equal_to(rows))


def test_moves_a_word_when_the_screen_scrolls() -> None:
    words = "Forth is small and simple"
    say = f': say s" {words}" 0 do dup i + c@ type-on-screen loop drop ;'
    line = f"{SCREEN} 41 f lines drop {say} say"
    assert_that(text_after(line)[-3:], equal_to(["A", "Forth is small and", "simple"]))


def test_draws_again_the_line_that_a_word_leaves() -> None:
    draw_all = ": draw-all 10 0 do draw-changed-line loop ;"
    say = ': say s" Forth is small and AAA" 0 do dup i + c@ type-on-screen loop ;'
    words = "screen-clear say drop draw-all char A type-on-screen draw-all"
    display = display_after(f"{draw_all} {say} {words}")
    assert_that(display.picture(19, 0), equal_to(NOTHING))
    assert_that(display.picture(0, 1), equal_to(A))


def test_a_full_line_and_a_new_line_leave_no_gap() -> None:
    line = SCREEN + (
        ": x 15 0 do 41 type-on-screen loop ;"
        " x 0d type-on-screen 0a type-on-screen 42 type-on-screen"
    )
    assert_that(text_after(line)[:3], equal_to(["A" * 21, "B", ""]))


def test_backspace_goes_back_and_other_controls_do_nothing() -> None:
    keys = "8 41 11 42 8 20 8 43"
    line = SCREEN + " ".join(f"{key} type-on-screen" for key in keys.split())
    assert_that(text_after(line)[0], equal_to("AC"))


def test_takes_what_forth_shows() -> None:
    line = 'screen-clear : x ." Forth" take-output ; x'
    assert_that(text_after(line)[0], equal_to("Forth"))


def test_draws_only_lines_that_changed() -> None:
    words = (
        "screen-clear draw-all"
        " 0a type-on-screen 41 type-on-screen 67 type-on-screen draw-all"
    )
    display = display_after(f": draw-all 10 0 do draw-changed-line loop ; {words}")
    assert_that(display.picture(0, 0), equal_to(NOTHING))
    assert_that(display.picture(0, 1), equal_to(A))
    assert_that(display.picture(1, 1), equal_to(G))
    assert_that(display.lines_drawn[-1], equal_to(1))
    assert_that(len(display.lines_drawn), equal_to(17))


def test_does_not_draw_while_a_program_uses_i2c() -> None:
    draw_all = ": draw-all 10 0 do draw-if-free loop ;"
    busy = f"{draw_all} 24 i2c-status ! screen-clear draw-all"
    assert_that(display_after(busy).lines_drawn, equal_to([]))


def test_computer_has_a_keyboard_and_a_screen() -> None:
    keyboard, computer = (
        (EXAMPLES / name).read_text() for name in ("cardkb.fs", "computer.fs")
    )
    # A keyboard that always gives an A, and an OLED that takes no notice.
    pretend = (
        "hex : i2c-try-read 2drop 41 swap c! -1 ; : i2c-write 2drop drop ; decimal"
    )
    setup = "1 i2c-enable ! 4 i2c-status ! screen-clear"
    line = "input-end @ look-after-computer input-end @ swap - . screen-text c@ emit"
    text = "\n".join([pretend, keyboard, EXAMPLE, computer, setup, line, ""])
    screen = pretend_pico().run(text).splitlines()[-1]
    # One key arrived, and the screen begins with the ok that came after clearing it.
    assert_that(screen.removeprefix(f"{line} "), equal_to("1 ook"))
