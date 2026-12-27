"""Runs the standard's own tests of the Core words, by typing them at Forth."""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, empty, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

SUITE = Path(__file__).parent / "data" / "forth2012"
REPORT = "decimal cr #errors @ .\n"


def run_core_tests(before: str = "") -> list[str]:
    """Return what Forth shows. The last line has the number of errors."""
    tests = [(SUITE / name).read_text() for name in ("tester.fr", "core.fr")]
    return QemuRunner().run("".join([before, *tests, REPORT])).splitlines()


def test_core_words_pass_the_standard_tests() -> None:
    screen = run_core_tests()
    # A line with an unknown word is abandoned, so its tests would not be counted.
    assert_that([line for line in screen if line.endswith(" ?")], empty())
    assert_that(screen[-1], equal_to("0 ok"))


def test_standard_tests_notice_a_mistake() -> None:
    screen = run_core_tests(before=": max drop ;\n")
    assert_that(screen[-1] != "0 ok")
