#!/usr/bin/env python3
"""A small, endlessly renewing candle for a winter evening."""
import argparse
import sys
import time

RESET = "\033[0m"
GOLD = "\033[38;5;220m"
AMBER = "\033[38;5;214m"
CREAM = "\033[38;5;230m"
RED = "\033[38;5;124m"
GREEN = "\033[38;5;65m"
DIM = "\033[38;5;109m"


def paint(color, text):
    return color + text + RESET


def frame(step):
    """Return one 60-column, 18-row-safe picture; the cycle repeats."""
    phase = step % 48
    height = max(2, 8 - phase // 6)
    lit = phase < 45
    flame = [" . ", "( )", " | "] if lit else ["   ", " · ", "   "]
    if lit and phase % 4 >= 2:
        flame[0] = "  ."
        flame[1] = " ( )"
    lines = [
        paint(DIM, "       ✦        A LITTLE LIGHT        ✦"),
        "",
        paint(GREEN, "     *     .                   .     *"),
        "",
    ]
    lines += [" " * 19 + paint(AMBER if i != 1 else GOLD, part) for i, part in enumerate(flame)]
    lines += ["" for _ in range(8 - height)]
    lines += [" " * 18 + paint(CREAM, "╭──┴──╮")]
    lines += [" " * 18 + paint(CREAM, "│ ░   │" if i % 3 == 0 else "│     │")
              for i in range(height - 1)]
    lines += [" " * 15 + paint(RED, "───┴─────┴───")]
    lines += [paint(GREEN, "        ❋       " ) + paint(DIM, "a little glow, again and again") + paint(GREEN, "       ❋")]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(frame(0))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        step = 0
        while True:
            sys.stdout.write("\033[H" + frame(step) + "\033[J")
            sys.stdout.flush()
            step += 1
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
