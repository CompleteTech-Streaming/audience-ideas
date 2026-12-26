#!/usr/bin/env python3
"""A little winter reading nook for the terminal."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
COLORS = {"sky": "\033[38;5;111m", "ice": "\033[38;5;153m",
          "snow": "\033[38;5;255m", "fox": "\033[38;5;215m",
          "book": "\033[38;5;229m", "dim": "\033[38;5;67m"}


def paint(text, color):
    return COLORS[color] + text + RESET


def picture(frame=0):
    """Return one complete, 60-column-safe picture."""
    sparkle = ("✧", "·", "✦", "·")[frame % 4]
    lines = [
        paint("              A QUIET CHAPTER", "snow"),
        paint("       *                         .          *", "sky"),
        paint("                 .       ❄", "sky"),
        paint("   /\\       _____________       /\\        /\\", "dim"),
        paint("  /  \\     /  FROZEN FALL \\     /  \\      /  \\", "dim"),
        paint(" /____\\   /_______________\\   /____\\    /____\\", "snow"),
        paint("    ||      │  ", "dim") + paint("╲│╱  │╲  │", "ice") + paint("      ||        ||", "dim"),
        paint("    ||      │  ", "dim") + paint(" │  ╲│  ╱│", "ice") + paint("      ||        ||", "dim"),
        paint("            │  ", "dim") + paint("╱│   │╱  │", "ice") + paint("        " + sparkle, "sky"),
        paint("            │  ", "dim") + paint(" │╲  │  ╱│", "ice") + paint("       .", "sky"),
        paint("     /\\_/\\  │  ", "fox") + paint("│ ╲ │╱  │", "ice"),
        paint("    ( o.o ) │  ", "fox") + paint("│  ╲│   │", "ice") + paint("    *", "sky"),
        paint("    /  ^  \\ │  ", "fox") + paint("│   │╲  │", "ice"),
        paint("   /  ", "fox") + paint("╭──┬──╮", "book") + paint(" \\  ", "fox") + paint("╰───┴───╯", "ice"),
        paint("  (___", "fox") + paint("╰──┴──╯", "book") + paint("__)  ", "fox") + paint("~~~~~~~~~~~~~", "ice"),
        paint("   /_______\\__", "fox") + paint("      ❄      ~~~~~     ❄", "snow"),
        paint("  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", "snow"),
        paint("       a little story, a little stillness", "sky"),
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l")
        for frame in itertools.count():
            sys.stdout.write("\033[H" + picture(frame) + "\033[J")
            sys.stdout.flush()
            time.sleep(0.6)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
