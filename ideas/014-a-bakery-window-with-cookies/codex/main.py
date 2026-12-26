"""A little bakery window, with a dance behind the glass."""
import argparse
import sys
import time

RESET = "\033[0m"
GOLD = "\033[38;5;221m"
CREAM = "\033[38;5;230m"
WOOD = "\033[38;5;137m"
COOKIE = "\033[38;5;215m"
SNOW = "\033[38;5;153m"
RED = "\033[38;5;174m"


def frame(step=0):
    """Return one complete, coloured picture; step cycles the dance."""
    poses = [
        ("  \\ (o.o) /  ", "    ( : )    ", "     / \\     "),
        ("    (o.o) /  ", "   <( : )    ", "    /  \\     "),
        ("  \\ (o.o)    ", "    ( : )>   ", "     /  \\    "),
        ("    (o.o)    ", "   / ( : ) \\ ", "    /   \\    "),
    ]
    left = poses[step % len(poses)]
    right = poses[(step + 2) % len(poses)]
    lines = [
        (SNOW,   "       *       .                 *       ."),
        (RED,    "    /\\ /\\ /\\ /\\ /\\ /\\ /\\ /\\ /\\ /\\ /\\"),
        (RED,    "   /__V__V__V__V__V__V__V__V__V__V__V__V__\\"),
        (GOLD,   "   |          THE DANCING CRUMB             |"),
        (WOOD,   "   +----------------------------------------+"),
        (WOOD,   "   |  . *       |               |      * .  |"),
        (CREAM,  "   |  Fresh     |   ~  ♪  ~     |   baked   |"),
        (WOOD,   "   |            |               |           |"),
        (COOKIE, ("   | " + left[0] + "     " + right[0]).ljust(44) + "|"),
        (COOKIE, ("   | " + left[1] + "     " + right[1]).ljust(44) + "|"),
        (COOKIE, ("   | " + left[2] + "     " + right[2]).ljust(44) + "|"),
        (WOOD,   "   |____________|_______________|___________|"),
        (GOLD,   "   |       ~  cookies on parade  ~          |"),
        (WOOD,   "   +========================================+"),
        (SNOW,   "      .      *          .       *       ."),
        (CREAM,  "             Warm wishes & sweet dances"),
    ]
    return "\n".join(colour + line + RESET for colour, line in lines)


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
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
