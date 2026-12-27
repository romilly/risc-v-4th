"""Checks the words that add to the dictionary, by typing at Forth."""

import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        ("here 7 , here swap - .\n", "here 7 , here swap - . 4 ok\n"),
        ("here 7 , 8 , dup @ .\n4 + @ .\n",
         "here 7 , 8 , dup @ . 7 ok\n4 + @ . 8 ok\n"),
    ],
)
def test_comma_adds_a_cell_to_the_dictionary(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        # The new word gives the address of whatever is added next.
        ("create x here x - .\n", "create x here x - . 0 ok\n"),
        ("create x 7 , 8 ,\nx @ . x 4 + @ .\n",
         "create x 7 , 8 , ok\nx @ . x 4 + @ . 7 8 ok\n"),
        # Data is aligned, whatever the length of the name. The Pico needs this,
        # but QEMU does not.
        ("create abc create abcd\nabc 3 and . abcd 3 and .\n",
         "create abc create abcd ok\nabc 3 and . abcd 3 and . 0 0 ok\n"),
        # The kernel's words can still be found, and can be redefined.
        ("create dup 9 , 3 dup @ + .\n", "create dup 9 , 3 dup @ + . 12 ok\n"),
        # The name is kept, although the line that it was in is not.
        ("create first 1 ,\n2 2 2 2 2 2 2 2\nFIRST @ .\n",
         "create first 1 , ok\n2 2 2 2 2 2 2 2 ok\nFIRST @ . 1 ok\n"),
    ],
)
def test_create_makes_a_word_for_some_data(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        (": square dup * ; 5 square .\n", ": square dup * ; 5 square . 25 ok\n"),
        (": ten 10 ; ten ten + .\n", ": ten 10 ; ten ten + . 20 ok\n"),
        (": sq dup * ; : fourth sq sq ; 3 fourth .\n",
         ": sq dup * ; : fourth sq sq ; 3 fourth . 81 ok\n"),
        # A definition can use an older word with the same name.
        (": gdx 123 ; : gdx gdx 234 ; gdx . .\n",
         ": gdx 123 ; : gdx gdx 234 ; gdx . . 234 123 ok\n"),
        # Forth does not say ok until the definition is finished.
        (": square\ndup *\n; 5 square .\n",
         ": square \ndup * \n; 5 square . 25 ok\n"),
    ],
)
def test_colon_defines_a_word(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        # Forth goes back to running what is typed.
        (": bad frob\n1 2 + .\n", ": bad frob frob ?\n1 2 + . 3 ok\n"),
        # The unfinished word cannot be found, but the older words can.
        (": bad 1 frob\nbad\n", ": bad 1 frob frob ?\nbad bad ?\n"),
        (": dup frob\n4 dup + .\n", ": dup frob frob ?\n4 dup + . 8 ok\n"),
    ],
)
def test_mistake_abandons_the_definition(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


def test_brackets_run_words_inside_a_definition() -> None:
    typed = ": five [ 1 2 + . ] 5 ; five .\n"
    expected = ": five [ 1 2 + . ] 5 ; five . 3 5 ok\n"
    assert_that(QemuRunner().run(typed), equal_to(expected))


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        # An immediate word runs while another word is being compiled.
        (": now 7 . ; immediate\n: x now 5 ; x .\n",
         ": now 7 . ; immediate ok\n: x now 5 ; x . 7 5 ok\n"),
        # This also works for a word made by CREATE.
        ("create y 9 , immediate\n: x [ y @ . ] y [ @ . ] ;\n",
         "create y 9 , immediate ok\n: x [ y @ . ] y [ @ . ] ; 9 9 ok\n"),
        # Only the newest word is changed.
        (": a 1 ; : b 2 ; immediate\n: c a ; c .\n",
         ": a 1 ; : b 2 ; immediate ok\n: c a ; c . 1 ok\n"),
    ],
)
def test_immediate_word_runs_while_compiling(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        ("3 ' dup execute + .\n", "3 ' dup execute + . 6 ok\n"),
        # Inside a definition, it takes the name when the definition runs.
        (": seven 7 ; : run ' execute ; run seven .\n",
         ": seven 7 ; : run ' execute ; run seven . 7 ok\n"),
        ("' frob 1 .\n", "' frob 1 . frob ?\n"),
    ],
)
def test_tick_finds_a_word(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))


@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        # An ordinary word is compiled later, when the new word runs.
        (": double, postpone dup postpone + ; immediate\n: x 4 double, ; x .\n",
         ": double, postpone dup postpone + ; immediate ok\n"
         ": x 4 double, ; x . 8 ok\n"),
        # An immediate word is run later, instead of now.
        (": end postpone ; ; immediate\n: x 5 end x .\n",
         ": end postpone ; ; immediate ok\n: x 5 end x . 5 ok\n"),
        (": x postpone frob\n1 .\n", ": x postpone frob frob ?\n1 . 1 ok\n"),
    ],
)
def test_postpone_delays_a_word(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))
