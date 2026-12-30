"""Checks that block 1 can be loaded when the power comes on.

QEMU starts with empty blocks, so these kernels put some text in block 1 first.
"""

import shutil
from functools import cache

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th import __version__
from risc_v_4th.adapters.board import QEMU
from risc_v_4th.adapters.metacompiler import core_text, metacompile
from risc_v_4th.adapters.qemu_runner import QemuImageRunner, QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

GREETING = f"risc-v-4th {__version__}\n"
FROM_MEMORY = ": kept-in-flash? ( -- flag ) 0 ;\n"
FROM_FLASH = ": kept-in-flash? ( -- flag ) -1 ;\n"


@cache
def kernel_with(first: str, second: str, start: str = FROM_FLASH) -> QemuImageRunner:
    """Build a kernel that has two lines in block 1 when it starts."""
    text = core_text(QEMU)
    assert FROM_MEMORY in text
    fill = (
        f': fill-block s" {first}" stored-blocks swap move'
        f' s" {second}" stored-blocks 64 + swap move ; fill-block\n'
    )
    changed = text.replace(FROM_MEMORY, start + fill)
    return QemuImageRunner(metacompile(QEMU, QemuRunner(), changed))


@pytest.mark.parametrize("mark", [r"\ start-up", r"\ START-UP: a clock"])
def test_loads_block_1_if_it_is_marked(mark: str) -> None:
    screen = kernel_with(mark, "6 7 * .").run("")
    assert_that(screen, equal_to(f"{GREETING}1 load 42 ok\n"))


@pytest.mark.parametrize(
    "first", [r"\ My first block", r"\ start the motor", r" \ start-up", ""]
)
def test_leaves_other_blocks_alone(first: str) -> None:
    assert_that(kernel_with(first, "6 7 * .").run(""), equal_to(GREETING))


def test_a_mistake_in_the_block_leads_to_the_prompt() -> None:
    screen = kernel_with(r"\ start-up", "frob").run("1 .\n")
    assert_that(screen, equal_to(f"{GREETING}1 load frob ?\n1 . 1 ok\n"))


def test_forth_that_is_only_in_memory_does_not_load_it() -> None:
    kernel = kernel_with(r"\ start-up", "6 7 * .", FROM_MEMORY)
    assert_that(kernel.run(""), equal_to(GREETING))
