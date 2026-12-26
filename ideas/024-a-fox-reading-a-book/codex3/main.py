#!/usr/bin/env python3
"""A quiet winter reading nook, drawn directly in the terminal."""
import argparse
import sys
import time

RESET = "\x1b[0m"
SKY = "\x1b[38;5;110m"
ICE = "\x1b[38;5;117m"
SNOW = "\x1b[38;5;255m"
FOX = "\x1b[38;5;208m"
BOOK = "\x1b[38;5;223m"
DIM = "\x1b[38;5;67m"


def paint(color, text):
    return color + text + RESET


def picture(frame=0):
    """Return a complete, bounded frame; snow alternates gently."""
    flakes = ("    *              .                 *", "       .                 *                 .")
    lines = [
        paint(SKY, "       A QUIET CHAPTER IN WINTER"),
        paint(SNOW, flakes[frame % 2]),
        paint(DIM, "   /\\       /\\          .----.____________"),
        paint(DIM, "  /  \\  /\\ /  \\        /      ") + paint(ICE, "| | *| |  | |") + paint(DIM, "\\"),
        paint(DIM, " /    \\/  \\    \\      /       ") + paint(ICE, "| |  | | *| |") + paint(DIM, " \\"),
        paint(DIM, "/________________\\    /        ") + paint(ICE, "| |  | | *| |"),
        paint(SNOW, "     .      *         /         ") + paint(ICE, "| |  | | *| |"),
        paint(SNOW, "                    _/          ") + paint(ICE, "| |  | | *| |"),
        paint(FOX, "      /\\   /\\     ") + paint(SNOW, "             ") + paint(ICE, "| |  | |  | |"),
        paint(FOX, "     /  \\_/  \\    ") + paint(SNOW, "             ") + paint(ICE, "| |  | |  | |"),
        paint(FOX, "    (  -   -  )     ") + paint(SNOW, "             ") + paint(ICE, "| |  | |  | |"),
        paint(FOX, "     \\  ^  /       ") + paint(BOOK, "  .-._.-.    ") + paint(ICE, "| |  | |  | |"),
        paint(FOX, "   .-' `--' '-.     ") + paint(BOOK, " /  / \\  \\   ") + paint(ICE, "|_|__|_|__|_|"),
        paint(FOX, "  /  /      \\  \\___") + paint(BOOK, "\\_/___\\_/" ) + paint(ICE, "  ~~~~~~~~~~~~~"),
        paint(FOX, "  \\__\\      /__/  ") + paint(SNOW, "      ") + paint(ICE, "  ~  frozen pool  ~"),
        paint(FOX, "   /  `----'  \\  /\\") + paint(SNOW, "       __________________"),
        paint(FOX, "   \\___________\\/  ") + paint(SNOW, "______/__________________"),
        paint(DIM, "            a story, a snowfall, and time"),
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\x1b[?25l")
        frame = 0
        while True:
            sys.stdout.write("\x1b[H" + picture(frame) + "\x1b[J")
            sys.stdout.flush()
            frame += 1
            time.sleep(0.8)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
