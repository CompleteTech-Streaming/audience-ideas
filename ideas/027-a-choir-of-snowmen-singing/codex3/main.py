#!/usr/bin/env python3
"""A little winter carol, drawn with ANSI colours."""
import argparse
import sys
import time

RESET = "\033[0m"
BLUE = "\033[38;5;110m"
WHITE = "\033[38;5;255m"
GOLD = "\033[38;5;221m"
RED = "\033[38;5;174m"
CYAN = "\033[38;5;153m"


def frame(tick=0):
    """Return a complete frame; each line is at most 60 columns wide."""
    snow = ("  .       *             .          *       .",
            "       .          *          .          .     *",
            " *          .          *           .         .")
    mouth = ("o", "O", "o", "-")[tick % 4]
    note = ("♪", "♫", "♪", "♫")[tick % 4]
    lines = [
        BLUE + "     *          .             .        *" + RESET,
        BLUE + snow[tick % len(snow)] + RESET,
        GOLD + "                                      .-*-.",
        GOLD + "                                     /  ✦  \\",
        GOLD + "                                     |     |",
        GOLD + "                                  .--'-----'--.",
        GOLD + "                                  \\   | |   /",
        BLUE + "       " + note + "       " + note + "       " + note + GOLD + "          | |",
        WHITE + "      _===_     _===_     _===_" + GOLD + "        | |",
        WHITE + "      (• •)>    (• •)>    (• •)>" + GOLD + "        | |",
        WHITE + "      ( " + mouth + " )     ( " + mouth + " )     ( " + mouth + " )" + GOLD + "        | |",
        RED +   "     /|###|\\   /|###|\\   /|###|\\" + GOLD + "       | |",
        WHITE + "    / ( • ) \\ / ( • ) \\ / ( • ) \\" + GOLD + "      | |",
        WHITE + "      ( • )     ( • )     ( • )" + GOLD + "        | |",
        CYAN +  "    __(_____)___(_____)___(_____)______|_|____",
        BLUE +  "       ~       SNOWFALL SERENADE       ~",
        BLUE +  "  *       .        *         .        *       .",
    ]
    return "\n".join(line + RESET for line in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l")
        tick = 0
        while True:
            sys.stdout.write("\033[H" + frame(tick) + "\033[J")
            sys.stdout.flush()
            tick += 1
            time.sleep(0.55)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
