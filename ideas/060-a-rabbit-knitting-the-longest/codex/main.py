#!/usr/bin/env python3
"""A very determined rabbit and a rather long scarf."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
PINK = "\033[38;5;217m"
CREAM = "\033[38;5;230m"
MINT = "\033[38;5;115m"
GOLD = "\033[38;5;221m"
DIM = "\033[38;5;103m"


def paint(color, text):
    return color + text + RESET


def picture(frame=0):
    """Return a complete, 60-column-friendly scene for an animation frame."""
    stitches = ("x o x o x o x o x o x o x o x o x o x o", 
                "o x o x o x o x o x o x o x o x o x o x")
    stitch = stitches[frame % 2]
    needle = "/" if frame % 2 == 0 else "\\"
    lines = [
        paint(GOLD, "        *       THE LONGEST SCARF       *"),
        paint(DIM,  "   .                                          ."),
        paint(CREAM, "                    (\\      /)"),
        paint(CREAM, "                     \\ \\____/ /"),
        paint(CREAM, "                      /      \\") + paint(GOLD, "       *"),
        paint(CREAM, "                     |  •  •  |"),
        paint(CREAM, "                     |   ᴥ    |"),
        paint(CREAM, "                    / \\____/  \\") ,
        paint(CREAM, "                   /  /    \\   \\") + paint(GOLD, "  " + needle),
        paint(CREAM, "                  (  (      )  /_") + paint(GOLD, "/"),
        paint(PINK,  "   ╭───────────────╲──╲────╱──╱──────────────╮"),
        paint(PINK,  "   │ ") + paint(MINT, stitch) + paint(PINK, " │"),
        paint(PINK,  "   ╰─────────────────────────────────────────╯"),
        paint(DIM,   "     ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ >"),
        paint(GOLD,  "       ONE MORE STITCH, ONE MORE ADVENTURE"),
        paint(DIM,   "                 knitted with love"),
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one finished picture")
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        for frame in itertools.count():
            sys.stdout.write("\033[H" + picture(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
