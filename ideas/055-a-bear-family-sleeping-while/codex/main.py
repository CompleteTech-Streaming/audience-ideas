#!/usr/bin/env python3
"""A quiet winter night at a family of bears' den."""
import argparse
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
RESET = "\033[0m"
COLORS = {"sky": "\033[38;5;110m", "snow": "\033[38;5;255m",
          "earth": "\033[38;5;137m", "bear": "\033[38;5;180m",
          "warm": "\033[38;5;229m"}


def frame(tick=0):
    """Return a colored frame; tick controls snowfall and accumulation."""
    canvas = [[(" ", "sky") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                canvas[y][x + i] = (char, color)

    # Snowfall follows repeatable paths, so successive frames feel continuous.
    rng = random.Random(55)
    for _ in range(38):
        x, y, speed = rng.randrange(WIDTH), rng.randrange(13), rng.choice((1, 1, 2))
        y = (y + tick * speed) % 13
        x = (x + (y + tick) // 6) % WIDTH
        put(x, y, rng.choice(("·", "*", ".")), "snow")

    put(2, 1, "☾", "warm")
    put(36, 2, "a little winter hush", "sky")
    put(4, 4, "       _____________", "snow")
    put(4, 5, "    .-'             `-.", "earth")
    put(4, 6, "  .'                   `.", "earth")
    put(4, 7, " /                       \\", "earth")
    put(4, 8, "/     z Z                 \\", "earth")
    put(4, 9, "|   ʕ -ᴥ- ʔ     z         |", "bear")
    put(4, 10, "|  /       \\  ʕ -ᴥ- ʔ    |", "bear")
    put(4, 11, "| (  mama   )(  papa  )   |", "bear")
    put(4, 12, "|  `-------'  `------'    |", "bear")
    put(4, 13, "|      ʕ -ᴥ- ʔ  cub       |", "bear")
    put(4, 14, "|______(_____)____________|", "earth")
    put(0, 15, "_" * WIDTH, "snow")
    put(0, 16, " " * WIDTH, "snow")
    put(2, 16, "sleep tight, little family", "warm")
    put(0, 17, "·" * WIDTH, "sky")
    # A growing drift gathers to the right of the den.
    level = min(max(tick, 0) // 5, 3)
    for row in range(level + 1):
        y = 14 - row
        start = 39 + row * 4
        put(start, y, "❄" + "_" * (WIDTH - start - 1), "snow")
    return "\n".join("".join(COLORS[color] + char if i == 0 or color != line[i-1][1] else char
                             for i, (char, color) in enumerate(line)) + RESET
                     for line in canvas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one finished picture")
    args = parser.parse_args()
    if args.once:
        print(frame(15))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        tick = 0
        while True:
            sys.stdout.write("\033[H" + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
