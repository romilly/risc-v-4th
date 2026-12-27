"""Checks that Forth's assembler gives the same machine code as the GNU assembler."""

import shutil
import struct
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.kernel_builder import ASSEMBLE, LINK, run_tool
from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

SHOW = ": show begin dup here < while dup @ u. cell+ repeat drop ;\n"


def assemble_with_forth(code: str) -> list[int]:
    typed = f"{SHOW}also assembler here\n{code}\nshow\n"
    answer = QemuRunner().run(typed).splitlines()[-1]
    return [int(cell) for cell in answer.split()[1:-1]]


def assemble_with_gnu(code: str, folder: Path) -> list[int]:
    compiled, linked = folder / "code.o", folder / "code.elf"
    binary = folder / "code.bin"
    run_tool([*ASSEMBLE, "-", "-o", str(compiled)], code + "\n")
    # The linker fills in the distances to labels.
    link = [*LINK, "-Ttext=0x80400000", "-e", "0"]
    run_tool([*link, str(compiled), "-o", str(linked)])
    objcopy = ["riscv64-unknown-elf-objcopy", "-O", "binary"]
    run_tool([*objcopy, str(linked), str(binary)])
    machine_code = binary.read_bytes()
    return list(struct.unpack(f"<{len(machine_code) // 4}I", machine_code))


def check(forth: str, gnu: str, folder: Path) -> None:
    assert_that(assemble_with_forth(forth), equal_to(assemble_with_gnu(gnu, folder)))


REGISTERS = (
    "zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7"
    " s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6"
).split()


def test_every_register_has_a_name(tmp_path: Path) -> None:
    forth = "\n".join(f"{name} zero zero add," for name in REGISTERS)
    gnu = "\n".join(f"add {name}, zero, zero" for name in REGISTERS)
    check(forth, gnu, tmp_path)


def test_forths_registers_have_names_of_their_own(tmp_path: Path) -> None:
    check("psp rsp ip add,\ntos w x add,", "add sp, s1, s2\nadd s3, t0, t1", tmp_path)


@pytest.mark.parametrize(
    "name",
    "add sub sll slt sltu xor srl sra or and"
    " mul mulh mulhsu mulhu div divu rem remu".split(),
)
def test_instructions_with_three_registers(name: str, tmp_path: Path) -> None:
    check(f"t0 a1 s11 {name},", f"{name} t0, a1, s11", tmp_path)


@pytest.mark.parametrize("name", "addi slti sltiu xori ori andi".split())
def test_instructions_with_a_number(name: str, tmp_path: Path) -> None:
    forth = f"t0 a1 2047 {name},\nt0 a1 -2048 {name},\nt0 a1 -1 {name},"
    gnu = f"{name} t0, a1, 2047\n{name} t0, a1, -2048\n{name} t0, a1, -1"
    check(forth, gnu, tmp_path)


@pytest.mark.parametrize("name", "slli srli srai".split())
def test_shifts_by_a_number(name: str, tmp_path: Path) -> None:
    check(f"t0 a1 31 {name},", f"{name} t0, a1, 31", tmp_path)


@pytest.mark.parametrize("name", "lb lh lw lbu lhu jalr sb sh sw".split())
def test_instructions_with_an_offset(name: str, tmp_path: Path) -> None:
    offsets = [0, 4, 31, 32, 2047, -1, -32, -2048]
    forth = "\n".join(f"t0 {offset} s11 {name}," for offset in offsets)
    gnu = "\n".join(f"{name} t0, {offset}(s11)" for offset in offsets)
    check(forth, gnu, tmp_path)


@pytest.mark.parametrize("name", "beq bne blt bge bltu bgeu".split())
def test_branches(name: str, tmp_path: Path) -> None:
    # Between them, these distances use every bit.
    distances = [0, 2, 30, 32, 2016, 2048, 4094, -2, -2050, -4096]
    forth = "\n".join(f"t0 s11 here {step} + {name}," for step in distances)
    gnu = "\n".join(f"{name} t0, s11, . + {step}" for step in distances)
    check(forth, gnu, tmp_path)


