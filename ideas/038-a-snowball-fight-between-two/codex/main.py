#!/usr/bin/env python3
"""A tiny, looping gingerbread snowball fight."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;153m", "snow": "\033[38;5;255m",
    "cookie": "\033[38;5;173m", "icing": "\033[38;5;230m",
    "red": "\033[38;5;203m", "green": "\033[38;5;114m",
    "gold": "\033[38;5;221m",
}


class Canvas:
    def __init__(self):
        self.cells = [[(" ", "sky") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color="sky"):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    self.cells[y][x + offset] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            line, previous = [], None
            for char, color in row:
                if color != previous:
                    line.append(COLORS[color])
                    previous = color
                line.append(char)
            lines.append("".join(line).rstrip() + RESET)
        return "\n".join(lines)


def picture(frame=0):
    c = Canvas()
    c.put(16, 0, "*  THE GREAT SNOWBALL FIGHT  *", "gold")
    c.put(2, 2, ".     *       .                     .       *       .")
    c.put(4, 4, "*           .          *           .           *")
    c.put(25, 3, "  /\\      /\\", "green")
    c.put(25, 4, " /  \\    /  \\", "green")
    c.put(25, 5, "/____\\  /____\\", "green")
    c.put(25, 6, "  ||      ||", "cookie")
    c.put(2, 7, ".        .                                 .        .")
    # Cookie faces, icing and bright scarves.
    for x in (8, 44):
        c.put(x, 7, " .---. ", "cookie")
        c.put(x, 8, "( o o )", "cookie")
        c.put(x + 2, 8, "o o", "icing")
        c.put(x, 9, "(  u  )", "cookie")
        c.put(x, 10, " '===' ", "red" if x == 8 else "green")
        c.put(x, 11, " /|:|\\ ", "cookie")
        c.put(x + 3, 11, ":", "icing")
        c.put(x, 12, "  |:|  ", "cookie")
        c.put(x + 3, 12, ":", "icing")
        c.put(x, 13, " /   \\ ", "cookie")
        c.put(x, 14, "'     '", "icing")
    c.put(11, 10, "===", "red")
    c.put(47, 10, "===", "green")
    c.put(15, 11, "__", "cookie")
    c.put(42, 11, "__", "cookie")
    # Two snowballs travel in opposite directions in a gentle arc.
    phase = frame % 12
    arc = (0, 0, 1, 1, 2, 2, 2, 2, 1, 1, 0, 0)
    c.put(19 + phase * 2, 10 - arc[phase], "o", "snow")
    c.put(40 - phase * 2, 12 - arc[phase], "*", "snow")
    c.put(0, 15, "~" * WIDTH, "snow")
    c.put(0, 16, "  .  *     .    SNOW MUCH FUN!    .      *      .", "sky")
    c.put(0, 17, "_" * WIDTH, "snow")
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one finished scene")
    args = parser.parse_args()
    if args.once:
        print(picture(3))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        frame = 0
        while True:
            sys.stdout.write("\033[H" + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
