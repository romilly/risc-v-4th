"""Checks the block editor on the display, with a list of keys for the keyboard."""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, equal_to, not_

from tests.test_cardkb import BACKSPACE, ENTER, ESCAPE, REAL_KEY
from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLES = Path(__file__).parent.parent / "examples"
NAMES = (
    "tft.fs", "screen-text.fs", "tft-text.fs", "cardkb.fs", "tft-computer.fs",
    "tft-editor.fs",
)
LEFT, UP, DOWN, RIGHT = 180, 181, 182, 183
SHOW = 1  # not a real key. It shows the text of the screen, with <> round the cursor
WIDTH = 64

NO_DISPLAY = """: spi-start-up ; : spi-end ; : ms drop ;
: spi-transfer drop 0 ; : spi-write 2drop ;
"""
PRETEND_KEYBOARD = """variable used 0 used !
: show-character ( char -- )
  dup 127 > if ." <" 127 and emit ." >" else emit then ;
: show-screen ( -- )
  20 0 do cr ." |" i screen-line 68 over + swap do i c@ show-character loop loop cr ;
: next-key ( -- key ) used @ all-keys < if keys used @ + c@ 1 used +! else 0 then ;
: card-key? ( -- char | 0 ) next-key dup 1 = if drop show-screen 0 then ;
"""


def keys_for(*pieces: str | int) -> list[int]:
    """Turn text into keys. A number is a key already."""
    return [
        key
        for piece in pieces
        for key in ([piece] if isinstance(piece, int) else piece.encode())
    ]


def screen_after(*pieces: str | int, before: str = "", then: str = "") -> str:
    """Edit block 10, press some keys, and type a line. Return what the PC shows."""
    keys = keys_for(*pieces)
    codes = [f"{key} c," for key in [*keys, 0]]
    table = [" ".join(codes[i : i + 20]) for i in range(0, len(codes), 20)]
    count = f"{len(keys)} constant all-keys"
    listed = "\n".join(["decimal create keys", *table, count, PRETEND_KEYBOARD])
    text = "\n".join((EXAMPLES / name).read_text() for name in NAMES)
    ready = "' look-after-tft-computer timer-word !"
    words = NO_DISPLAY + REAL_KEY.sub(lambda _: listed, text)
    typed = "\n".join([words, before, ready, "10 edit", then, ""])
    screen = pretend_pico(has_blocks=True).run(typed)
    start, answer = screen.split("\n10 edit ")
    assert_that(start, not_(contains_string(" ?\n")))
    return answer


def block_after(*pieces: str | int, before: str = "") -> list[str]:
    """Return the lines of block 10, up to the last one that is not empty."""
    line = "10 block 1024 type"
    text = screen_after(*pieces, before=before, then=line).split(f"{line} ")[1]
    lines = [text[i : i + WIDTH].rstrip() for i in range(0, 16 * WIDTH, WIDTH)]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def rows_shown(
    *pieces: str | int, leave: list[str | int], before: str = ""
) -> list[str]:
    """Return the rows of the screen, after the keys. Any that are left over after the
    editor would go to the prompt, so LEAVE must be exactly those that it needs."""
    screen = screen_after(*pieces, SHOW, *leave, before=before)
    return [row[1:].rstrip() for row in screen.splitlines() if row.startswith("|")]


SAVE = (ESCAPE, "y")
TWO_LINES = "10 list 0 put one two\n1 put three\nflush"


def test_types_into_an_empty_block() -> None:
    lines = block_after(": sq dup * ;", ENTER, "7 sq .", *SAVE)
    assert_that(lines, equal_to([": sq dup * ;", "7 sq ."]))


def test_typing_pushes_the_rest_of_the_line_along() -> None:
    lines = block_after(*[RIGHT] * 4, "and ", *SAVE, before=TWO_LINES)
    assert_that(lines, equal_to(["one and two", "three"]))


def test_backspace_pulls_the_rest_of_the_line_back() -> None:
    lines = block_after(*[RIGHT] * 4, BACKSPACE, BACKSPACE, *SAVE, before=TWO_LINES)
    assert_that(lines, equal_to(["ontwo", "three"]))


def test_backspace_does_nothing_at_the_start_of_a_line() -> None:
    lines = block_after(DOWN, BACKSPACE, "X", *SAVE, before=TWO_LINES)
    assert_that(lines, equal_to(["one two", "Xthree"]))


def test_arrows_move_the_cursor_and_stop_at_the_edges() -> None:
    corner = [LEFT, UP, LEFT, "A", *[DOWN] * 20, *[RIGHT] * 5, LEFT, "B", UP, "C"]
    lines = block_after(*corner, *SAVE)
    assert_that(lines, equal_to(["A", *[""] * 13, " " * 6 + "C", " " * 5 + "B"]))


def test_the_last_column_stays_empty() -> None:
    # Forth would join a word there to the first one on the next line.
    lines = block_after("x" * 70, BACKSPACE, "y", *SAVE)
    assert_that(lines, equal_to(["x" * 62 + "y"]))
    rows = rows_shown("x" * 64, leave=[ESCAPE, "n"])
    assert_that(rows[19], contains_string("This line is full"))


def test_leaving_without_keeping_the_changes() -> None:
    lines = block_after("mistake ", ESCAPE, "n", before=TWO_LINES)
    assert_that(lines, equal_to(["one two", "three"]))


def test_can_change_your_mind_about_leaving() -> None:
    lines = block_after("A", ESCAPE, RIGHT, "B", *SAVE)
    assert_that(lines, equal_to(["AB"]))


def test_leaves_at_once_if_nothing_changed() -> None:
    line = "screen-columns @ . depth ."
    screen = screen_after(DOWN, ESCAPE, before=TWO_LINES, then=line)
    assert_that(screen, equal_to(f"ok\n{line} 40 0 ok\n"))


def test_shows_the_block_and_the_cursor() -> None:
    rows = rows_shown(DOWN, RIGHT, leave=[ESCAPE], before=TWO_LINES)
    assert_that(len(rows), equal_to(20))
    assert_that(rows[0], equal_to("block 10"))
    assert_that(rows[2:5], equal_to(["one two", "t<h>ree", ""]))
    assert_that(rows[19], contains_string("Esc"))


def test_asks_whether_to_keep_the_changes() -> None:
    rows = rows_shown("A", ESCAPE, leave=["n"])
    assert_that(rows[19], contains_string("Keep the changes?"))


def test_needs_the_display_and_the_keyboard() -> None:
    screen = screen_after(before="variable timer-word")
    assert_that(screen, contains_string("type tft-computer first"))


def test_says_if_there_is_no_such_block() -> None:
    screen = screen_after(ESCAPE, then="99 edit")
    assert_that(screen, contains_string("99 edit no such block"))
