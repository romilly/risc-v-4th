"""A pretend ILI9488 display, which obeys the commands that Forth sends by SPI."""

WIDTH, HEIGHT = 480, 320
COLUMNS, ROWS, PIXELS, FORMAT = 0x2A, 0x2B, 0x2C, 0x3A
TWO_PIXELS_IN_A_BYTE = 1


class PretendTft:
    def __init__(self) -> None:
        # A pixel is None until Forth sends its colour, which is from 0 to 7.
        self.pixels: list[list[int | None]] = [[None] * WIDTH for _ in range(HEIGHT)]
        self.ranges = {COLUMNS: (0, WIDTH - 1), ROWS: (0, HEIGHT - 1)}
        self.format = 0
        self.rows_drawn: list[int] = []  # the first row of each picture

    def receive(self, command: int, data: list[int]) -> None:
        if command in (COLUMNS, ROWS):
            self.ranges[command] = (data[0] << 8 | data[1], data[2] << 8 | data[3])
        elif command == FORMAT:
            self.format = data[0]
        elif command == PIXELS:
            self.draw(data)

    def draw(self, data: list[int]) -> None:
        if self.format != TWO_PIXELS_IN_A_BYTE:
            raise ValueError(f"the format is {self.format:02x}")
        left, right = self.ranges[COLUMNS]
        top, bottom = self.ranges[ROWS]
        colours = [colour for byte in data for colour in (byte >> 3 & 7, byte & 7)]
        width = right - left + 1
        if len(colours) != width * (bottom - top + 1):
            raise ValueError(f"{len(colours)} pixels do not fill the space")
        for row in range(top, bottom + 1):
            start = (row - top) * width
            self.pixels[row][left : right + 1] = colours[start : start + width]
        self.rows_drawn.append(top)

    def character(self, column: int, line: int) -> list[list[int | None]]:
        """Return the 16 rows of 12 pixels of a character, from the top."""
        rows = self.pixels[line * 16 : line * 16 + 16]
        return [row[column * 12 : column * 12 + 12] for row in rows]
