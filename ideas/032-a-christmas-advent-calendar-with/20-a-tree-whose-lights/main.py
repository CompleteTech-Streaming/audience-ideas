"""A little tree with a ribbon of chasing lights."""
import argparse
import sys
import time

RESET = "\033[0m"
GREEN = "\033[32m"
GOLD = "\033[93m"
DIM = "\033[2;37m"
BROWN = "\033[33m"
LIGHTS = ("\033[91m", "\033[93m", "\033[96m", "\033[95m")

# Each row of the tree is drawn separately so its lights can follow the
# ribbon from the top to the bottom, instead of all blinking together.
ROWS = [
    "             /\\             ",
    "            /..\\            ",
    "           /.*..\\           ",
    "          /......\\          ",
    "         /..*...*.\\         ",
    "        /..........\\        ",
    "       /.*...*...*..\\       ",
    "      /..............\\      ",
    "     /..*...*...*...*.\\     ",
    "    /..................\\    ",
    "   /.*...*...*...*...*..\\   ",
    "  /______________________\\  ",
]


def picture(frame=0):
    """Return one complete, coloured frame with no cursor controls."""
    lines = [
        DIM + "       ✦        WINTER WISHES        ✦" + RESET,
        "",
        GOLD + "                  ★" + RESET,
    ]
    light = 0
    for row in ROWS:
        pieces = ["    ", GREEN]
        for char in row:
            if char == "*":
                # A bright bulb travels down the string, leaving a soft trail.
                colour = LIGHTS[light % len(LIGHTS)] if (light - frame) % 5 < 2 else DIM
                pieces.extend((colour, "●", GREEN))
                light += 1
            else:
                pieces.append(char)
        pieces.append(RESET)
        lines.append("".join(pieces))
    lines.extend((BROWN + "                 ▐██▌" + RESET,
                  DIM + "          ❄  let it glow  ❄" + RESET,
                  DIM + "       ❄  ~ ~ ~ ~ ~ ~ ~  ❄" + RESET))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Watch the tree lights chase each other.")
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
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
            time.sleep(0.22)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
