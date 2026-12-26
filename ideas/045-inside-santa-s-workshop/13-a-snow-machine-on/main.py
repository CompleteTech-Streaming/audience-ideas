#!/usr/bin/env python3
"""A tiny rooftop snow machine, drawn with ANSI terminal colours."""
import argparse
import sys
import time

RESET = "\x1b[0m"
CYAN = "\x1b[96m"
WHITE = "\x1b[97m"
GOLD = "\x1b[93m"
RED = "\x1b[91m"
BLUE = "\x1b[94m"

# Each row is deliberately shorter than 60 columns, including the border.
SCENE = [
    "       *        .            .          *",
    "                    .      *        .",
    "       .      *                         .",
    "                            .       *",
    "              .       *             .",
    "                             __  /\\  .",
    "                         ___/  \\_\\> *",
    "                        /  SNOW   /|",
    "                       /_________/ |",
    "                        |  (o)  | /",
    "                 _______|_______|/______",
    "                /~~~~~~~~~~~~~~~~~~~~~~/\\",
    "               /______________________/  \\",
    "               |   []    WORKSHOP    | [] |",
    "               |  _||_     ___       |_||_|",
    "               |          |   |      |    |",
    "             __|__________|___|______|____|__",
    "                ~  snow made with cheer  ~",
]

# Snow is blown up and to the right of the nozzle.
FLAKES = [(31, 4), (35, 3), (39, 2), (43, 1), (47, 0),
          (36, 4), (41, 3), (46, 2), (51, 1), (53, 4)]


def render_frame(frame=0):
    rows = [list(row.ljust(56)) for row in SCENE]
    for index, (x, y) in enumerate(FLAKES):
        # Each flake shifts in a short loop without touching the machine.
        x = 31 + (x - 31 + frame * 2) % 24
        if rows[y][x] == " ":
            rows[y][x] = "*" if (index + frame) % 3 else "."
    colors = [BLUE] * 5 + [CYAN] * 6 + [WHITE, WHITE, RED, GOLD, RED, WHITE, CYAN]
    return "\n".join(color + "".join(row).rstrip() + RESET
                     for color, row in zip(colors, rows))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(render_frame())
        return
    try:
        sys.stdout.write("\x1b[2J\x1b[?25l")
        frame = 0
        while True:
            sys.stdout.write("\x1b[H" + render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
