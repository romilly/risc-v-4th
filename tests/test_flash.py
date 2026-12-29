"""Checks how the Pico keeps blocks in flash, with some memory in place of the flash.

Only a board can show that the chip's own functions really write to flash.
"""

import shutil
from functools import cache

import pytest
from hamcrest import assert_that, ends_with, equal_to

from risc_v_4th.adapters.board import QEMU
from risc_v_4th.adapters.metacompiler import FORTH_SOURCE, core_text, metacompile
from risc_v_4th.adapters.qemu_runner import QemuImageRunner, QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

# Flash that has been erased is full of 1s, and writing can only change them to 0s.
# This has room for blocks 1 to 4. FAIL-AFTER counts the writes before the power fails.
PRETEND_FLASH = """
hex
create flash 4000 allot  flash 4000 ff fill
variable fail-after  100 fail-after !
variable erased
: flash-place ( address -- address ) 10200000 - flash + ;
: flash-erase ( address length -- )
  dup erased +!  2dup or fff and abort" bad erase"  swap flash-place swap ff fill ;
: flash-write ( from address length -- )
  2dup or ff and abort" bad write"
  0 do
    fail-after @ 0= abort" the power failed"
    i ff and ff = if -1 fail-after +! then
    over i + c@ over i + flash-place dup c@ rot and swap c!
  loop 2drop ;
: flash-read ( address to length -- ) >r swap flash-place swap r> move ;
decimal
"""


@cache
def pretend_flash() -> QemuImageRunner:
    text = core_text(QEMU)
    memory = (FORTH_SOURCE / "storage_qemu.fs").read_text()
    storage = (FORTH_SOURCE / "storage_pico.fs").read_text()
    assert memory in text
    changed = text.replace(memory, PRETEND_FLASH + storage)
    return QemuImageRunner(metacompile(QEMU, QemuRunner(), changed))


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # A block that was never written is full of spaces.
        ("1 block c@ . 1 block 1023 + c@ .", "32 32 ok"),
        ("65 1 block c! update flush 1 block c@ . 1 block 1+ c@ .", "65 32 ok"),
        # It can be written again, and its neighbours do not change.
        ("66 2 block c! update 65 1 block c! update 67 1 block c! update flush "
         "1 block c@ . 2 block c@ . 3 block c@ .", "67 66 32 ok"),
        # Reading does not wear the flash out.
        ("1 block drop 2 block drop flush erased @ .", "0 ok"),
        ("last-block .", "511 ok"),
        # A block can hold anything, even if it looks like flash that was erased.
        ("1 block 1024 255 fill update flush 1 block @ .", "-1 ok"),
    ],
)
def test_keeps_blocks_in_flash(line: str, expected: str) -> None:
    screen = pretend_flash().run(f"{line}\n").splitlines()[-1]
    assert_that(screen.removeprefix(f"{line} "), equal_to(expected))


def test_block_is_empty_if_the_power_failed_while_it_was_written() -> None:
    lines = "65 1 block c! update 2 fail-after ! flush\nempty-buffers 1 block c@ .\n"
    screen = pretend_flash().run(lines).splitlines()
    assert_that(screen[-1], ends_with(" . 32 ok"))


def test_calls_a_function_as_the_chip_expects() -> None:
    # This function gives 1000a + 100b + 10c + d, and spoils registers that it may use.
    rom = (FORTH_SOURCE / "rom_pico.fs").read_text().split("\\ ---")[0]
    function = """
decimal
create sum
also assembler
t1 10 li, a0 a0 t1 mul, a0 a0 a1 add, a0 a0 t1 mul, a0 a0 a2 add,
a0 a0 t1 mul, a0 a0 a3 add, t0 0 li, t1 0 li, a1 0 li, ra jr,
previous
"""
    line = "9 1 2 3 4 sum rom-call . . depth ."
    screen = QemuRunner().run(f"{rom}{function}{line}\n").splitlines()[-1]
    assert_that(screen.removeprefix(f"{line} "), equal_to("1234 9 0 ok"))
