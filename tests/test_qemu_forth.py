import shutil

import pytest
from hamcrest import assert_that, equal_to

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)


def test_kernel_runs_a_thread_that_prints_a_character() -> None:
    assert_that(QemuRunner().run(""), equal_to("A"))
