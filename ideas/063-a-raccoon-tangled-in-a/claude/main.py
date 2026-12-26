#!/usr/bin/env python3
"""A raccoon tangled in a string of Christmas lights.

    python main.py          animate until Ctrl+C
    python main.py --once   print one coloured picture and stop
"""

import math
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
ONCE_FRAME = 5

ESC = "\033["
RESET = ESC + "0m"
BOLD = ESC + "1m"
BODY = ESC + "37m"  # light grey fur
MASK = ESC + "90m"  # bright black mask
EYE = ESC + "93m"  # bright yellow eyes
WIRE = ESC + "90m"  # the cable under the lights
WHITE = ESC + "97m"
RED = ESC + "91m"
GREEN = ESC + "92m"
YELLOW = ESC + "93m"
BLUE = ESC + "94m"
MAGENTA = ESC + "95m"
BULBS = [RED, GREEN, YELLOW, BLUE, MAGENTA]
HIDE_CURSOR = ESC + "?25l"
SHOW_CURSOR = ESC + "?25h"
CLEAR = ESC + "2J"

CAPTION = "Help! I'm stuck in the lights!"


def _pad(rows):
    width = max(len(r) for r in rows)
    return [r.ljust(width) for r in rows]


RACCOON = _pad([
    "   .-.       .-.   ",
    "  /   \\_____/   \\  ",
    " |  ##o#####o##  | ",
    " |  ###########  | ",
    "  \\   ##.#.##   /  ",
    "   '-.__  V __.-'  ",
    "       '-.__.-'     ",
])
RACCOON_W = len(RACCOON[0])
RACCOON_X = (WIDTH - RACCOON_W) // 2
RACCOON_Y = 4

PRESENT = _pad([
    "_#_",
    "|#|",
])

LOOP_STEPS = 48  # the lights wrapped round the raccoon
STAR_COUNT = 18


def _put(grid, x, y, ch, colour=""):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (ch, colour)


def _draw(grid, rows, x0, y0, colour_of):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != " ":
                _put(grid, x0 + dx, y0 + dy, ch, colour_of(ch))


def _raccoon_colour(ch):
    if ch == "o":
        return EYE
    if ch == "#":
        return MASK
    return BODY


def _present_colour(ch):
    return YELLOW if ch == "#" else RED


def build_grid(frame):
    """Return the picture as HEIGHT rows of WIDTH (character, colour) cells."""
    grid = [[(" ", "")] * WIDTH for _ in range(HEIGHT)]

    # Snow on the ground.
    for x in range(WIDTH):
        _put(grid, x, HEIGHT - 1, "_", WHITE)
    snow = random.Random(3)
    for _ in range(40):
        _put(grid, snow.randrange(WIDTH), HEIGHT - 2, ".", WHITE)

    # The wave of lights across the room, behind the raccoon.
    phase = frame * 0.2
    wave = [(x, 7 + round(3 * math.sin(x * 0.25 + phase))) for x in range(WIDTH)]
    for x, y in wave:
        _put(grid, x, y, "~", WIRE)

    # A present by the raccoon.
    _draw(grid, PRESENT, 46, HEIGHT - 4, _present_colour)

    # The raccoon, with a ringed tail. Eyes close for a moment now and then.
    blink = frame % 24 < 2
    rows = [r.replace("o", "-") if blink else r for r in RACCOON]
    _draw(grid, rows, RACCOON_X, RACCOON_Y, _raccoon_colour)
    for i in range(6):
        ring = BODY if i % 2 == 0 else MASK
        _put(grid, RACCOON_X + RACCOON_W - 2 + i, RACCOON_Y + 5, "=", ring)

    # The loop of lights wrapped round the raccoon, in front of it.
    loop = []
    for i in range(LOOP_STEPS):
        a = 2 * math.pi * i / LOOP_STEPS
        loop.append((30 + round(21 * math.cos(a)), 8 + round(5 * math.sin(a))))
    for x, y in loop:
        _put(grid, x, y, "~", WIRE)

    def bulb(k, x, y):
        if (k * 7 + frame) % 11 == 0:
            _put(grid, x, y, "o", WIRE)  # a bulb that is off for a moment
        else:
            _put(grid, x, y, "*", BULBS[(k + frame // 3) % len(BULBS)])

    for x, y in wave:
        if x % 4 == 0:
            bulb(x // 4, x, y)
    for i, (x, y) in enumerate(loop):
        if i % 3 == 0:
            bulb(20 + i // 3, x, y)

    # Caption across the top.
    cx = (WIDTH - len(CAPTION)) // 2
    for i, ch in enumerate(CAPTION):
        _put(grid, cx + i, 0, ch, BOLD + YELLOW)

    # Twinkling stars, only in empty sky.
    sky = random.Random(11)
    for i in range(STAR_COUNT):
        x, y = sky.randrange(WIDTH), sky.randrange(1, HEIGHT - 4)
        if grid[y][x][0] == " ":
            if (frame + i) % 6 < 3:
                _put(grid, x, y, "*", WHITE)
            else:
                _put(grid, x, y, "+", BLUE)

    return grid


def plain_lines(frame):
    return ["".join(ch for ch, _ in row) for row in build_grid(frame)]


def frame_lines(frame):
    """The picture as coloured ANSI lines, each WIDTH characters wide."""
    lines = []
    for row in build_grid(frame):
        out = []
        current = None
        for ch, colour in row:
            if colour != current:
                out.append(RESET + colour)
                current = colour
            out.append(ch)
        out.append(RESET)
        lines.append("".join(out))
    return lines


def screen(frame):
    """Draw a frame in place, one row at a time, so the terminal never wraps."""
    return "".join(f"{ESC}{r + 1};1H{line}" for r, line in enumerate(frame_lines(frame)))


def animate(out, frames=None, delay=0.12):
    out.write(HIDE_CURSOR + CLEAR)
    frame = 0
    try:
        while frames is None or frame < frames:
            out.write(screen(frame))
            out.flush()
            time.sleep(delay)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + f"{ESC}{HEIGHT + 1};1H")
        out.flush()


def main(argv=None, out=None):
    argv = sys.argv[1:] if argv is None else argv
    out = sys.stdout if out is None else out
    if argv == ["--once"]:
        out.write("\n".join(frame_lines(ONCE_FRAME)) + "\n")
        out.flush()
        return 0
    if argv:
        out.write("usage: main.py [--once]\n")
        return 2
    animate(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
