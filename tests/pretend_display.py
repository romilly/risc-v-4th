"""A pretend SH1107 display, which obeys the commands that Forth sends by I2C.

Its memory is 16 pages of 128 bytes. Each byte is a column of 8 pixels.
"""

COMMANDS, PIXELS = 0x00, 0x40
# These commands are followed by a second byte.
START_LINE = 0xDC
WITH_A_VALUE = {0x81, 0xA8, 0xAD, 0xD3, 0xD5, 0xD9, 0xDB, START_LINE}
WITHOUT_A_VALUE = {0x20, 0xA0, 0xA4, 0xA6, 0xC0}


class PretendDisplay:
    def __init__(self) -> None:
        # When the power comes on, the memory could hold anything.
        self.pages = [bytearray(b"\xaa" * 128) for _ in range(16)]
        self.is_on = False
        self.page = 0
        self.column = 0
        self.settings: dict[int, int] = {}
        self.lines_drawn: list[int] = []  # only whole lines

    def receive(self, message: bytes) -> None:
        kind, rest = message[0], message[1:]
        if kind == COMMANDS:
            self.obey(rest)
        elif kind == PIXELS:
            if len(rest) == 128:
                self.lines_drawn.append(self.page)
            for byte in rest:
                self.pages[self.page][self.column] = byte
                self.column = (self.column + 1) % 128  # the page does not change
        else:
            raise ValueError(f"{kind:02x} is not the start of a message")

    def picture(self, column: int, line: int, width: int = 6) -> list[str]:
        """Return the 8 rows of pixels of a character, from the top."""
        left = column * 6
        bytes_across = self.pages[line][left : left + width]
        return [
            "".join("#" if byte >> row & 1 else "." for byte in bytes_across)
            for row in range(8)
        ]

    def obey(self, commands: bytes) -> None:
        waiting = iter(commands)
        for command in waiting:
            if command in WITH_A_VALUE:
                self.settings[command] = next(waiting)
            elif command <= 0x0F:
                self.column = self.column & 0x70 | command
            elif 0x10 <= command <= 0x17:
                self.column = self.column & 0x0F | (command & 7) << 4
            elif 0xB0 <= command <= 0xBF:
                self.page = command & 0x0F
            elif command in (0xAE, 0xAF):
                self.is_on = command == 0xAF
            elif command not in WITHOUT_A_VALUE:
                raise ValueError(f"{command:02x} is not a command")
