"""Files of Forth source on the PC."""

from pathlib import Path

from risc_v_4th.ports.source_files import SourceFiles


class DiskFiles(SourceFiles):
    def __init__(self, folder: Path = Path()) -> None:
        """Names are relative to this folder, which is usually the current one."""
        self.folder = folder

    def read(self, name: str) -> str:
        try:
            return (self.folder / Path(name).expanduser()).read_text(encoding="utf-8")
        except FileNotFoundError:
            raise ValueError(f"There is no file called {name}") from None
        except UnicodeDecodeError:
            raise ValueError(f"{name} is not a text file.") from None
        except OSError as problem:
            raise ValueError(f"{name}: {problem.strerror}") from None
