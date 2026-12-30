"""Checks text on the 3.5 inch display, with a pretend display."""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, equal_to, not_

from tests.pretend_tft import PretendTft
from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLES = Path(__file__).parent.parent / "examples"
FILES = ("screen-text.fs", "tft.fs", "tft-text.fs")
WHITE, BLACK, RED, BLUE = 7, 0, 4, 1

# Show each byte instead of sending it. A command begins with a full stop.
SHOW_BYTES = """hex
: spi-start-up ;
: ms ( n -- ) drop ;
: spi-end ;
: spi-transfer ( byte -- byte ) sio 20 + @ 80 = if ." ." 0 sio 20 + ! then
  base @ swap hex u. base ! 0 ;
: spi-write ( address length -- )
  over + swap ?do i c@ spi-transfer drop loop ;
decimal
"""
DRAW_ALL = ": draw-all 40 0 do draw-changed-line loop ;\n"


def answer_to(line: str) -> str:
    text = "\n".join((EXAMPLES / name).read_text() for name in FILES)
    screen = pretend_pico().run(f"{SHOW_BYTES}{text}\n{DRAW_ALL}{line}\n")
    before, answer = screen.split(f"\n{line} ")
    assert_that(before, not_(contains_string(" ?\n")))
    return answer


def display_after(line: str) -> PretendTft:
    return display_from(answer_to(f"{line} depth ."))


def display_from(screen: str) -> PretendTft:
    """Obey the commands in an answer, which ends with the depth of the stack."""
    answer = screen.split()
    assert_that(answer[-2:], equal_to(["0", "ok"]))
    display = PretendTft()
    for message in " ".join(answer[:-2]).split(".")[1:]:
        command, *data = (int(number, 16) for number in message.split())
        display.receive(command, data)
    return display


def drawn(shape: str, ink: int, paper: int, size: int = 2) -> list[list[int]]:
    """Make each pixel of a shape into 2 by 2, unless the letters are small."""
    rows = [
        [ink if pixel == "#" else paper for pixel in row for _ in range(size)]
        for row in shape.split()
    ]
    return [row for row in rows for _ in range(size)]


def drawn_medium(shape: str, ink: int, paper: int) -> list[list[int]]:
    """Make most rows of a shape into 2, but not the top and bottom of a capital letter.

    So a capital is 5 pixels wide and 12 tall. There are 2 more empty rows at the end.
    """
    rows = [
        [ink if pixel == "#" else paper for pixel in f"{row}."] for row in shape.split()
    ]
    copies = (1, 2, 2, 2, 2, 2, 1, 2)
    tall = [row for row, count in zip(rows, copies, strict=True) for _ in range(count)]
    return tall + [[paper] * 7] * 2


A = ".###.. #...#. #...#. #####. #...#. #...#. #...#. ......"
G = "...... ...... .####. #...#. #...#. .####. ....#. .###.."
NOTHING = " ".join(["......"] * 8)
NO_SMALL_LETTER = [[BLACK] * 6] * 8
SAY = ': say s" Ag" 0 do dup i + c@ type-on-screen loop drop ; '


def test_shows_white_letters_on_black() -> None:
    display = display_after(f"{SAY}tft-text-start say draw-all")
    assert_that(display.character(0, 0), equal_to(drawn(A, WHITE, BLACK)))
    assert_that(display.character(1, 0), equal_to(drawn(G, WHITE, BLACK)))
    assert_that(display.character(39, 19), equal_to(drawn(NOTHING, WHITE, BLACK)))


def test_draws_only_lines_that_changed() -> None:
    line = f"{SAY}tft-text-start draw-all 10 type-on-screen say draw-all"
    display = display_after(line)
    assert_that(display.character(1, 1), equal_to(drawn(G, WHITE, BLACK)))
    assert_that(display.rows_drawn, equal_to([*range(0, 320, 16), 16]))


def test_can_change_the_colours() -> None:
    line = f"{SAY}tft-text-start draw-all red blue tft-colours say draw-all"
    display = display_after(line)
    assert_that(display.character(0, 0), equal_to(drawn(A, RED, BLUE)))
    assert_that(display.character(39, 19), equal_to(drawn(NOTHING, RED, BLUE)))


def test_goes_down_the_screen_and_then_scrolls() -> None:
    lines = ": lines 0 do [char] A type-on-screen 10 type-on-screen loop ; "
    line = f"{SAY}{lines}tft-text-start 20 lines say draw-all"
    display = display_after(line)
    assert_that(display.character(0, 18), equal_to(drawn(A, WHITE, BLACK)))
    assert_that(display.character(1, 19), equal_to(drawn(G, WHITE, BLACK)))


