"""Checks the file that keeps the words for the 3.5 inch display in blocks."""

import re
import shutil
from functools import cache
from pathlib import Path

import pytest
from hamcrest import (
    assert_that,
    contains_string,
    ends_with,
    equal_to,
    has_item,
    less_than,
    not_,
)

from risc_v_4th.domain.block_file import display_file
from tests.test_pins import pretend_pico
from tests.test_tft_text import A, BLACK, DRAW_ALL, G, SAY, SHOW_BYTES, WHITE
from tests.test_tft_text import display_from, drawn

PROJECT = Path(__file__).parent.parent
EXAMPLES = PROJECT / "examples"
NAMES = ("tft.fs", "screen-text.fs", "tft-text.fs", "cardkb.fs", "tft-computer.fs",
         "tft-editor.fs")
needs_qemu = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@cache
def made_file() -> str:
    return display_file({name: (EXAMPLES / name).read_text() for name in NAMES})


def test_the_example_is_up_to_date() -> None:
    output = PROJECT / "tests" / "output" / "tft-blocks.fs"
    output.parent.mkdir(exist_ok=True)
    output.write_text(made_file())
    published = EXAMPLES / "tft-blocks.fs"
    is_current = published.exists() and published.read_text() == made_file()
    assert is_current, "Copy tests/output/tft-blocks.fs to examples"


def test_lines_fit_in_a_block() -> None:
    lines = [line[2:] for line in made_file().splitlines() if line.startswith("| ")]
    # A word in the last of the 64 columns would join the next line.
    assert_that(max(map(len, lines)), less_than(64))


def answer_to(*lines: str, before: str = "") -> str:
    """Load the file, type some lines, and return the answer to the last one."""
    typed = "\n".join([before, made_file(), *lines, ""])
    screen = pretend_pico(has_blocks=True).run(typed)
    # A page or terminal stops loading at the first name that Forth does not know.
    assert_that(screen, not_(contains_string(" ?\n")))
    return screen.split(f"\n{lines[-1]} ")[-1]


@needs_qemu
def test_blocks_show_the_same_letters_as_the_files() -> None:
    line = f"{SAY}tft-text-start say draw-all"
    screen = answer_to(SHOW_BYTES, "10 load", DRAW_ALL, f"{line} depth .")
    display = display_from(screen)
    assert_that(display.character(0, 0), equal_to(drawn(A, WHITE, BLACK)))
    assert_that(display.character(1, 0), equal_to(drawn(G, WHITE, BLACK)))


@needs_qemu
def test_every_letter_has_the_same_shape_as_in_the_files() -> None:
    show = ": show 480 0 do shapes i + c@ . loop ;"
    files = "\n".join((EXAMPLES / name).read_text() for name in NAMES)
    drawings = pretend_pico().run(f"{files}\n{show}\nshow\n").split("\nshow ")[-1]
    assert_that(answer_to("10 load", show, "show"), equal_to(drawings))


@needs_qemu
def test_the_computer_has_a_keyboard_and_a_screen() -> None:
    # A keyboard that always gives an A, and nothing to draw on.
    keyboard = "hex : i2c-try-read 2drop 41 swap c! -1 ; decimal"
    ready = "1 i2c-enable ! 4 i2c-status ! screen-clear"
    count = "input-end @ look-after-tft-computer input-end @ swap - ."
    line = f"{count} screen-text c@ emit"
    # One key arrived, and the screen begins with the ok that came after clearing it.
    screen = answer_to("10 load", ready, line, before=f"{SHOW_BYTES}\n{keyboard}")
    assert_that(screen, equal_to("1 ook\n"))


@needs_qemu
def test_the_file_does_not_use_the_name_of_another_word() -> None:
    # The words in the blocks may need that word, and would get the wrong one.
    definition = r"^(?:: |variable |create |\d+ constant )(\S+)"
    names = re.findall(definition, made_file(), flags=re.M)
    assert_that(names, has_item("check-blocks"))
    lines = [f"' {name}" for name in names]
    screen = pretend_pico(has_blocks=True).run("\n".join([*lines, ""]))
    unknown = [f"{line} {line[2:]} ?" for line in lines]
    assert_that(screen.splitlines()[1:], equal_to(unknown))


@needs_qemu
def test_does_not_replace_a_block_that_is_in_use() -> None:
    mine = "65 12 block c! update flush"
    screen = answer_to("12 block c@ . 10 block c@ .", before=mine)
    assert_that(screen, equal_to("65 32 ok\n"))


@needs_qemu
def test_the_list_of_blocks_says_what_they_hold() -> None:
    screen = answer_to("10 12 index").splitlines()
    assert_that(screen[1].rstrip(), ends_with(": load this one"))
    assert_that(screen[2].rstrip(), ends_with(": tft.fs"))


@needs_qemu
def test_can_replace_its_own_blocks() -> None:
    screen = answer_to("10 load red .", before=made_file())
    assert_that(screen, ends_with("4 ok\n"))
