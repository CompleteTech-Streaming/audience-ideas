"""A little cup of Christmas warmth, drawn with ANSI colours."""
import argparse
import sys
import time

RESET = "\033[0m"
PINK = "\033[38;5;217m"
CREAM = "\033[38;5;230m"
RED = "\033[38;5;167m"
BROWN = "\033[38;5;137m"
GOLD = "\033[38;5;222m"
DIM = "\033[38;5;108m"


def picture(frame=0):
    """Return a complete, 60-column by 18-row-safe picture."""
    hearts = [
        ("             ♥   ♥", "              ♥ ♥", "               ♥"),
        ("                ♥   ♥", "                 ♥ ♥", "                  ♥"),
        ("           ♥   ♥", "            ♥ ♥", "             ♥"),
    ]
    h = hearts[frame % len(hearts)]
    lines = [
        (GOLD,  "              *  A CUP OF CHEER  *"),
        (DIM,   "          ·                        ·"),
        (PINK,  h[0]),
        (PINK,  h[1]),
        (PINK,  h[2]),
        (CREAM, "                )    ("),
        (CREAM, "               (      )"),
        (CREAM, "                )    ("),
        (BROWN, "          .-----------------."),
        (BROWN, "         /  ~ o ~ o ~ o ~   \\"),
        (RED,   "        |                     |___"),
        (RED,   "        |        ♥   ♥        |   \\"),
        (RED,   "        |         ♥ ♥         |   |"),
        (RED,   "        |          ♥          |___/"),
        (RED,   "         \\                   /"),
        (RED,   "          '-----------------'"),
        (GOLD,  "        ───────────────────────"),
        (CREAM, "            warm wishes to you"),
    ]
    return "\n".join(colour + line + RESET for colour, line in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        frame = 0
        while True:
            sys.stdout.write("\033[H" + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.65)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
