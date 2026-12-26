#!/usr/bin/env python3
"""Four little singers share a telephone line."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
SKY = "\033[38;5;117m"
GOLD = "\033[38;5;220m"
BIRD = "\033[38;5;217m"
WIRE = "\033[38;5;250m"
SNOW = "\033[38;5;255m"


def picture(frame=0):
    """Return one complete, coloured picture, without terminal controls."""
    calls = [
        "      ♪          ♫             ♪          ♫",
        "        ♫          ♪         ♫          ♪",
    ]
    rows = [
        (SKY, "              FOUR CALLING BIRDS"),
        (SKY, "       *                                  *"),
        (GOLD, calls[frame % len(calls)]),
        (SKY, "   *                                          *"),
        (BIRD, "       __         __         __         __"),
        (BIRD, "   ___(o >    ___(o >    ___(o >    ___(o >"),
        (BIRD, "   \\ <_. )   \\ <_. )   \\ <_. )   \\ <_. )"),
        (BIRD, "    `---'     `---'     `---'     `---'"),
        (GOLD, "      ||        ||        ||        ||"),
        (WIRE, " -+===++========++========++========++===========+-"),
        (WIRE, r"  |  \                                          /  |"),
        (WIRE, r"  |   \                                        /   |"),
        (SNOW, " _|_      .       *        .       *          . _|_"),
        (SNOW, r"     ~~~       ~~~~~      /\       ~~~~~"),
        (SKY, "           a little song across the snow"),
    ]
    return "\n".join(colour + line + RESET for colour, line in rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return

    try:
        sys.stdout.write("\033[?25l\033[2J")
        for frame in itertools.count():
            sys.stdout.write("\033[H" + picture(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.6)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
