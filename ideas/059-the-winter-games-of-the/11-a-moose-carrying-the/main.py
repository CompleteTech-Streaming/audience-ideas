#!/usr/bin/env python3
"""A small winter torch relay, drawn with ANSI terminal colours."""
import argparse
import sys
import time

RESET = "\033[0m"
SKY = "\033[38;5;117m"
SNOW = "\033[38;5;195m"
MOOSE = "\033[38;5;180m"
GOLD = "\033[38;5;220m"
FLAME = "\033[38;5;208m"
DIM = "\033[38;5;67m"


def paint(text, colour):
    return colour + text + RESET


def frame(step=0):
    """Return a complete 60-column by 18-row-or-smaller picture."""
    stars = [
        "     .              *                  .          *",
        "        *                 .         *                .",
        "   .              *              .           *",
    ]
    fire = ["   (  )", "   ) (", "   ( ) "][step % 3]
    lines = [
        paint("  ✦  T H E  W I N T E R  G A M E S  ✦", SKY),
        paint(stars[step % len(stars)], DIM),
        paint("                                      .  *", DIM) + paint(fire, FLAME),
        paint(r"    /\        /\            /\              ", DIM) + paint("  \\|/", GOLD),
        paint("       \\   / \\_/ \\   /", MOOSE) + paint("                    ", DIM) + paint(" [===]", GOLD),
        paint("        \\_/       \\_/", MOOSE) + paint("                     ", DIM) + paint("  | |", GOLD),
        paint("         \\  .   .  /", MOOSE) + paint("                      ", DIM) + paint("  | |", GOLD),
        paint("          \\   ^   /", MOOSE) + paint("                       ", DIM) + paint("  | |", GOLD),
        paint("           |  _  |", MOOSE) + paint("≋≋", "\033[38;5;203m") + paint("______", MOOSE) + paint("                 ", DIM) + paint("  | |", GOLD),
        paint("           \\_____/        \\___", MOOSE) + paint("             ", DIM) + paint("  | |", GOLD),
        paint("             |              _ \\____________", MOOSE) + paint("| |", GOLD),
        paint("             |   /\\        / \\______________|/", MOOSE),
        paint("             |  /  \\      /", MOOSE),
        paint("             | |    |    |", MOOSE),
        paint("            _| |_  _| |__|_", MOOSE),
        paint("   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", SNOW),
        paint("             THE TORCH IS ON ITS WAY!", SKY),
        paint("       ❄       ❄         ❄          ❄       ❄", SNOW),
    ]
    return "\n".join(lines)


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
            sys.stdout.write("\033[H" + frame(step) + "\n")
            sys.stdout.flush()
            step += 1
            time.sleep(0.4)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
