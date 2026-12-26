#!/usr/bin/env python3
"""A small, looping curling scene for a terminal."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
CYAN = "\033[36m"
BLUE = "\033[34m"
WHITE = "\033[97m"
YELLOW = "\033[33m"
BROWN = "\033[33m"
RED = "\033[31m"


def picture(stone_x=37):
    """Return a complete frame; stone_x is clamped to the ice."""
    stone_x = max(2, min(49, stone_x))
    lines = [
        f"{CYAN}       *       THE WINTER GAMES       *{RESET}",
        f"{WHITE}              W A L R U S   C U R L I N G{RESET}",
        f"{BLUE}  .  *      .       *        .        *       .{RESET}",
        "",
        f"{BROWN}         .-''''-.{RESET}                 {CYAN}  .-------.{RESET}",
        f"{BROWN}       .'  o  o  '.{RESET}               {CYAN} /  HOUSE  \\{RESET}",
        f"{BROWN}      /     ^      \\{RESET}              {CYAN}|  {RED}(  •  ){CYAN}  |{RESET}",
        f"{BROWN}     |   \\___/     |{RESET}              {CYAN} \\       /{RESET}",
        f"{BROWN}     |    | |      |{RESET}               {CYAN} '-----'{RESET}",
        f"{BROWN}      \\   V V     /{RESET}  {YELLOW}////{RESET}",
        f"{BROWN}    __/ '------' \\__{RESET}{YELLOW}//{RESET}",
        f"{BROWN}   (____/      \\____){RESET}{YELLOW}/{RESET}",
        f"{CYAN}  {'─' * 53}{RESET}",
        " " * stone_x + f"{RED}__{RESET}",
        " " * stone_x + f"{WHITE}(____){RESET}",
        f"{CYAN}  {'─' * 53}{RESET}",
        f"{WHITE}       Sweep, sweep!  A stone on its way...{RESET}",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one finished picture")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l")
        for x in itertools.cycle(range(25, 45)):
            sys.stdout.write("\033[H\033[2J" + picture(x) + "\n")
            sys.stdout.flush()
            time.sleep(0.16)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