def test_jumps(tmp_path: Path) -> None:
    distances = [0, 2, 2046, 2048, 4096, 1044480, 1048574, -2, -2050, -1048576]
    forth = "\n".join(f"t0 here {step} + jal," for step in distances)
    gnu = "\n".join(f"jal t0, . + {step}" for step in distances)
    check(forth, gnu, tmp_path)


@pytest.mark.parametrize("name", ["lui", "auipc"])
def test_instructions_with_twenty_bits(name: str, tmp_path: Path) -> None:
    check(f"t0 1 {name},\nt0 1048575 {name},",
          f"{name} t0, 1\n{name} t0, 0xfffff", tmp_path)


@pytest.mark.parametrize(
    "number", [0, 1, 2047, 2048, 4095, 4096, -2048, -2049, 0x12345678, 0x10000000,
               2147483647, -2147483648]
)
def test_any_number_can_be_loaded(number: int, tmp_path: Path) -> None:
    check(f"t0 {number} li,", f"li t0, {number}", tmp_path)


@pytest.mark.parametrize(
    ("forth", "gnu"),
    [
        ("t0 a1 mv,", "mv t0, a1"),
        ("t0 a1 neg,", "neg t0, a1"),
        ("t0 a1 seqz,", "seqz t0, a1"),
        ("t0 a1 sltz,", "sltz t0, a1"),
        ("here 8 + j,", "j . + 8"),
        ("t1 jr,", "jr t1"),
        ("ret,", "ret"),
        ("fence.i,", "fence.i"),
        ("here 8 + call,", "jal ra, . + 8"),
        ("t0 here 8 + beqz,", "beqz t0, . + 8"),
        ("t0 here 8 + bnez,", "bnez t0, . + 8"),
        ("t0 here 8 + bgez,", "bgez t0, . + 8"),
        ("t0 here 8 + bltz,", "bltz t0, . + 8"),
        ("t0 a1 here 8 + bgtu,", "bgtu t0, a1, . + 8"),
        ("t0 a1 here 8 + bleu,", "bleu t0, a1, . + 8"),
    ],
)
def test_shorthands(forth: str, gnu: str, tmp_path: Path) -> None:
    check(forth, gnu, tmp_path)


def test_labels_can_come_before_or_after_their_use(tmp_path: Path) -> None:
    forth = """
label first
t0 zero to second beq,
to second j,
t0 a1 to first bltu,
ra to third jal,
label second
t0 zero to third bne,
to first j,
label third
to third j,"""
    gnu = """
first:
beq t0, zero, second
j second
bltu t0, a1, first
jal ra, third
second:
bne t0, zero, third
j first
third:
j third"""
    check(forth, gnu, tmp_path)


def test_label_can_be_far_away(tmp_path: Path) -> None:
    # A branch reaches almost 4096 bytes, and a jump much further.
    forth = """
t0 zero to near beq,
to far j,
4080 allot
label near
100000 allot
label far
dup @ u. cell+ @ u."""
    gnu = """
beq t0, zero, near
j far
.space 4080
near:
.space 100000
far:"""
    answer = QemuRunner().run(f"also assembler here{forth}\n").splitlines()[-1]
    cells = [int(cell) for cell in answer.split() if cell.isdigit()]
    assert_that(cells, equal_to(assemble_with_gnu(gnu, tmp_path)[:2]))


@pytest.mark.parametrize(
    ("forth", "gnu"), [("la,", "la t0, "), ("load,", "lw t0, ")]
)
def test_address_can_be_any_distance_away(
    forth: str, gnu: str, tmp_path: Path
) -> None:
    distances = [0, 8, 2044, 2048, 4096, 1000000, -4, -2048, -2052, -1000000]
    check(
        "\n".join(f"t0 here {step} + {forth}" for step in distances),
        "\n".join(f"{gnu}. + {step}" for step in distances),
        tmp_path,
    )


def test_address_of_a_label_can_be_loaded_before_it_is_placed(tmp_path: Path) -> None:
    forth = """
label before
t0 to before la,
t0 to after la,
a1 to before load,
a1 to after load,
label after
zero zero zero add,"""
    gnu = """
before:
la t0, before
la t0, after
lw a1, before
lw a1, after
after:
add zero, zero, zero"""
    check(forth, gnu, tmp_path)
