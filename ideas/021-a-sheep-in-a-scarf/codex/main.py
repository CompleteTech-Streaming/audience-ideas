"""A small, snowy terminal scene."""
import argparse
import sys
import time

RESET = "\033[0m"
BLUE = "\033[38;5;153m"
WHITE = "\033[38;5;255m"
RED = "\033[38;5;203m"
GOLD = "\033[38;5;222m"
DIM = "\033[38;5;110m"


def paint(text, color):
    return color + text + RESET


def picture(count=1):
    """Return one complete frame, with snow drifting between frames."""
    snow = ["   *       .        *         .        *       .",
            "      .         *        .        *         .",
            "  .        *         .       *         .       *"]
    rows = [
        paint("             A LITTLE SNOWFALL", GOLD),
        paint(snow[count % 3], BLUE),
        paint(snow[(count + 1) % 3], BLUE),
        paint("                                *", BLUE),
        paint("           .-~~~~~-.          .", WHITE),
        paint("        .-(         )-.        " , WHITE) + paint("*", BLUE),
        paint("       (  ~  ~  ~      )_ /\\_/\\", WHITE),
        paint("        '-(         ).---( o.o )", WHITE),
        paint("           '-------'       /  ^  \\", WHITE),
        paint("            |     |       ", WHITE) + paint("==", RED) + paint("\\___/", WHITE),
        paint("            |     |        ", WHITE) + paint("||", RED),
        paint("           _|_   _|_       ", WHITE) + paint("||", RED),
        paint("      ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", DIM),
        "",
        paint("         Counting snowflakes: ", GOLD) + paint(str(count), WHITE),
        paint("              one flake at a time", DIM),
    ]
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l")
        count = 1
        while True:
            sys.stdout.write("\033[H\033[2J" + picture(count) + "\n")
            sys.stdout.flush()
            time.sleep(0.8)
            count += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[0m\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
