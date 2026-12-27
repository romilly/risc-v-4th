import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


# What a user sees: the line as it is typed, then Forth's answer.
@pytest.mark.parametrize(
    ("typed", "screen"),
    [
        ("", ""),
        ("\n", " ok\n"),
        ("1 2 + .\n", "1 2 + . 3 ok\n"),
        ("5 dup * .\n", "5 dup * . 25 ok\n"),
        # The stack lasts from one line to the next.
        ("1 2\n+ .\n", "1 2 ok\n+ . 3 ok\n"),
        ("65 emit\n", "65 emit Aok\n"),
        # An unknown word stops the line and empties the stack.
        ("7 frob 8 .\ndepth .\n", "7 frob 8 . frob ?\ndepth . 0 ok\n"),
        # So does taking too much from the stack.
        ("drop 8 .\ndepth .\n", "drop 8 . stack underflow\ndepth . 0 ok\n"),
        # A name that has been found is not looked for as a number.
        ("16 base ! ff .\n", "16 base ! ff . FF ok\n"),
        ("1 . bye 2 .\n", "1 . bye 2 . 1 "),
    ],
)
def test_typed_lines_are_interpreted(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))
