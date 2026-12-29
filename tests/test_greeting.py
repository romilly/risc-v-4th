"""Checks what Forth says when it starts."""

import shutil
import tomllib
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th import __version__
from risc_v_4th.adapters.qemu_runner import QemuRunner
from tests.answers import screen_after

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

PROJECT = Path(__file__).parent.parent / "pyproject.toml"


def test_forth_starts_with_its_name_and_version() -> None:
    version = tomllib.loads(PROJECT.read_text())["project"]["version"]
    assert_that(QemuRunner().run(""), equal_to(f"risc-v-4th {version}\n"))


def test_version_can_be_shown_at_any_time() -> None:
    greeting = QemuRunner().run("").strip()
    assert_that(screen_after(".version\n"), equal_to(f".version {greeting} ok\n"))


def test_python_package_has_the_same_version() -> None:
    version = tomllib.loads(PROJECT.read_text())["project"]["version"]
    assert_that(__version__, equal_to(version))


def test_greeting_is_not_repeated_after_a_mistake() -> None:
    assert_that(screen_after("frob\n1 .\n"), equal_to("frob frob ?\n1 . 1 ok\n"))
