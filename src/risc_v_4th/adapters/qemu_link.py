"""A connection to a Forth that is running under QEMU."""

import atexit
import os
import select
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from risc_v_4th.adapters.board import QEMU
from risc_v_4th.adapters.qemu_runner import EMULATE, current_kernel
from risc_v_4th.ports.forth_link import ForthLink


class QemuLink(ForthLink):
    """Starts a Forth of its own, which ends when the link is closed."""

    def __init__(self, image: bytes | None = None) -> None:
        """Run this kernel, or the current one."""
        self.folder = TemporaryDirectory()
        kernel = Path(self.folder.name) / "kernel.bin"
        kernel.write_bytes(image or current_kernel(QEMU))
        # In a session of its own, QEMU does not see the user's Ctrl-C.
        self.qemu = subprocess.Popen(
            [*EMULATE, "-kernel", str(kernel)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            start_new_session=True,
        )
        # A signal can interrupt close(), but QEMU must still stop.
        atexit.register(self.qemu.kill)
        assert self.qemu.stdin and self.qemu.stdout
        self.to_forth = self.qemu.stdin.fileno()
        self.from_forth = self.qemu.stdout.fileno()

    def send(self, data: bytes) -> None:
        os.write(self.to_forth, data)

    def receive(self, seconds: float) -> bytes:
        if not select.select([self.from_forth], [], [], seconds)[0]:
            return b""
        data = os.read(self.from_forth, 4096)
        if not data:
            raise EOFError("QEMU has stopped.")
        return data

    def close(self) -> None:
        self.qemu.kill()
        self.qemu.communicate()
        self.folder.cleanup()
        atexit.unregister(self.qemu.kill)
