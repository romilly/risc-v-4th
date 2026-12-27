"""Checks the standard's Core words that core.fs defines."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.answers import answer_to, screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("( a comment)1234 .", "1234 ok"),
        (": pc1 ( a comment)1234 ; pc1 .", "1234 ok"),
        ("() 5 .", "() ?"),
        ("( ) 5 . ( 6 . ", "5 ok"),
    ],
)
def test_parentheses_hold_a_comment(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("here 5 allot here swap - .", "5 ok"),
        ("here 8 allot -8 allot here - .", "0 ok"),
        ("here 1 c, 2 c, 3 c, 4 c, @ 67305985 - .", "0 ok"),
        ("8 aligned . 9 aligned . 11 aligned .", "8 12 12 ok"),
        ("1 allot align here 3 and .", "0 ok"),
        # A new word is aligned, even if the last data was not. The Pico needs it.
        ("1 c, create x 2 c, create y 3 , : z y @ ; x 3 and . y 3 and . z .",
         "0 0 3 ok"),
        ("3 cells . 8 cell+ . 3 chars . 8 char+ .", "12 12 3 9 ok"),
        ("create x here ' x >body - .", "0 ok"),
    ],
)
def test_words_for_data_space(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("variable v 123 v ! v @ .", "123 ok"),
        ("variable v 5 v ! -7 v +! v @ .", "-2 ok"),
        ("123 constant x : equ constant ; x equ y y .", "123 ok"),
        # The top number is stored first.
        ("create p 2 cells allot 1 2 p 2! p @ . p cell+ @ . p 2@ . .", "2 1 2 1 ok"),
    ],
)
def test_words_that_store_numbers(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


SMALLEST = "-2147483648"
LARGEST = "2147483647"


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # The top item is printed first.
        ("1 2 3 2drop . depth .", "1 0 ok"),
        ("1 2 2dup . . . .", "2 1 2 1 ok"),
        ("1 2 3 4 2swap . . . .", "2 1 4 3 ok"),
        ("1 2 3 4 2over . . . . . .", "2 1 4 3 2 1 ok"),
        ("7 0 ?dup . .", "0 7 ok"),
        ("7 -1 ?dup . . .", "-1 -1 7 ok"),
    ],
)
def test_words_for_pairs_of_items(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("5 1+ . 5 1- .", "6 4 ok"),
        ("5 negate . -5 negate .", "-5 5 ok"),
        ("0 invert . 5 invert .", "-1 -6 ok"),
        ("5 abs . -5 abs . 0 abs .", "5 5 0 ok"),
        (f"{SMALLEST} abs u.", "2147483648 ok"),
        ("4000 2* . -1 2* .", "8000 -2 ok"),
        # The sign is kept, and the result is rounded down.
        ("4000 2/ . 1 2/ . -1 2/ . -7 2/ .", "2000 0 -1 -4 ok"),
        ("5 s>d . . -5 s>d . .", "0 5 -1 -5 ok"),
    ],
)
def test_words_that_change_one_number(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("1 0 > . 0 1 > . 1 1 > .", "-1 0 0 ok"),
        (f"{LARGEST} {SMALLEST} > . {SMALLEST} {LARGEST} > .", "-1 0 ok"),
        ("1 2 max . 2 1 max . -1 1 max . 1 1 max .", "2 2 1 1 ok"),
        ("1 2 min . 2 1 min . -1 1 min . 1 1 min .", "1 1 -1 1 ok"),
        (f"{LARGEST} {SMALLEST} max . {LARGEST} {SMALLEST} min .",
         f"{LARGEST} {SMALLEST} ok"),
    ],
)
def test_words_that_compare_two_numbers(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


# In these tests the quotient is printed first, and then the remainder.
@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # Rounding towards zero gives a remainder with the sign of the dividend.
        ("7 s>d 3 sm/rem . . -7 s>d 3 sm/rem . .", "2 1 -2 -1 ok"),
        ("7 s>d -3 sm/rem . . -7 s>d -3 sm/rem . .", "-2 1 2 -1 ok"),
        # Rounding down gives a remainder with the sign of the divisor.
        ("7 s>d 3 fm/mod . . -7 s>d 3 fm/mod . .", "2 1 -3 2 ok"),
        ("7 s>d -3 fm/mod . . -7 s>d -3 fm/mod . .", "-3 -2 2 -1 ok"),
        # They agree when nothing is left over.
        ("-6 s>d 3 sm/rem . . -6 s>d 3 fm/mod . .", "-2 0 -2 0 ok"),
        # The dividend can need both cells.
        ("-1 1 4 sm/rem . . -1 1 4 fm/mod . .", f"{LARGEST} 3 {LARGEST} 3 ok"),
        (f"{SMALLEST} dup m* {SMALLEST} sm/rem . .", f"{SMALLEST} 0 ok"),
        (f"{SMALLEST} dup m* {SMALLEST} fm/mod . .", f"{SMALLEST} 0 ok"),
        (f"{SMALLEST} {LARGEST} m* {LARGEST} sm/rem . .", f"{SMALLEST} 0 ok"),
        (f"{SMALLEST} {LARGEST} m* {LARGEST} fm/mod . .", f"{SMALLEST} 0 ok"),
        (f"{SMALLEST} s>d 1 sm/rem . . {SMALLEST} s>d 1 fm/mod . .",
         f"{SMALLEST} 0 {SMALLEST} 0 ok"),
    ],
)
def test_double_numbers_can_be_divided(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # The high half is printed first.
        ("3 3 m* . . -3 3 m* . . -3 -3 m* . .", "0 9 -1 -9 0 9 ok"),
        (f"0 {SMALLEST} m* . . 2 {SMALLEST} m* . .", "0 0 -1 0 ok"),
        (f"{SMALLEST} dup m* . .", "1073741824 0 ok"),
        (f"{LARGEST} dup m* . .", "1073741823 1 ok"),
    ],
)
def test_signed_product_can_need_two_cells(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # These all round towards zero.
        ("7 2 / . -7 2 / . 7 -2 / . -7 -2 / .", "3 -3 -3 3 ok"),
        ("7 2 mod . -7 2 mod . 7 -2 mod . -7 -2 mod .", "1 -1 1 -1 ok"),
        ("-7 2 /mod . .", "-3 -1 ok"),
        # The product is too large for one cell.
        ("1000000 1000000 1000003 */ .", "999997 ok"),
        ("-1000000 1000000 1000003 */mod . .", "-999997 -9 ok"),
    ],
)
def test_single_numbers_can_be_divided(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("<# 65 hold 66 hold 0 0 #> type", "BAok"),
        ("<# -1 sign 0 sign -1 sign 0 0 #> type", "--ok"),
        ("<# 1 0 # # #> type", "01ok"),
        ("<# 0 0 #s #> type", "0ok"),
        ("<# 1234567 0 #s #> type", "1234567ok"),
        # A number can take two cells, and be in any base. In base 2, this one
        # fills all of the space.
        ("<# -1 -1 #s #> type", "18446744073709551615ok"),
        ("2 base ! <# -1 -1 #s #> swap drop decimal .", "64 ok"),
        ("36 base ! <# zz 0 #s #> type", "ZZok"),
        # A price in pence, with some of the digits placed by hand.
        ("<# 1234 0 # # 46 hold #s #> type", "12.34ok"),
    ],
)
def test_numbers_can_be_formatted(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("16 base ! ff decimal .", "255 ok"),
        ("hex ff decimal .", "255 ok"),
        ("true . false .", "-1 0 ok"),
        ("1 . 3 spaces 2 . 0 spaces -1 spaces 3 .", "1    2 3 ok"),
        ("bl .", "32 ok"),
        ("char X . char HELLO .", "88 72 ok"),
        (": gc2 [char] HELLO ; gc2 .", "72 ok"),
    ],
)
def test_words_for_characters_and_bases(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ('41 parse a b) type', "a bok"),
        ('41 parse no end type', "ok"),
        # Unlike PARSE, WORD skips any delimiters that come first.
        ("bl word   HELLO count type", "HELLOok"),
        ('char " word GOODBYE" count type', "GOODBYEok"),
        ("bl word", "ok"),
        ("create t 3 c, 65 c, 66 c, 67 c, t count type", "ABCok"),
    ],
)
def test_text_can_be_taken_from_the_line(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (': gc4 s" XY" ; gc4 . drop gc4 type', "2 XYok"),
        # There is no space after the closing quote.
        (': gc5 s" A String"2drop ; gc5 depth .', "0 ok"),
        (': x s" abc" s" " s" defgh" type type type 7 ; x .', "defghabc7 ok"),
        (': pb1 ." You should see " ." this" ; pb1', "You should see thisok"),
        (': x if ." yes" else ." no" then ; 1 x 0 x', "yesnook"),
    ],
)
def test_definitions_can_hold_text(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("bl word dup find swap ' dup = . .", "-1 -1 ok"),
        ("bl word if find .", "1 ok"),
        ("bl word frob dup find . = .", "0 -1 ok"),
    ],
)
def test_find_looks_for_a_counted_string(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


# Five characters, abcde, to change.
LETTERS = "create t 97 c, 98 c, 99 c, 100 c, 101 c, "


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (LETTERS + "t t 3 + 2 move t 5 type", "abcabok"),
        # The two places can overlap, in either direction.
        (LETTERS + "t t 1+ 4 move t 5 type", "aabcdok"),
        (LETTERS + "t 1+ t 4 move t 5 type", "bcdeeok"),
        (LETTERS + "t t 1+ 0 move t 5 type depth .", "abcde0 ok"),
        (LETTERS + "t 1+ 3 char x fill t 5 type depth .", "axxxe0 ok"),
        (LETTERS + "t 0 char x fill t 5 type depth .", "abcde0 ok"),
    ],
)
def test_memory_can_be_copied_and_filled(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (": factorial dup 2 < if drop 1 exit then dup 1- recurse * ; 5 factorial .",
         "120 ok"),
        # This means the new word, and not an older one with the same name.
        (": x 9 ; : x dup if 1- recurse then ; 3 x .", "0 ok"),
    ],
)
def test_word_can_use_itself(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


def test_abort_quote_stops_if_a_flag_is_true() -> None:
    typed = ': check abort" too big" 7 . ;\n0 check\n5 1 check 8 .\ndepth .\n'
    expected = (
        ': check abort" too big" 7 . ; ok\n0 check 7 ok\n'
        "5 1 check 8 . too big\ndepth . 0 ok\n"
    )
    assert_that(screen_after(typed), equal_to(expected))


QUERY = ": query bl word count environment? . ; "


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        (QUERY + "query nonsense depth .", "0 0 ok"),
        # The kernel's other words are not answers.
        (QUERY + "query dup depth .", "0 0 ok"),
        (QUERY + "query floored .", "-1 0 ok"),
        (QUERY + "query MAX-N .", f"-1 {LARGEST} ok"),
        (QUERY + "query MAX-U u.", "-1 4294967295 ok"),
        # The high half is printed first.
        (QUERY + "query MAX-D . .", f"-1 {LARGEST} -1 ok"),
        (QUERY + "query /COUNTED-STRING .", "-1 255 ok"),
        # The answers are kept apart from the words that can be typed.
        ("max-n", "max-n ?"),
    ],
)
def test_environment_query_describes_this_forth(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("1 2 3 4 d+ . .", "6 4 ok"),
        ("-1 0 1 0 d+ . .", "1 0 ok"),  # the low cells carry into the high ones
        ("-5 s>d 3 s>d d+ . .", "-1 -2 ok"),
    ],
)
def test_double_numbers_can_be_added(line: str, answer: str) -> None:
    assert_that(answer_to(line), equal_to(answer))
