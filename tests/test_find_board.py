"""Checks which port the forth command uses if nobody chooses one."""

from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.serial_link import SERIAL_CABLE, find_board

# Linux gives each USB serial port a name like these, as a link to the real one.
# Before version 0.2.22, the name of every board was the same.
PICO = "usb-1209_risc-v-4th_3C4D-if00"
OLD_PICO = "usb-1209_risc-v-4th-if00"
DEBUG_PROBE = "usb-Raspberry_Pi_Debug_Probe__CMSIS-DAP__E6616408-if01"


@pytest.mark.parametrize(
    ("ports", "expected"),
    [
        ({PICO: "ttyACM1", DEBUG_PROBE: "ttyACM0"}, "ttyACM1"),
        ({OLD_PICO: "ttyACM1", DEBUG_PROBE: "ttyACM0"}, "ttyACM1"),
        ({DEBUG_PROBE: "ttyACM0"}, None),
        ({}, None),
    ],
)
def test_the_boards_own_usb_comes_first(
    ports: dict[str, str], expected: str | None, tmp_path: Path
) -> None:
    names = tmp_path / "by-id"
    names.mkdir()
    for name, port in ports.items():
        (tmp_path / port).touch()
        (names / name).symlink_to(Path("..") / port)
    port = str(tmp_path / expected) if expected else SERIAL_CABLE
    assert_that(find_board(names), equal_to(port))


def test_uses_a_serial_cable_if_the_pc_lists_no_ports(tmp_path: Path) -> None:
    """Linux has no list at all until something is plugged in."""
    assert_that(find_board(tmp_path / "missing"), equal_to(SERIAL_CABLE))
