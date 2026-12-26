#!/usr/bin/env python3
"""Ten little lords take turns leaping over a festive hedge."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {"title": "\033[1;33m", "lord": "\033[1;35m", "hedge": "\033[32m", "berry": "\033[1;31m", "snow": "\033[1;37m"}


def frame(tick=0):
    """Return a complete, coloured 60 by 18 scene for an animation tick."""
    canvas = [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    canvas[y][x + offset] = (char, color)

    put(13, 0, "TEN LORDS A-LEAPING", "title")
    put(6, 2, "*", "snow")
    put(50, 2, "+", "snow")
    # Two flights of five, each jumping in a different phase.
    for i in range(10):
        x = 3 + (i % 5) * 11
        y = 4 + (i // 5) * 5 - (1 if (tick + i) % 4 < 2 else 0)
        put(x, y, "_o_", "lord")
        put(x, y + 1, " /|\\", "lord")
        put(x, y + 2, "/ \\", "lord")
    put(0, 14, "  .-.  .-.  .-.  .-.  .-.  .-.  .-.  .-.  .-.  .-.  .-. ", "hedge")
    put(0, 15, " ( * )( * )( * )( * )( * )( * )( * )( * )( * )( * )( * )", "hedge")
    for x in range(3, 60, 5):
        put(x, 15, "*", "berry")
    put(0, 16, "  YYY  YYY  YYY  YYY  YYY  YYY  YYY  YYY  YYY  YYY  YYY ", "hedge")
    put(17, 17, "~ over the hedge ~", "title")

    lines = []
    for row in canvas:
        line = ""
        active = ""
        for char, color in row:
            if color != active:
                line += COLORS[color] if color else RESET
                active = color
            line += char
        lines.append(line.rstrip() + RESET)
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one finished picture")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        tick = 0
        while True:
            sys.stdout.write("\033[H" + frame(tick))
            sys.stdout.flush()
            time.sleep(0.35)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
