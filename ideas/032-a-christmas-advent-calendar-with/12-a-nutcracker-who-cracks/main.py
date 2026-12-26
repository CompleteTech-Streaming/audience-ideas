#!/usr/bin/env python3
"""A little clockwork nutcracker, ready for the twelfth door."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
RED = "\033[91m"
GOLD = "\033[93m"
GREEN = "\033[92m"
BLUE = "\033[96m"
WHITE = "\033[97m"
DIM = "\033[2m"


def paint(color, text):
    return color + text + RESET


def frame(step):
    """Return one complete frame; step 3 is the finished picture."""
    step = step % 4
    mouth = ["|   ___   |", "|   \\_/   |", "|   /_\\   |", "|   \\_/   |"][step]
    nut = ["(  )", "(  )", "( /)", "\\  /"][step]
    caption = ["A little nut awaits...", "Ready...", "CRACK!", "A treat for Christmas!"][step]
    sparkle = "✦" if step in (2, 3) else "·"
    return "\n".join([
        paint(GOLD, "  ✦        THE NUTCRACKER        ✦"),
        paint(DIM,  "  ───────────────────────────────────────"),
        paint(GREEN, "       ✧                           ✧"),
        paint(BLUE,  "                    ╔═══════╗"),
        paint(BLUE,  "                    ║  ★ ★  ║"),
        paint(GOLD,  "                   ╔╩═══════╩╗"),
        paint(WHITE, "                   |  o   o  |"),
        paint(WHITE, "                   " + mouth) + paint(GOLD, "    " + sparkle),
        paint(WHITE, "                   |  \\___/  |"),
        paint(RED,   "              ╔════╧═════════╧════╗"),
        paint(RED,   "              ║  ╲   ✦   ✦   ╱   ║"),
        paint(RED,   "              ║   ╲    " + nut + "    ╱   ║"),
        paint(RED,   "              ║       ╲   ╱       ║"),
        paint(GOLD,  "              ╚═══════╧═══╧═══════╝"),
        paint(GREEN, "                 ▰▰▰       ▰▰▰"),
        paint(DIM,   "  ───────────────────────────────────────"),
        paint(GOLD,  "        " + caption + "  ✦"),
    ])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print the finished picture")
    args = parser.parse_args(argv)
    if args.once:
        print(frame(3))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        for step in itertools.cycle(range(4)):
            sys.stdout.write("\033[H" + frame(step) + "\033[J")
            sys.stdout.flush()
            time.sleep(0.65 if step != 3 else 1.4)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
