"""Checks reading and writing several bytes by I2C, with a pretend EEPROM.

I2C-COMMAND is the only word that gives the chip something to do. Here it goes to a
small program that does what the chip and an EEPROM would do. BUSY makes the EEPROM
refuse to answer a few times after it stores something, as a real one does.
"""

import re
import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, equal_to, not_

from risc_v_4th.adapters.metacompiler import FORTH_SOURCE
from tests.test_pins import pretend_pico

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

EXAMPLES = Path(__file__).parent.parent / "examples"
REAL_COMMAND = re.compile(r"^: i2c-command .*;$", flags=re.M)

PRETEND_EEPROM = """
variable address-size  variable received-bytes  variable place  variable busy
variable stored  variable writable  -1 writable !
variable refusal  1 refusal !  variable refused
create contents 100 allot
: fill-contents 100 0 do i 3 * contents i + c! loop ; fill-contents
: here-now ( -- address ) place @ ff and contents + ;
: take-byte ( byte -- )
  received-bytes @ address-size @ < if
    place @ 100 * + ffff and place !
  else writable @ if here-now c! 1 place +! 1 stored +! else drop then then
  1 received-bytes +! ;
: give-byte ( -- ) here-now c@ i2c-data ! 1 place +! ;
: end-talk ( -- ) 0 received-bytes ! stored @ if 3 busy ! 0 stored ! then ;
: i2c-command ( command -- )
  busy @ if 200 and if -1 busy +! 1 refused +!
    refusal @ i2c-reason ! 240 i2c-events ! then exit then
  dup 200 and if 204 else 4 then i2c-events !
  dup 100 and if give-byte else dup ff and take-byte then
  200 and if end-talk then ;
"""


def answer(line: str, address_size: int = 2, before: str = "") -> str:
    """Load the I2C words again, with a pretend EEPROM, then type a line."""
    i2c = re.sub(
        r"^[0-9a-f]{8} constant (\S+)",
        r"create \1 4000 allot \1 4000 0 fill",
        (FORTH_SOURCE / "i2c_pico.fs").read_text(),
        flags=re.M,
    )
    assert_that(len(REAL_COMMAND.findall(i2c)), equal_to(1))
    pretend = REAL_COMMAND.sub(lambda _: PRETEND_EEPROM, i2c)
    eeprom = (EXAMPLES / "eeprom.fs").read_text()
    setup = f"hex {address_size} address-size ! 2 i2c-status ! {before}"
    screen = pretend_pico().run(f"{pretend}\n{eeprom}\n{setup}\n{line}\n")
    assert_that(screen, not_(contains_string(" ?")))
    return screen.splitlines()[-1].removeprefix(f"{line} ")


def test_reads_and_writes_several_bytes() -> None:
    line = (
        "here 0 c, 10 c, 2 50 i2c-write here 3 50 i2c-read "
        "here c@ . here 1+ c@ . here 1+ 1+ c@ . depth ."
    )
    assert_that(answer(line), equal_to("30 33 36 0 ok"))


@pytest.mark.parametrize("words", ["here 1 50 i2c-read", "here 1 50 i2c-write"])
def test_says_if_no_device_answered(words: str) -> None:
    assert_that(answer(words, before="9 busy !"), equal_to("no device answered"))


def test_sends_again_if_a_device_missed_its_address() -> None:
    line = (
        "2 busy ! here 0 c, 10 c, 2 50 i2c-write  1 busy ! here 3 50 i2c-read "
        "here c@ . here 1+ c@ . depth ."
    )
    assert_that(answer(line), equal_to("30 33 0 ok"))


def test_does_not_repeat_a_message_that_was_partly_received() -> None:
    # 8 is the reason when the device refuses a byte after its address.
    line = "here 1 50 i2c-write"
    before = "9 busy ! 8 refusal !"
    assert_that(answer(line, before=before), equal_to("no device answered"))
    count = f"9 busy ! 8 refusal !\n{line}\n"
    assert_that(answer("refused @ .", before=count), equal_to("1 ok"))


def test_tries_again_with_registers_too() -> None:
    # A device with registers is like a small EEPROM.
    line = "1 busy ! 77 5 50 i2c! 0 busy ! 0 stored ! 1 busy ! 5 50 i2c@ . depth ."
    assert_that(answer(line, address_size=1), equal_to("77 0 ok"))


@pytest.mark.parametrize(
    ("address_size", "kind"), [(1, "a small EEPROM"), (2, "a large EEPROM")]
)
def test_finds_the_kind_of_eeprom_without_changing_it(
    address_size: int, kind: str
) -> None:
    line = "eeprom-start contents c@ . contents 1+ c@ . depth ."
    assert_that(answer(line, address_size), equal_to(f"{kind} 0 3 0 ok"))


@pytest.mark.parametrize("address_size", [1, 2])
def test_eeprom_test_puts_the_old_bytes_back(address_size: int) -> None:
    same = ": same -1 100 0 do contents i + c@ i 3 * ff and = and loop ;"
    line = "eeprom-start eeprom-test same . depth ."
    assert_that(
        answer(line, address_size, f"\n{same}"),
        contains_string("Writing works, and the old bytes are back. -1 0 ok"),
    )


def test_eeprom_test_notices_a_chip_that_cannot_be_written() -> None:
    line = "eeprom-start eeprom-test"
    assert_that(answer(line, 2, "0 writable !"), contains_string("did not change"))
