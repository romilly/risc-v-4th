import shutil

import pytest
from hamcrest import assert_that, equal_to

from tests.stack import stack_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

NAMES = {
    "exit": "EXIT",
    "execute": "EXECUTE",
    "branch": "BRANCH",
    "zero_branch": "0BRANCH",
    "literal": "LIT",
    "emit": "EMIT",
    "key": "KEY",
    "bye": "BYE",
    "dup": "DUP",
    "drop": "DROP",
    "swap": "SWAP",
    "over": "OVER",
    "rot": "ROT",
    "to_r": ">R",
    "r_from": "R>",
    "r_fetch": "R@",
    "plus": "+",
    "minus": "-",
    "times": "*",
    "left_shift": "LSHIFT",
    "right_shift": "RSHIFT",
    "um_times": "UM*",
    "um_divide": "UM/MOD",
    "bit_and": "AND",
    "bit_or": "OR",
    "bit_xor": "XOR",
    "equals": "=",
    "less_than": "<",
    "u_less_than": "U<",
    "zero_equals": "0=",
    "zero_less_than": "0<",
    "fetch": "@",
    "store": "!",
    "c_fetch": "C@",
    "c_store": "C!",
    "search_wordlist": "SEARCH-WORDLIST",
}

# A vocabulary with an ordinary word, an immediate one and a redefined one.
TEST_WORDS = """
        header  "plain", link=0
plain:  .word   enter, exit
        header  "["
bracket:
        .word   enter, exit
        header  "NOW", IMMEDIATE
now:    .word   enter, exit
        header  "TWICE"
older:  .word   enter, exit
        header  "TWICE"
newer:  .word   enter, exit
test_words:
        .word   9b
no_words:
        .word   0
"""


def search(name: str, vocabulary: str, then: str = "") -> list[int]:
    """Look for a name in one vocabulary, then run some more words."""
    words = f"'name {len(name)} '{vocabulary} search_wordlist {then}"
    return stack_after(words, f'{TEST_WORDS}\nname: .ascii "{name}"\n')


@pytest.mark.parametrize(("label", "name"), NAMES.items())
def test_kernel_word_is_found_by_name(label: str, name: str) -> None:
    # Leave a flag that says whether it is the right word, then the result.
    found = search(name, "forth_words", f"swap '{label} equals swap")
    assert_that(found, equal_to([-1, -1]))


@pytest.mark.parametrize("name", ["DUPLICATE", "DU", "DUQ", ""])
def test_unknown_name_is_not_found(name: str) -> None:
    assert_that(search(name, "forth_words"), equal_to([0]))


def test_nothing_is_found_in_an_empty_vocabulary() -> None:
    assert_that(search("DUP", "no_words"), equal_to([0]))


@pytest.mark.parametrize("name", ["plain", "PLAIN", "pLaIn"])
def test_case_is_ignored(name: str) -> None:
    found = search(name, "test_words", "swap 'plain equals swap")
    assert_that(found, equal_to([-1, -1]))


def test_only_letters_have_case() -> None:
    # These differ from [ and @ by the same amount as a letter from its capital.
    assert_that(search("{", "test_words"), equal_to([0]))
    assert_that(search("`", "forth_words"), equal_to([0]))


def test_immediate_word_is_marked() -> None:
    found = search("NOW", "test_words", "swap 'now equals swap")
    assert_that(found, equal_to([-1, 1]))


def test_newest_definition_is_found() -> None:
    found = search("TWICE", "test_words", "swap 'newer equals swap")
    assert_that(found, equal_to([-1, -1]))
