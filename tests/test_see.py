"""Checks SEE, which shows how a word is made."""

import re
import shutil

import pytest
from hamcrest import assert_that, contains_string, empty, equal_to

from tests.answers import answer_to, screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


def see(definition: str, name: str) -> tuple[str, dict[str, str]]:
    """Return what SEE shows: the first line, then what is at each address."""
    screen = screen_after(f"{definition}\nsee {name}\n")
    shown = screen.split(f"\nsee {name} \n")[1].removesuffix("ok\n")
    first, *lines = shown.splitlines()
    return first.strip(), {line[:8]: line[9:].strip() for line in lines}


def test_definition_is_shown_as_a_list_of_words() -> None:
    first, items = see(": square dup * ;", "square")
    assert_that(first, equal_to(": square"))
    assert_that(list(items.values()), equal_to(["DUP", "*", "EXIT"]))


def test_numbers_are_shown_with_the_word_that_pushes_them() -> None:
    _, items = see(": less 1000 - -5 ;", "less")
    assert_that(list(items.values()), equal_to(["LIT 1000", "-", "LIT -5", "EXIT"]))


def test_branches_show_where_they_go() -> None:
    _, items = see(": sign 0< if -1 exit then 1 ;", "sign")
    shown = list(items.values())
    target = shown[1].removeprefix("0BRANCH ")
    assert_that(shown[2:], equal_to(["LIT -1", "EXIT", "LIT 1", "EXIT"]))
    assert_that(items[target], equal_to("LIT 1"))


def test_loops_show_where_they_begin_and_end() -> None:
    _, items = see(": count-up 3 0 do i . loop ;", "count-up")
    shown = list(items.values())
    after = shown[2].removeprefix("(DO) ")
    start = shown[6].removeprefix("(+LOOP) ")
    assert_that(shown[3:6], equal_to(["I", ".", "LIT 1"]))
    assert_that((items[start], items[after]), equal_to(("I", "EXIT")))


def test_text_is_shown() -> None:
    _, items = see(': greet ." Hello, world!" cr ;', "greet")
    assert_that(
        list(items.values()), equal_to(['s" Hello, world!"', "TYPE", "CR", "EXIT"])
    )


def test_immediate_word_is_marked() -> None:
    first, _ = see(": now 1 ; immediate", "now")
    assert_that(first, equal_to(": now immediate"))


def test_word_without_a_name_is_shown_as_an_address() -> None:
    # The word is in a vocabulary that is not being searched.
    hidden = "vocabulary mine also mine definitions : one 1 ; "
    _, items = see(hidden + "forth definitions also mine : two one ; only", "two")
    assert_that(re.fullmatch("[0-9A-F]{8}", list(items.values())[0]) is not None)


def test_created_word_shows_where_its_data_is() -> None:
    screen = screen_after("variable cell\ncell 8 show-digits\nsee cell\n").splitlines()
    address = screen[1].split()[-2]
    assert_that(screen[3], equal_to(f"create cell data at {address} ok"))


def test_action_after_does_is_shown() -> None:
    first, items = see("5 constant five", "five")
    assert_that(first, contains_string("create five data at "))
    assert_that(list(items.values()), equal_to(["@", "EXIT"]))


GCD = """code gcd a0 0 psp lw, psp psp 4 addi,
label again tos to done beqz, t2 a0 tos remu, a0 tos mv, tos t2 mv, to again j,
label done tos a0 mv, end-code"""


def test_machine_code_is_shown_to_its_end() -> None:
    # The jump back to AGAIN is not the end, because a branch goes past it.
    first, items = see(GCD, "gcd")
    assert_that(first, equal_to("code gcd"))
    assert_that(len(items), equal_to(9))
    assert_that(list(items.values())[:2], equal_to(["00012503", "00410113"]))


def test_unknown_name_is_reported() -> None:
    assert_that(answer_to("see frob"), equal_to("frob ?"))


def test_base_and_stack_are_not_changed() -> None:
    screen = screen_after("7 see abs\n10 . . depth .\n").splitlines()
    assert_that(screen[-1], equal_to("10 . . depth . 10 7 0 ok"))


def test_every_word_can_be_shown() -> None:
    names = answer_to("words").removesuffix("ok").split()
    screen = screen_after("".join(f"see {name}\n" for name in names))
    parts = re.split(r"^see (\S+) $", screen, flags=re.M)[1:]
    shown = dict(zip(parts[::2], parts[1::2], strict=True))
    assert_that(set(names) - set(shown), empty())
    # A definition ends with EXIT, and machine code with a jump: j or jr.
    ends = {
        ":": r"EXIT",
        "code": r"[0-9A-F]{5}(06F|067)",
        "create": r"(EXIT|data at [0-9A-F]{8})",
    }
    wrong = [
        name
        for name, text in shown.items()
        if not re.search(ends[text.split()[0]] + r" ok\n$", text)
        or text.count("\n") > 120
    ]
    assert_that(wrong, empty())
