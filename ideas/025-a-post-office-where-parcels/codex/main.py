"""A tiny post office with a conveyor full of travelling parcels."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = "\033[0m"
PALETTE = {
    "wall": "\033[38;5;223m", "trim": "\033[38;5;137m",
    "sign": "\033[38;5;230m", "red": "\033[38;5;174m",
    "green": "\033[38;5;108m", "gold": "\033[38;5;221m",
    "blue": "\033[38;5;110m", "belt": "\033[38;5;245m",
}


class Canvas:
    def __init__(self):
        self.cells = [[(" ", "wall") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def text(self, x, y, text, colour="wall", clip=(0, WIDTH)):
        if not 0 <= y < HEIGHT:
            return
        for i, char in enumerate(text):
            column = x + i
            if max(0, clip[0]) <= column < min(WIDTH, clip[1]):
                self.cells[y][column] = (char, colour)

    def render(self):
        lines = []
        for row in self.cells:
            line, current = [], None
            for char, colour in row:
                if colour != current:
                    line.append(PALETTE[colour])
                    current = colour
                line.append(char)
            lines.append("".join(line) + RESET)
        return "\n".join(lines)


def picture(frame=0):
    c = Canvas()
    c.text(0, 0, "╭────────────────────────────────────────────────────────╮", "trim")
    c.text(0, 1, "│  ✦       THE LITTLE POST OFFICE          ✦             │", "sign")
    c.text(0, 2, "├────────────────────────────────────────────────────────┤", "trim")
    c.text(0, 3, "│  ┌───────────┐   letters & parcels    ┌───────────┐    │", "wall")
    c.text(0, 4, "│  │  ✉   ✉   │       delivered with     │  OUTGOING │   │", "wall")
    c.text(0, 5, "│  │    ✉     │          care  ♡         │    MAIL   │   │", "wall")
    c.text(0, 6, "│  └───────────┘                         └───────────┘   │", "wall")
    c.text(0, 7, "│        ──────  PARCEL EXPRESS  ──────                  │", "gold")
    c.text(0, 8, "│                                                        │", "trim")
    c.text(0, 9, "│                                                        │", "trim")
    c.text(0, 10, "│                                                        │", "trim")
    c.text(0, 11, "│                                                        │", "trim")
    c.text(0, 12, "│  ╔══════════════════════════════════════════════════╗  │", "belt")
    rollers = " ◉───◉───◉───◉───◉───◉───◉───◉───◉───◉───◉───◉─── "
    c.text(0, 13, "│  ║" + rollers + "║  │", "belt")
    c.text(0, 14, "│  ╚══════════════════════════════════════════════════╝  │", "belt")
    c.text(0, 15, "│      ││                                      ││        │", "trim")
    c.text(0, 16, "│   ───┴┴──────────────────────────────────────┴┴───     │", "trim")
    c.text(0, 17, "╰────────────────────────────────────────────────────────╯", "trim")
    # Parcels wrap around a wider virtual track, with clipping at the belt ends.
    parcels = [
        (10, (" ┌──────┐ ", " │  ✦   │ ", " │──────│ ", " └──────┘ "), "red"),
        (27, ("  ┌────┐  ", "  │ ♡  │  ", "  │    │  ", "  └────┘  "), "green"),
        (44, (" ┌───────┐", " │  ┌─┐  │", " │  └─┘  │", " └───────┘"), "blue"),
    ]
    for start, rows, colour in parcels:
        x = 4 + ((start + frame) % 66) - 10
        for row, text in enumerate(rows):
            c.text(x, 8 + row, text, colour, (4, 54))
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        frame = 0
        while True:
            sys.stdout.write("\033[H" + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.16)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
