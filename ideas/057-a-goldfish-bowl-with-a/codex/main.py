"""A little underwater Christmas, drawn with ANSI terminal colours."""
import argparse
import sys
import time

RESET = "\033[0m"
CLEAR = "\033[2J\033[H"
HIDE = "\033[?25l"
SHOW = "\033[?25h"

# Each character has its own colour, so the scene stays easy to compose.
PALETTE = {
    "glass": "\033[96m", "water": "\033[36m", "tree": "\033[32m",
    "star": "\033[93m", "ornament": "\033[91m", "fish": "\033[38;5;214m",
    "sand": "\033[33m", "bubble": "\033[97m", "title": "\033[95m",
}


def frame(tick=0):
    """Return one complete picture; tick changes the fish and lights."""
    width, height = 50, 18
    canvas = [[(" ", "") for _ in range(width)] for _ in range(height)]

    def put(x, y, text, colour):
        for i, char in enumerate(text):
            if 0 <= x + i < width and 0 <= y < height:
                canvas[y][x + i] = (char, colour)

    put(13, 0, "A LITTLE FISHMAS", "title")
    put(12, 2, "       ____________", "glass")
    put(12, 3, "     /              \\", "glass")
    put(12, 4, "   / ~ ~ ~ ~ ~ ~ ~ ~  \\", "water")
    put(12, 5, "  /                    \\", "glass")
    for y in range(6, 13):
        put(12, y, " |                      |", "glass")
    put(12, 13, "  \\                    /", "glass")
    put(12, 14, "   \\__________________/", "glass")
    put(15, 13, ". o .  o .  o .  o .", "sand")
    put(24, 5, "*", "star")
    for y, text in enumerate(("   /\\", "  /  \\", "  /^^\\", " /    \\", " /^^^^\\", "/______\\"), 6):
        put(21, y, text, "tree")
    put(23, 12, "|_|", "sand")
    for x, y in ((24, 7), (23, 9), (26, 10), (22, 11)):
        put(x, y, "o" if (tick + x + y) % 2 else "+", "ornament" if (tick + x + y) % 2 else "star")
    # The fish travels in the open water to the left of the tree.
    x = 14 + (tick % 2)
    put(x, 10, "><((°>", "fish")
    for x, y in ((18, 6), (19, 8), (32, 7), (34, 10)):
        put(x, y, "o" if (tick + y) % 3 else ".", "bubble")
    put(15, 16, "  merry & bright, under the sea", "title")

    lines = []
    for row in canvas:
        # Trim trailing spaces while preserving all positions inside the scene.
        while row and row[-1][0] == " ":
            row.pop()
        line, active = "", ""
        for char, colour in row:
            if colour != active:
                line += PALETTE[colour] if colour else RESET
                active = colour
            line += char
        lines.append(line + (RESET if active else ""))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write(HIDE)
        tick = 0
        while True:
            sys.stdout.write(CLEAR + frame(tick) + "\n")
            sys.stdout.flush()
            tick += 1
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
