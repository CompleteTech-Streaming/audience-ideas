"""A quiet winter reading spot, drawn with ANSI terminal colours."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
BLUE = "\033[38;5;110m"
ICE = "\033[38;5;153m"
WHITE = "\033[38;5;255m"
ORANGE = "\033[38;5;215m"
GOLD = "\033[38;5;222m"
DIM = "\033[38;5;67m"


def paint(colour, text):
    return colour + text + RESET


def picture(frame=0):
    """Return one complete scene; frame changes the glints in the ice."""
    glint = (" · ", " ✦ ", " · ", " * ")[frame % 4]
    rows = [
        [(DIM, "          .       *          .               *")],
        [(WHITE, "     *          A LITTLE WINTER STORY          .")],
        [(DIM, "  .        .                         .")],
        [(WHITE, "                        ________________")],
        [(WHITE, "                 ______/                \\____")],
        [(ICE, "                |  \\  ||  /  ||  \\  ||   |")],
        [(ICE, "                |  ||  ||  |  ||  ||  ||   |"), (DIM, "     .")],
        [(ICE, "                |  ||  "), (WHITE, glint), (ICE, "  ||  ||  ||   |")],
        [(ICE, "                |  ||  ||  |  ||  ||  ||   |")],
        [(ORANGE, "   /\\   /\\     "), (ICE, "|  ||  ||  |  ||  ||  ||   |")],
        [(ORANGE, "  /  \\_/  \\    "), (ICE, "|  ||  ||  |  ||  ||  ||   |")],
        [(ORANGE, " (  o   o  )    "), (ICE, "|  ||  ||  |  ||  ||  ||   |")],
        [(ORANGE, "  \\  \\_/  /     "), (ICE, "|__||__||__|__||__||__||___|")],
        [(ORANGE, "  /|\\___/|\\"), (GOLD, "  __/\\__"), (WHITE, "       ~ ~ ~ ~ ~ ~ ~")],
        [(ORANGE, " / |     | \\"), (GOLD, " /  \\/  \\"), (WHITE, "    ~   frozen pool   ~")],
        [(ORANGE, "(  |_____|  "), (GOLD, "\\___/\\___/"), (ORANGE, ")"), (WHITE, "      ~ ~ ~ ~ ~")],
        [(WHITE, "  ~~~~~~~  /\\__  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")],
        [(DIM, "          A warm tale on a cold, quiet night.")],
    ]
    return "\n".join("".join(paint(colour, text) for colour, text in row) for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[2J\033[?25l")
        for frame in itertools.count():
            sys.stdout.write("\033[H" + picture(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
