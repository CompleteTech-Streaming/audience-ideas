#!/usr/bin/env python3
"""A tiny, looping toy parade for a terminal."""
import argparse
import sys
import time

RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;111m",
    "snow": "\033[38;5;195m",
    "gold": "\033[38;5;221m",
    "pink": "\033[38;5;218m",
    "red": "\033[38;5;203m",
    "green": "\033[38;5;120m",
    "blue": "\033[38;5;117m",
}


def paint(text, color):
    return COLORS[color] + text + RESET


def frame(step=0):
    """Return one complete picture; step selects the marching pose."""
    beat = step % 2
    lines = [
        paint("       *       .       TOY PARADE       .       *", "gold"),
        paint("   .       *      .       *       .       *       .", "sky"),
        paint("      ~ ~ ~   a little winter march   ~ ~ ~", "snow"),
        "",
        paint("          ♪                         ♫", "gold"),
        paint("       (\\ /)       _                 _", "pink"),
        paint("       ( •.•)     _|_|_     /\\      /_\\", "pink"),
        paint("       / >[===]  ( o.o )   /  \\    (o o)", "gold"),
        paint("      /|  |\\     /|_|\\   |__|     /|_|\\", "red"),
        paint("       |__|       /   \\   o  o      / \\  ", "blue"),
        paint(("     _/    \\_" if beat == 0 else "      \\_  _/ ") + "    /     \\           /   \\  ", "snow"),
        "",
        paint("    " + ("LEFT  right  LEFT  right" if beat == 0 else "left  RIGHT  left  RIGHT") + "       ♪", "green"),
        paint("  _/\\___/\\____/\\____/\\____/\\____/\\____/\\___", "snow"),
        paint("       tap tap!     toys on the march     tap tap!", "gold"),
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l")
        step = 0
        while True:
            sys.stdout.write("\033[H\033[2J" + frame(step) + "\n")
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
