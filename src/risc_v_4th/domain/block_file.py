"""Turns files of Forth into one file that keeps their words in blocks on the board.

A block has 16 lines of 64 characters. The comments stay in the files, because blocks
are small, and the letters become numbers instead of drawings.
"""

import re
import textwrap
from collections.abc import Iterable, Iterator, Mapping

LINES = 16
WIDTH = 63  # a word in the last column would join the next line
SMALLEST_CHARACTER = 32
CHARACTERS = 96
COLUMNS = 5  # of pixels in a letter, with one byte for each

LOADER = """\
\\ Keep the words for the 3.5 inch display in blocks, so that a board can use the display
\\ whenever the power comes on. It needs version 0.2.21 of Forth, or later.
\\
\\ Load this once. To use other blocks, change the 10 first. Then type 10 LOAD TFT-ON. Or
\\ make these the first two lines of block 1:
\\   \\ start-up: use the display
\\   10 load tft-on
\\ If you have a CardKB keyboard too, use TFT-COMPUTER instead of TFT-ON.
\\
\\ The words come from {names}.
\\ Those files explain them. Do not change this file: block_file.py makes it.
decimal
10 constant first-block
{count} constant block-count

\\ Do not replace a block that is used for something else. These all begin with \\ TFT, so
\\ compare the first 4 characters.
create our-mark  char \\ c,  bl c,  char t c,  char f c,
variable may-write  0 may-write !
: ours? ( block -- flag ) dup is-empty? swap block @ our-mark @ =  or ;
: check-blocks ( -- )
  first-block block-count + first-block do
    i ours? 0= if ." Block " i . -1 abort" is in use. Nothing was changed." then
  loop  -1 may-write ! ;

variable next-block  first-block next-block !
variable next-line                  \\ where it goes in memory
: new-block ( -- )
  may-write @ if
    next-block @ buffer dup 1024 bl fill next-line !  update  1 next-block +!
  then ;
: | ( "text" -- )
  10 parse  may-write @ if next-line @ swap move  64 next-line +! else 2drop then ;
: finish ( -- )
  may-write @ if
    flush  ." The words are in blocks " first-block .  ." to " next-block @ 1- .
  then ;

check-blocks
"""


def display_file(sources: Mapping[str, str]) -> str:
    """Return a file that writes the words of some files to blocks.

    The sources are the text of each file, by name. Each file starts a new block.
    """
    blocks = [("load this one", index_block())] + [
        (name, block)
        for name, source in sources.items()
        for block in fill_blocks(split_statements(without_drawings(source)))
    ]
    count = len(blocks)
    pieces = [LOADER.format(count=count, names=", ".join(sources))]
    for number, (name, block) in enumerate(blocks, start=1):
        title = f"\\ tft {number} of {count}: {name}"
        lines = [title, *(line.replace("LAST", str(count - 1)) for line in block)]
        pieces.append("\n".join(["new-block", *(f"| {line}" for line in lines), ""]))
    return "\n".join([*pieces, "finish\n"])


def index_block() -> list[str]:
    return [
        "\\ Words for the 3.5 inch display. Load this block, then type",
        "\\ TFT-ON, or TFT-COMPUTER if there is a CardKB keyboard too.",
        "\\ The titles of the other blocks say which files they are from.",
        "\\ Those are in the examples of risc-v-4th, with explanations.",
        "decimal",
        "blk @ 1+  blk @ LAST +  thru",
    ]


def split_statements(source: str) -> Iterator[list[str]]:
    """Give the lines of each definition together, and other lines one at a time."""
    statement: list[str] = []
    for line in source.splitlines():
        code = re.sub(r"(^|\s+)\\ .*|^\\$", "", line).rstrip()
        if not code:
            continue
        statement += wrap(code)
        words = " ".join(statement).split()
        if ":" not in words or ";" in words:
            yield statement
            statement = []


def wrap(code: str) -> list[str]:
    indent = code[: len(code) - len(code.lstrip())]
    return textwrap.wrap(
        code, WIDTH, subsequent_indent=indent + "  ", break_long_words=False,
        break_on_hyphens=False,
    )


def fill_blocks(statements: Iterable[list[str]]) -> list[list[str]]:
    """Put as many statements in each block as will fit after its title."""
    blocks: list[list[str]] = [[]]
    for statement in statements:
        if len(blocks[-1]) + len(statement) > LINES - 1:
            blocks.append([])
        blocks[-1] += statement
    return blocks


def without_drawings(source: str) -> str:
    """Replace the drawings of letters, and the words that read them, with numbers."""
    if "\ncreate shapes " not in source:
        return source
    before, rest = source.split("\ncreate shapes ", 1)
    shape_word = re.search(r"^: shape .*;$", rest, flags=re.M)
    assert shape_word
    after = rest[rest.rindex("\n|") + 1 :].partition("\n")[2]
    numbers = shape_table(read_drawings(rest))
    return "\n".join(
        [before, "create shapes", "hex", *numbers, "decimal", shape_word[0], after]
    )


def read_drawings(source: str) -> bytes:
    """Return 5 bytes for each letter. The lowest bit is the pixel at the top."""
    shapes = bytearray(CHARACTERS * COLUMNS)
    first = row = 0
    for line in source.splitlines():
        if found := re.fullmatch(r"(\d+) letters", line):
            first, row = int(found[1]) - SMALLEST_CHARACTER, 0
        elif line.startswith("|"):
            for place, pixel in enumerate(line[2:]):
                if pixel == "#":
                    letter, column = divmod(place, COLUMNS + 1)
                    shapes[(first + letter) * COLUMNS + column] |= 1 << row
            row += 1
    return bytes(shapes)


def shape_table(shapes: bytes) -> list[str]:
    """Return lines with 5 cells of 4 bytes in each."""
    cells = [
        f"{int.from_bytes(shapes[place : place + 4], 'little'):08x} ,"
        for place in range(0, len(shapes), 4)
    ]
    return [" ".join(cells[place : place + 5]) for place in range(0, len(cells), 5)]
