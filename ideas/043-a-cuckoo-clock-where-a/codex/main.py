"""A tiny festive clock for a terminal."""
import argparse
from datetime import datetime
import sys
import time

RESET = "\033[0m"
GOLD = "\033[38;5;221m"
WOOD = "\033[38;5;173m"
SNOW = "\033[38;5;195m"
RED = "\033[38;5;203m"
GREEN = "\033[38;5;114m"


def picture(now, reindeer=False, sway=False):
    """Return a complete, bounded frame; now is the local wall clock."""
    door = ["          |  .-----.  |", "          |  |     |  |", "          |  |  *  |  |"]
    if reindeer:
        door = ["          |  \\  |  /  |", "          |   (o o)   |", "          |  / ᴥ \\   |"]
    pendulum = "              / O" if sway else "              O \\"
    lines = [
        SNOW + "       *        .       *        .",
        GOLD + "              /\\",
        WOOD + "             /  \\",
        WOOD + "            /____\\",
        WOOD + "          .-----------.",
        *(WOOD + line for line in door),
        WOOD + "          |-----------|",
        WOOD + "          | " + GOLD + "  .-12-.  " + WOOD + " |",
        WOOD + "          | " + GOLD + " 9 " + now.strftime('%H:%M') + " 3" + WOOD + " |",
        WOOD + "          | " + GOLD + "  '-6-'   " + WOOD + " |",
        WOOD + "          '----||-----'",
        GOLD + "               ||",
        GOLD + pendulum,
        GREEN + "     ~~~" + RED + " * " + GREEN + "~~~" + SNOW + "  snowy wishes  " + GREEN + "~~~" + RED + " *",
        SNOW + ("        A little hello on the hour!" if reindeer else "        Waiting for the next hello..."),
    ]
    return "\n".join(line + RESET for line in lines)


def main():
    parser = argparse.ArgumentParser(description="A reindeer cuckoo clock")
    parser.add_argument("--once", action="store_true", help="show one festive picture and exit")
    args = parser.parse_args()
    if args.once:
        print(picture(datetime.now(), reindeer=True))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        while True:
            now = datetime.now()
            sys.stdout.write("\033[H" + picture(now, reindeer=now.minute == 0 and now.second < 10, sway=now.second % 2 == 1) + "\033[J")
            sys.stdout.flush()
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
