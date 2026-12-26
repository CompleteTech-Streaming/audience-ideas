#!/usr/bin/env python3
"""A tiny, colourful toy parade for a terminal."""
import argparse
import sys
import time

RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;111m",
    "gold": "\033[38;5;221m",
    "rabbit": "\033[38;5;225m",
    "drum": "\033[38;5;209m",
    "toys": "\033[38;5;159m",
    "ground": "\033[38;5;150m",
    "white": "\033[38;5;255m",
}


def frame(step=0):
    """Return one complete picture; every visible line fits 60 columns."""
    beat = step % 2
    notes = ("  ♫       ♪", "  ♪       ♫")[beat]
    sticks = ("  \\   /", "   \\ /")[beat]
    rows = [
        ("sky",    "      ✦       THE LITTLE TOY PARADE       ✦"),
        ("gold",   "  ·       ✧       ·          ✧         ·"),
        ("rabbit", "      (\\ /)"),
        ("rabbit", "      (•ᴗ•)     " + notes),
        ("rabbit", "     /|   |\\"),
        ("gold",   "    / " + sticks + "      ★"),
        ("drum",   "       .---.          .--.         /\\"),
        ("drum",   "      /     \\        (•ᴥ•)       /  \\"),
        ("drum",   "     | B O M |      /|   |\\     | [] |"),
        ("toys",   "      \\_____ /      / |___| \\    |____|"),
        ("toys",   "       |   |          / \\       O    O"),
        ("toys",   "       /   \\        TEDDY       TRAIN"),
        ("gold",   ("     ♪           ✦             ♪", "     ♫           ✧             ♫")[beat]),
        ("ground", "  · · · · · · · · · · · · · · · · · · · · · ·"),
        ("white",  "       LEFT, RIGHT ... LET'S MARCH!"),
        ("sky",    "             ♫  boom  ba-boom  ♫"),
    ]
    return "\n".join(COLORS[color] + text + RESET for color, text in rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Watch a rabbit lead a toy parade.")
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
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
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