def test_small_letters_are_half_the_size() -> None:
    line = f"{SAY}tft-text-start small-letters red blue tft-colours say draw-all"
    display = display_after(line)
    assert_that(display.small_character(0, 0), equal_to(drawn(A, RED, BLUE, 1)))
    assert_that(display.small_character(1, 0), equal_to(drawn(G, RED, BLUE, 1)))
    assert_that(display.small_character(79, 39), equal_to(drawn(NOTHING, RED, BLUE, 1)))


def test_small_letters_fill_40_lines_of_80() -> None:
    lines = ": lines 0 do [char] A type-on-screen 10 type-on-screen loop ; "
    gap = ": gap 79 0 do bl type-on-screen loop ; "
    line = f"{SAY}{lines}{gap}tft-text-start small-letters 39 lines gap say draw-all"
    display = display_after(line)
    # Only the A fits on its line, so the word goes on a new one, and the rest scroll.
    assert_that(display.small_character(0, 37), equal_to(drawn(A, WHITE, BLACK, 1)))
    assert_that(display.small_character(79, 38), equal_to(NO_SMALL_LETTER))
    assert_that(display.small_character(0, 39), equal_to(drawn(A, WHITE, BLACK, 1)))
    assert_that(display.small_character(1, 39), equal_to(drawn(G, WHITE, BLACK, 1)))


def test_can_go_back_to_large_letters() -> None:
    line = f"{SAY}tft-text-start small-letters say large-letters say draw-all"
    display = display_after(line)
    assert_that(display.character(1, 0), equal_to(drawn(G, WHITE, BLACK)))
    assert_that(len(display.rows_drawn), equal_to(20))


def test_medium_letters_are_narrow_and_tall() -> None:
    line = f"{SAY}tft-text-start medium-letters red blue tft-colours say draw-all"
    display = display_after(line)
    assert_that(display.medium_character(0, 0), equal_to(drawn_medium(A, RED, BLUE)))
    assert_that(display.medium_character(1, 0), equal_to(drawn_medium(G, RED, BLUE)))
    assert_that(len(display.rows_drawn), equal_to(20))
    # 68 letters leave 4 pixels, which keep them away from the left edge.
    assert_that(display.part(0, 0, 4, 320), equal_to([[BLUE] * 4] * 320))


def test_a_line_of_a_block_fits_across_medium_letters() -> None:
    line = f"{SAY}: gap 65 0 do bl type-on-screen loop ; "
    display = display_after(f"{line}tft-text-start medium-letters gap say draw-all")
    letter = display.medium_character(66, 0)
    assert_that(letter, equal_to(drawn_medium(G, WHITE, BLACK)))


def test_can_change_between_medium_and_small_letters() -> None:
    line = f"{SAY}tft-text-start medium-letters small-letters say draw-all"
    display = display_after(line)
    assert_that(display.small_character(1, 0), equal_to(drawn(G, WHITE, BLACK, 1)))


def test_can_show_a_cursor_on_a_letter() -> None:
    line = f"{SAY}tft-text-start say 0 screen-line dup c@ 128 or swap c! draw-all"
    display = display_after(line)
    # The gap beside the letter does not change.
    cursor = A.replace("#", "x").replace(".", "#").replace("x", ".")
    cursor = " ".join(row[:5] + "." for row in cursor.split())
    assert_that(display.character(0, 0), equal_to(drawn(cursor, WHITE, BLACK)))
    assert_that(display.character(1, 0), equal_to(drawn(G, WHITE, BLACK)))


# In memory, nothing sets the pins that are high, so say that GP5 and GP9 are.
PINS = "sio 16 + ! 5 spi-selected !"


def test_waits_while_a_program_uses_spi() -> None:
    line = f"tft-text-start draw-all 65 type-on-screen 512 {PINS} draw-if-spi-free"
    assert_that(len(display_after(line).rows_drawn), equal_to(20))


def test_leaves_the_selected_device_as_it_was() -> None:
    line = f"tft-text-start draw-all 544 {PINS} draw-if-spi-free spi-selected @ ."
    assert_that(answer_to(line).split()[-2:], equal_to(["5", "ok"]))
    drawing = f"tft-text-start draw-all 65 type-on-screen 544 {PINS} draw-if-spi-free"
    assert_that(len(display_after(drawing).rows_drawn), equal_to(21))
