"""Runs the tests of the web page's JavaScript, with a real Forth under QEMU."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from risc_v_4th.adapters.board import QEMU
from risc_v_4th.adapters.pico_kernel import make_image
from risc_v_4th.adapters.qemu_runner import EMULATE, current_kernel

HERE = Path(__file__).parent
PUBLISHED_KERNEL = HERE.parent / "docs" / "web" / "kernel.bin"


@pytest.mark.skipif(
    shutil.which("node") is None or shutil.which("qemu-system-riscv32") is None,
    reason="Node or QEMU is not installed",
)
def test_web_page(tmp_path: Path) -> None:
    kernel = tmp_path / "kernel.bin"
    kernel.write_bytes(current_kernel(QEMU))
    pico_kernel = tmp_path / "pico.bin"
    pico_kernel.write_bytes(make_image())
    tests = [str(test) for test in sorted((HERE / "web").glob("*.test.mjs"))]
    result = subprocess.run(
        ["node", "--test", "--test-timeout=20000", *tests],
        env=os.environ
        | {
            "FORTH_COMMAND": json.dumps([*EMULATE, "-kernel", str(kernel)]),
            "PICO_KERNEL": str(pico_kernel),
        },
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)
def test_simulated_pico_has_the_current_kernel() -> None:
    kernel = make_image()
    output = HERE / "output"
    output.mkdir(exist_ok=True)
    (output / "kernel.bin").write_bytes(kernel)
    is_current = (
        PUBLISHED_KERNEL.exists() and PUBLISHED_KERNEL.read_bytes() == kernel
    )
    assert is_current, "Copy tests/output/kernel.bin to docs/web"
