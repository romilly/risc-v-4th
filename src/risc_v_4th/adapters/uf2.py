"""Makes UF2 files, which a Pico accepts when it is plugged in as a disk.

The format is described at https://github.com/microsoft/uf2, and what the RP2350
expects is in section 5.5.2 of its datasheet.
"""

import struct

FIRST_MAGIC_NUMBER = 0x0A324655
SECOND_MAGIC_NUMBER = 0x9E5D5157
LAST_MAGIC_NUMBER = 0x0AB16F30
FAMILY_IS_PRESENT = 0x2000
RP2350_RISCV = 0xE48BFF5A

# Each block of 512 bytes carries 256 bytes of the program.
PAYLOAD_SIZE = 256
SPACE_FOR_PAYLOAD = 476


def to_uf2(image: bytes, address: int) -> bytes:
    """Return a UF2 file that loads some RISC-V code at an address."""
    starts = range(0, len(image), PAYLOAD_SIZE)
    return b"".join(
        make_block(
            image[start : start + PAYLOAD_SIZE], address + start, number, len(starts)
        )
        for number, start in enumerate(starts)
    )


def make_block(payload: bytes, address: int, number: int, count: int) -> bytes:
    header = struct.pack(
        "<8I",
        FIRST_MAGIC_NUMBER,
        SECOND_MAGIC_NUMBER,
        FAMILY_IS_PRESENT,
        address,
        PAYLOAD_SIZE,
        number,
        count,
        RP2350_RISCV,
    )
    padded = payload.ljust(SPACE_FOR_PAYLOAD, b"\0")
    return header + padded + struct.pack("<I", LAST_MAGIC_NUMBER)
