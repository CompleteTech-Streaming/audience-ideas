#!/usr/bin/env python3
"""A little cocoa stall in the snow."""
import argparse
import sys
import time

RESET = "\033[0m"
SKY = "\033[38;5;153m"
SNOW = "\033[38;5;231m"
WOOD = "\033[38;5;173m"
RED = "\033[38;5;167m"
GOLD = "\033[38;5;221m"
STEAM = "\033[38;5;255m"


def paint(text, colour):
    return colour + text + RESET


def picture(frame=0):
    """Return one complete, bounded picture; frame changes steam and snow."""
    flakes = ("    *          .                         *       .",
              " .        *                         .         *")
    steam = ("(  )", " ) (", "(   )", " ( )")
    lines = [
        paint(flakes[frame % 2], SKY),
        paint("                  .      *       .", SKY),
        paint("             /\\  /\\  /\\  /\\  /\\", RED),
        paint("            /__\\/__\\/__\\/__\\/__\\", RED),
        paint("            |  ", WOOD) + paint("  H O T   C O C O A  ", GOLD) + paint(" |", WOOD),
        paint("            |-----------------------|", WOOD),
        paint("            |", WOOD) + paint("  *            ", GOLD) + paint(f"{steam[frame % 4]:<5}", STEAM) + paint("   |", WOOD),
        paint("            |", WOOD) + paint("  .-.          ", GOLD) + paint("  ___", SNOW) + paint("   |", WOOD),
        paint("            |", WOOD) + paint("  | |]         ", GOLD) + paint(" /   \\_", SNOW) + paint(" |", WOOD),
        paint("            |", WOOD) + paint("  '-'          ", GOLD) + paint("|     _)", SNOW) + paint("|", WOOD),
        paint("            |", WOOD) + paint("   ~           ", GOLD) + paint(" \\___/", SNOW) + paint("  |", WOOD),
        paint("          __|_______________________|__", WOOD),
        paint("         /_____________________________\\", WOOD),
        paint("           |  []  []  []  []  []  [] |", WOOD),
        paint("     .  *  |_________________________|   *   .", SNOW),
        paint("  _/\\______/¯\\_________/\\______/\\________/\\_", SNOW),
        paint("                Warm wishes!", GOLD),
    ]
    return "\n".join(lines)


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
