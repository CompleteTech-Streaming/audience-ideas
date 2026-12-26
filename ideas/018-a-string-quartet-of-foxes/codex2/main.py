#!/usr/bin/env python3
"""A little winter concert for four foxes."""
import argparse
import sys
import time

RESET = "\033[0m"
COLORS = {
    "snow": "\033[38;5;153m",
    "title": "\033[38;5;230m",
    "fox": "\033[38;5;215m",
    "coat": "\033[38;5;73m",
    "ground": "\033[38;5;189m",
}


def paint(text, color):
    return COLORS[color] + text + RESET


def frame(step=0):
    """Return a complete 60-column picture; step changes snow and bows."""
    snow = [
        "     *       .      *        .        *       .",
        "  .       *      .       *       .        *",
    ][step % 2]
    bows = [
        "      /           /           /           /",
        "     \\           \\           \\           \\",
    ][step % 2]
    lines = [
        ("                   WINTER QUARTET", "title"),
        (snow, "snow"),
        ("        /\\  /\\      /\\  /\\      /\\  /\\      /\\  /\\", "fox"),
        ("       ( o  o )    ( o  o )    ( o  o )    ( o  o )", "fox"),
        ("        \\  ^ /      \\  ^ /      \\  ^ /      \\  ^ /", "fox"),
        ("         \\__/        \\__/        \\__/        \\__/", "fox"),
        ("        /||||\\      /||||\\      /||||\\      /||||\\", "coat"),
        ("       / |**| \\    / |**| \\    / |**| \\    / |**| \\", "coat"),
        (bows, "title"),
        ("       \\ (8) /     \\ (8) /     \\ (8) /     \\( 8 )/", "fox"),
        ("        \\|:|/       \\|:|/       \\|:|/       ( |:| )", "coat"),
        ("        /|_|\\       /|_|\\       /|_|\\       /|_|\\", "coat"),
        ("         / \\         / \\         / \\         / \\", "fox"),
        ("      violin       violin        viola        cello", "title"),
        ("   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", "ground"),
        ("       *         a little music in the snow         *", "snow"),
    ]
    return "\n".join(paint(line, color) for line, color in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        step = 0
        while True:
            sys.stdout.write("\033[H" + frame(step) + "\033[J")
            sys.stdout.flush()
            step += 1
            time.sleep(0.55)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
