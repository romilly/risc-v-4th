"""Checks the words that core.fs defines, which Forth compiles when it starts."""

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
        ("1 . \\ 2 .\n3 .\n", "1 . \\ 2 . 1 ok\n3 . 3 ok\n"),
        (": five \\ comment\n5 ; five .\n", ": five \\ comment \n5 ; five . 5 ok\n"),
    ],
)
def test_backslash_ignores_the_rest_of_the_line(typed: str, screen: str) -> None:
    assert_that(QemuRunner().run(typed), equal_to(screen))
