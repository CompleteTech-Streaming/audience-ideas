"""Four tiny competitors take their bobsled down a snowy run."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
CYAN = "\033[36m"
WHITE = "\033[97m"
BLUE = "\033[94m"
RED = "\033[91m"
YELLOW = "\033[93m"


def frame(step=0):
    """Return one bounded, coloured picture; step moves the snow."""
    flakes = [
        "   *       .          *             .         *",
        "       .        *          .    *          .",
        " *          .       *              .    *",
        "     .   *             .      *           .",
    ]
    lines = [
        (CYAN, "             THE WINTER GAMES"),
        (WHITE, flakes[step % len(flakes)]),
        (BLUE, "       /\\                 /\\          /\\"),
        (BLUE, "  /\\ /  \\      /\\      /  \\   /\\  /  \\"),
        (WHITE, " /  V    \\    /  \\    /    \\/  \\/    \\"),
        (CYAN, "   -  -             READY, SET, SQUEAK!"),
        (YELLOW, "          _   _    _   _    _   _    _   _"),
        (WHITE, "         (o\\_/o) (o\\_/o) (o\\_/o) (o\\_/o)"),
        (WHITE, "          (•ᴥ•)   (•ᴥ•)   (•ᴥ•)   (•ᴥ•)"),
        (RED, "       ___/___\\____/___\\____/___\\____/___\\___"),
        (RED, "        \\          TEAM MOUSE  •  04          /"),
        (RED, "         \\___________________________________/"),
        (YELLOW, "           \\_______________________________/"),
        (CYAN, "  ___  ~~~~~~  ~~~~~~  ~~~~~~  ~~~~~~  ~~~~~~"),
        (WHITE, "   .     *       .        *       .       *"),
        (CYAN, "              SQUEAK TO THE FINISH!"),
    ]
    return "\n".join(colour + line + RESET for colour, line in lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        for step in itertools.count():
            sys.stdout.write("\033[H" + frame(step))
            sys.stdout.flush()
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
