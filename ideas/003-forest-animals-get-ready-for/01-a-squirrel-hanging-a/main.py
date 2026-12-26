"""A little Christmas scene for a terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {"sky": "\033[38;5;110m", "snow": "\033[38;5;255m",
          "pine": "\033[38;5;70m", "wood": "\033[38;5;137m",
          "squirrel": "\033[38;5;215m", "red": "\033[38;5;203m",
          "gold": "\033[38;5;221m"}


def frame(step=3):
    """Return a complete frame; step 3 is the finished scene."""
    cells = [[(" ", "sky") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for offset, char in enumerate(text):
            if char != " " and 0 <= x + offset < WIDTH and 0 <= y < HEIGHT:
                cells[y][x + offset] = (char, color)

    for x, y in [(3, 2), (13, 5), (25, 1), (52, 2), (57, 7), (5, 10), (50, 10)]:
        put(x, y, ".", "snow")
    put(3, 0, "CHRISTMAS IN THE WOODS", "gold")
    put(5, 13, "     /\\", "snow")
    put(5, 14, " /\\/  \\      /\\", "snow")
    put(0, 15, "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", "snow")
    put(0, 16, "       *       fresh snow         *          *", "sky")
    put(0, 17, "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", "snow")
    # The pine is made of overlapping boughs, with an open trunk below.
    for y, x, text in [(2, 35, " /\\"), (3, 34, " /^^\\"),
                       (4, 33, " /^^^^\\"), (5, 32, " /^^^^^^\\"),
                       (6, 31, " /^^^^^^^^\\"), (7, 30, " /^^^^^^^^^^\\"),
                       (8, 29, " /^^^^^^^^^^^^\\"), (9, 28, " /^^^^^^^^^^^^^^\\"),
                       (10, 27, " /^^^^^^^^^^^^^^^^\\"), (11, 26, " /^^^^^^^^^^^^^^^^^^\\"),
                       (12, 25, " /^^^^^^^^^^^^^^^^^^^^\\")]:
        put(x, y, text, "pine")
    put(35, 13, "||", "wood")
    put(35, 14, "||", "wood")
    # A curled tail and little paws give the squirrel a reaching pose.
    for y, x, text in [(7, 9, "  ,--."), (8, 8, " /    `."),
                       (9, 8, "|  ,-.  |    /\\_/\\"),
                       (10, 8, " \\ `-'  /   ( o.o )"),
                       (11, 9, " `.__,'    / > <"),
                       (12, 17, "  /  /|"), (13, 17, " (  / |"),
                       (14, 17, "  `\"  `--'")]:
        put(x, y, text, "squirrel")
    put(25, 11, "--/", "squirrel")
    # The bauble rises from the squirrel's paw to its hook on the branch.
    ornament = [(28, 13), (29, 11), (30, 9), (31, 7)][max(0, min(step, 3))]
    x, y = ornament
    put(x, y - 1, "|", "gold")
    put(x - 1, y, "(o)", "red")
    put(42, 14, "a little sparkle!", "gold")

    lines = []
    for row in cells:
        line, current = "", None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print the finished picture")
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        while True:
            for step in (0, 1, 2, 3, 3, 3):
                sys.stdout.write("\033[H" + frame(step))
                sys.stdout.flush()
                time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
