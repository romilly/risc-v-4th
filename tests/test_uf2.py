"""The UF2 format is described at https://github.com/microsoft/uf2."""

import struct

from hamcrest import assert_that, contains_exactly, equal_to, has_length

from risc_v_4th.adapters.uf2 import to_uf2

RP2350_RISCV = 0xE48BFF5A


def blocks_of(uf2: bytes) -> list[bytes]:
    return [uf2[start : start + 512] for start in range(0, len(uf2), 512)]


def test_block_describes_itself() -> None:
    [block] = blocks_of(to_uf2(b"abcd", 0x20000000))
    assert_that(block, has_length(512))
    # Two magic numbers, a flag for the family, the address, the number of bytes,
    # this block's number, the number of blocks, and the family.
    header = (0x0A324655, 0x9E5D5157, 0x2000, 0x20000000, 256, 0, 1, RP2350_RISCV)
    assert_that(struct.unpack("<8I", block[:32]), equal_to(header))
    assert_that(struct.unpack("<I", block[-4:]), equal_to((0x0AB16F30,)))


def test_long_image_is_split_and_padded() -> None:
    image = bytes(range(256)) + b"end"
    first, second = blocks_of(to_uf2(image, 0x20000000))
    assert_that(first[32:288], equal_to(image[:256]))
    assert_that(second[32:288], equal_to(b"end" + bytes(253)))
    # The address, the number of bytes, this block's number and how many there are.
    places = [struct.unpack("<4I", block[12:28]) for block in (first, second)]
    assert_that(
        places, contains_exactly((0x20000000, 256, 0, 2), (0x20000100, 256, 1, 2))
    )
