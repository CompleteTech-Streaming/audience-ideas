"""A little arctic piano recital for the terminal."""
import argparse
import sys
import time

RESET = "\033[0m"
CYAN = "\033[96m"
BLUE = "\033[94m"
WHITE = "\033[97m"
BROWN = "\033[33m"
PINK = "\033[95m"


def picture(frame=0):
    """Return a complete, colored picture; frame changes the music."""
    notes = ("  ♪      ♫", "    ♫      ♪", " ♪      ♪  ")[frame % 3]
    lines = [
        (CYAN, "             *       .          *"),
        (CYAN, "      .                .              *"),
        (PINK, "                            " + notes),
        (BROWN, "             .-''''-.") ,
        (BROWN, "           .'  o  o  '."),
        (BROWN, "          /     ^      \\"),
        (BROWN, "       --|--\\  ___  /--|--"),
        (BROWN, "       --|-- '.___.' --|--"),
        (WHITE, "          \\   |   |   /"),
        (BROWN, "        ___'._|___|_.'___     "),
        (BROWN, "      /                   \\    .--------."),
        (BROWN, "     /  .---.      .---.  \\___| ♫      |"),
        (BROWN, "     \\_/     \\____/     \\____|_|_|_|_|_|"),
        (WHITE, "       \\_________________/     /_/  \\_\\"),
        (WHITE, "    ___/______________________________\\___"),
        (CYAN, "   \\          ICE FLOE RECITAL           /"),
        (CYAN, "~~~~\\___________________________________/~~~~"),
        (BLUE, "  ~       ~          ~          ~       ~"),
    ]
    return "\n".join(color + line + RESET for color, line in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        frame = 0
        while True:
            sys.stdout.write("\033[H" + picture(frame) + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
