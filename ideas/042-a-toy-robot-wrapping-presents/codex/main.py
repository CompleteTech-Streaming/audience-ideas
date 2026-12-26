#!/usr/bin/env python3
"""A little wrapping robot, working through its holiday shift."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
COLORS = {"gold": "\033[93m", "cyan": "\033[96m", "pink": "\033[95m",
          "red": "\033[91m", "green": "\033[92m", "blue": "\033[94m",
          "white": "\033[97m", "dim": "\033[90m"}


def paint(text, color):
    return COLORS[color] + text + RESET


def picture(frame=0, finished=False):
    """Return a complete, bounded scene; finished shows the tied present."""
    sparkle = "✦" if frame % 2 == 0 else "·"
    eyes = "o  o" if frame % 4 != 2 else "-  -"
    arm = "╲" if frame % 2 == 0 or finished else "─"
    bow = "╲♡╱" if finished or frame % 2 else " ╱╲"
    lines = [
        paint("  ✦   THE LITTLE WRAPPING WORKSHOP   ✦", "gold"),
        paint("  ───────────────────────────────────────", "dim"),
        "       " + paint(sparkle, "gold") + "          " + paint("*", "gold") + "              " + paint("✧", "gold"),
        "                   " + paint(".------.", "cyan") + "       " + paint("ribbon", "pink"),
        "       " + paint("✧", "gold") + "          " + paint("| " + eyes + " |", "cyan") + "       " + paint("  ___", "pink"),
        "                  " + paint("|  ▿   |", "cyan") + "      " + paint(" /   \\", "pink"),
        "                  " + paint("'--┬---'", "cyan") + "     " + paint("(_____)~", "pink"),
        "                  " + paint("╭──┴───╮", "blue") + "        " + paint(bow, "red"),
        "           " + paint("╭────╮", "green") + "  " + paint("│  ♥   │", "blue") + "  " + paint(arm, "cyan") + "   " + paint("┌──┼──┐", "gold"),
        "           " + paint("│ ▧  │", "green") + "  " + paint("╰─┬──┬─╯", "blue") + "   " + paint("╲", "cyan") + "  " + paint("│  │  │", "gold"),
        "           " + paint("╰────╯", "green") + "    " + paint("┴  ┴", "cyan") + "      " + paint("└──┼──┘", "gold"),
        paint("  ╔══════════════════════════════════════╗", "red"),
        paint("  ║", "red") + paint("  scissors  ✂     paper   ·  tape  ◉  ", "white") + paint("║", "red"),
        paint("  ╚══╤══════════════════════════════╤═══╝", "red"),
        paint("     │                              │", "dim"),
        paint("     ┴                              ┴", "dim"),
        paint("        Made with a little robot love", "pink"),
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print the finished picture")
    args = parser.parse_args(argv)
    if args.once:
        print(picture(finished=True))
        return
    try:
        sys.stdout.write("\033[?25l")
        for frame in itertools.count():
            sys.stdout.write("\033[H\033[2J" + picture(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
