#!/usr/bin/env python3
"""A parade of small flags marching through the snow.

    main.py          the animation, Ctrl+C ends it
    main.py --once   one finished picture, then the program ends
"""
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
GROUND_ROW = 13            # first row of snow on the ground
POLE_TOP = 7               # top of each flag pole
FLAG_COLOURS = (31, 32, 33, 34, 35, 36)   # red, green, yellow, blue, magenta, cyan
FLAG_COUNT = 6
PARADE_SPACING = 11        # columns between poles
FLAKE_COUNT = 28
FPS = 8
ONCE_FRAME = 30            # which frame --once prints

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CURSOR_HOME = "\x1b[H"
CLEAR_SCREEN = "\x1b[2J"
RESET = "\x1b[0m"
WHITE_BRIGHT = 97
WHITE = 37
TITLE = 93

SKY_ROWS = GROUND_ROW - 1  # snow falls in rows 0 .. SKY_ROWS-1
PARADE_PERIOD = WIDTH + PARADE_SPACING


def _make_flakes():
    rng = random.Random(59)
    flakes = []
    for _ in range(FLAKE_COUNT):
        x0 = rng.randrange(WIDTH)
        y0 = rng.randrange(SKY_ROWS)
        speed = rng.choice((1, 2, 3))      # frames per row fallen
        char = rng.choice("*+.")
        drift = rng.randrange(4)
        flakes.append((x0, y0, speed, char, drift))
    return tuple(flakes)


FLAKES = _make_flakes()


def _put(grid, x, y, char, colour=None):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (char, colour)


def _draw_ground(grid):
    for x in range(WIDTH):
        _put(grid, x, GROUND_ROW, "\u2581", WHITE_BRIGHT)
    for y in range(GROUND_ROW + 1, HEIGHT):
        for x in range(WIDTH):
            if (x * 7 + y * 3) % 13 == 0:
                _put(grid, x, y, "\u00b7", WHITE_BRIGHT)


def _draw_snow(grid, f):
    for x0, y0, speed, char, drift in FLAKES:
        y = (y0 + f // speed) % SKY_ROWS
        x = (x0 + (f // 4 + drift) % 3 - 1) % WIDTH
        colour = WHITE_BRIGHT if char == "*" else WHITE
        _put(grid, x, y, char, colour)


def _draw_parade(grid, f):
    for i in range(FLAG_COUNT):
        x = (i * PARADE_SPACING + f // 2) % PARADE_PERIOD - PARADE_SPACING // 2
        colour = FLAG_COLOURS[i % len(FLAG_COLOURS)]
        for y in range(POLE_TOP, GROUND_ROW - 1):
            _put(grid, x, y, "\u2502", WHITE)
        # A small snow mound holds each pole up.
        for dx in (-1, 0, 1):
            _put(grid, x + dx, GROUND_ROW - 1, "\u2584", WHITE_BRIGHT)
        # The flag flutters: its longer edge swaps between the two rows.
        if (f // 3 + i) % 2 == 0:
            rows = ("\u25b6\u25b6", "\u25b6")
        else:
            rows = ("\u25b6", "\u25b6\u25b6")
        for dy, text in enumerate(rows):
            for dx, char in enumerate(text):
                _put(grid, x + 1 + dx, POLE_TOP + dy, char, colour)


def _draw_title(grid):
    text = "~ a parade of small flags ~"
    start = (WIDTH - len(text)) // 2
    for i, char in enumerate(text):
        _put(grid, start + i, 0, char, TITLE)


def frame(f):
    """Return the picture for frame number f as a HEIGHT x WIDTH grid of (char, colour)."""
    grid = [[(" ", None)] * WIDTH for _ in range(HEIGHT)]
    _draw_ground(grid)
    _draw_snow(grid, f)
    _draw_parade(grid, f)
    _draw_title(grid)
    return grid


def to_text(grid, colour=True):
    """Turn a grid into a list of text lines, with ANSI colour codes if asked."""
    lines = []
    for row in grid:
        parts = []
        current = None
        for char, code in row:
            if colour and code != current:
                parts.append(RESET if code is None else "\x1b[%dm" % code)
                current = code
            parts.append(char)
        if colour and current is not None:
            parts.append(RESET)
        lines.append("".join(parts))
    return lines


def animate(out, frames=None, fps=FPS, sleep=time.sleep):
    """Draw the parade frame after frame. With frames=None it runs until interrupted."""
    out.write(HIDE_CURSOR + CLEAR_SCREEN)
    try:
        f = 0
        while frames is None or f < frames:
            out.write(CURSOR_HOME + "\n".join(to_text(frame(f))) + RESET)
            out.flush()
            sleep(1 / fps)
            f += 1
    finally:
        out.write(SHOW_CURSOR + RESET + "\n")
        out.flush()


def main(argv=None, out=None, sleep=time.sleep):
    args = list(sys.argv[1:] if argv is None else argv)
    out = sys.stdout if out is None else out
    try:
        if "--once" in args:
            out.write("\n".join(to_text(frame(ONCE_FRAME))) + "\n")
            out.flush()
        else:
            animate(out, sleep=sleep)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
