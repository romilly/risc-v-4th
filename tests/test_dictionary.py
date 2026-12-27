import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner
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
    "start_loop": "(DO)",
    "add_to_loop": "(+LOOP)",
    "leave": "LEAVE",
    "unloop": "UNLOOP",
    "loop_index": "I",
    "outer_loop_index": "J",
    "plus": "+",
    "minus": "-",
    "times": "*",
    "left_shift": "LSHIFT",
    "right_shift": "RSHIFT",
    "two_slash": "2/",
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
    "find_in_order": "FIND-IN-ORDER",
    "get_order": "GET-ORDER",
    "set_order": "SET-ORDER",
    "type": "TYPE",
    "carriage_return": "CR",
    "space": "SPACE",
    "accept": "ACCEPT",
    "source": "SOURCE",
    "to_in": ">IN",
    "parse_name": "PARSE-NAME",
    "depth": "DEPTH",
    "base": "BASE",
    "to_number": ">NUMBER",
    "number": "NUMBER?",
    "u_dot": "U.",
    "dot": ".",
    "here": "HERE",
    "comma": ",",
    "allot": "ALLOT",
    "create": "CREATE",
    "make_header": "MAKE-HEADER",
    "reveal": "REVEAL",
    "newest": "NEWEST",
    "next_address": "NEXT",
    "synchronise": "FENCE.I",
    "get_current": "GET-CURRENT",
    "set_current": "SET-CURRENT",
    "does": "DOES>",
    "colon": ":",
    "right_bracket": "]",
    "immediate": "IMMEDIATE",
    "tick": "'",
    "state": "STATE",
    "interpret": "INTERPRET",
    "evaluate": "EVALUATE",
    "refill": "REFILL",
    "core_text": "CORE-SOURCE",
    "quit": "QUIT",
    "abort": "ABORT",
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


@pytest.mark.parametrize(
    ("label", "name"),
    [
        ("semicolon", ";"),
        ("left_bracket", "["),
        ("postpone", "POSTPONE"),
        ("recurse", "RECURSE"),
    ],
)
def test_kernel_word_is_immediate(label: str, name: str) -> None:
    found = search(name, "forth_words", f"swap '{label} equals swap")
    assert_that(found, equal_to([-1, 1]))


def test_newest_definition_is_found() -> None:
    found = search("TWICE", "test_words", "swap 'newer equals swap")
    assert_that(found, equal_to([-1, -1]))


# A vocabulary with a word of its own, and one that the kernel has too.
MORE_WORDS = """
        header  "DUP", link=0
my_dup: .word   enter, exit
        header  "MINE"
mine:   .word   enter, exit
my_words:
        .word   9b
"""


@pytest.mark.parametrize(
    ("order", "name", "label"),
    [
        ("'my_words 'forth_words 2", "DUP", "dup"),
        ("'forth_words 'my_words 2", "DUP", "my_dup"),
        ("'forth_words 'my_words 2", "SWAP", "swap"),
        ("'my_words 'forth_words 2", "MINE", "mine"),
    ],
)
def test_vocabularies_are_searched_in_order(order: str, name: str, label: str) -> None:
    # The last vocabulary to be put on the stack is searched first.
    find = f"{order} set_order 'name {len(name)} find_in_order"
    definitions = f'{MORE_WORDS}\nname: .ascii "{name}"\n'
    found = stack_after(f"{find} swap '{label} equals swap", definitions)
    assert_that(found, equal_to([-1, -1]))


@pytest.mark.parametrize("order", ["'forth_words 1", "0"])
def test_word_outside_the_search_order_is_not_found(order: str) -> None:
    words = f"7 {order} set_order 'name 4 find_in_order"
    definitions = f'{MORE_WORDS}\nname: .ascii "MINE"\n'
    assert_that(stack_after(words, definitions), equal_to([7, 0]))


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("7 11 22 33 3 set_order get_order", [7, 11, 22, 33, 3]),
        ("7 0 set_order get_order", [7, 0]),
        # At first, and after -1 SET-ORDER, only the kernel's words are searched.
        ("7 get_order swap 'forth_words equals swap", [7, -1, 1]),
        ("7 11 22 2 set_order -1 set_order get_order swap 'forth_words equals swap",
         [7, -1, 1]),
        # The standard asks for room for eight.
        ("1 2 3 4 5 6 7 8 8 set_order get_order", [1, 2, 3, 4, 5, 6, 7, 8, 8]),
    ],
)
def test_search_order_can_be_read_and_changed(words: str, expected: list[int]) -> None:
    assert_that(stack_after(words), equal_to(expected))


def test_new_words_go_into_the_current_vocabulary() -> None:
    typed = (
        "variable mine 0 mine !\nget-current mine set-current\n"
        ": secret 5 ;\nset-current\nsecret\n"
        "bl word secret count mine search-wordlist . execute .\n"
    )
    last_two_lines = QemuRunner().run(typed).splitlines()[-2:]
    assert_that(
        last_two_lines,
        equal_to([
            "secret secret ?",
            "bl word secret count mine search-wordlist . execute . -1 5 ok",
        ]),
    )
