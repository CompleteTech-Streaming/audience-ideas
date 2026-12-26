"""A candy cane forest swaying in the wind.

Red-and-white candy canes stand in the snow under a dusky sky. Three rows of
canes sit at different distances: the close ones are bigger and sway more.
A gust rolls left to right through the forest, bending each cane tip, while
snowflakes drift down behind them. Press Ctrl+C to stop.

    python3 main.py          animate (Ctrl+C ends it)
    python3 main.py --once   print one picture and stop
"""
import math
import random
import sys
import time

WIDTH, ROWS = 60, 18
BASE = 14              # row where the canes meet the snow
SNOW_TOP = 15          # first row of snow
DELAY = 0.1            # seconds per frame
ONCE_TIME = 2.4        # moment in the wind picked for --once
SKY_MID, SKY_LOW = 6, 11

RESET = "\x1b[0m"
HIDE, SHOW, HOME, CLEAR = "\x1b[?25l", "\x1b[?25h", "\x1b[H", "\x1b[2J"

RED, WHITE = 196, 231            # 256-colour codes for the stripes
SNOW, SNOW_SHADE = 255, 153
SKY_TOP_BG, SKY_MID_BG, SNOW_BG = 17, 18, 24

# (x, height, depth). Depth 0 is far away, 2 is closest.
CANES = [
    (1, 6, 0), (11, 7, 0), (21, 5, 0), (31, 8, 0), (41, 6, 0), (51, 7, 0),
    (6, 9, 1), (27, 10, 1), (47, 8, 1),
    (16, 12, 2), (37, 11, 2), (52, 13, 2),
]
WIDTH_BY_DEPTH = {0: 2, 1: 2, 2: 3}
SWAY_BY_DEPTH = {0: 1.0, 1: 1.6, 2: 2.6}          # tip movement in columns
COLOURS_BY_DEPTH = {                              # (red, white) per depth
    0: (88, 250),
    1: (160, 252),
    2: (RED, WHITE),
}

FLAKE_COUNT = 28
_rng = random.Random(54)
FLAKES = [
    (_rng.randrange(WIDTH), _rng.randrange(SNOW_TOP),
     _rng.uniform(0.6, 1.4), _rng.uniform(0, math.tau), _rng.choice("*·"))
    for _ in range(FLAKE_COUNT)
]


def sky_bg(y):
    if y < SKY_MID:
        return SKY_TOP_BG
    if y < SKY_LOW:
        return SKY_MID_BG
    return SNOW_BG


def cane_offset(x0, depth, y, height, t):
    """Columns a cane at row y is pushed sideways by the wind at time t."""
    frac = (BASE - y) / height                 # 0 at the snow, 1 at the tip
    gust = math.sin(t * 1.5 - x0 * 0.22 + depth * 0.5)
    return round(SWAY_BY_DEPTH[depth] * frac ** 1.5 * gust)


def flake_cells(t):
    """Snowflakes as (x, y, glyph, colour), all in the sky."""
    cells = []
    for x0, y0, speed, phase, glyph in FLAKES:
        y = int((y0 + t * speed * 3) % SNOW_TOP)
        x = int(round(x0 + math.sin(t * 0.7 + phase) * 2)) % WIDTH
        cells.append((x, y, glyph, SNOW))
    return cells


def picture(t):
    """The scene at time t as a grid of (glyph, fg, bg) cells."""
    grid = [[(" ", None, sky_bg(y)) for _ in range(WIDTH)] for y in range(ROWS)]

    def put(x, y, glyph, fg):
        if 0 <= x < WIDTH and 0 <= y < ROWS:
            grid[y][x] = (glyph, fg, grid[y][x][2])

    for x, y, glyph, fg in flake_cells(t):
        if grid[y][x][0] == " ":
            put(x, y, glyph, fg)

    for depth in (0, 1, 2):
        red, white = COLOURS_BY_DEPTH[depth]
        width = WIDTH_BY_DEPTH[depth]
        for x0, height, d in CANES:
            if d != depth:
                continue
            top = BASE - height
            for y in range(top, BASE):
                cx = x0 + cane_offset(x0, depth, y, height, t)
                for dx in range(width):
                    colour = red if ((y + dx) // 2) % 2 == 0 else white
                    put(cx + dx, y, "█", colour)
            # a hooked tip: an arch sitting just above the stalk
            tip = x0 + cane_offset(x0, depth, top, height, t)
            put(tip - 1, top - 1, "◜", red)
            put(tip + width - 1, top - 1, "◝", red)

    # snow: a lit top edge over a shaded drift (background is already snow-blue)
    for x in range(WIDTH):
        put(x, SNOW_TOP, "▄", SNOW)
        for y in range(SNOW_TOP + 1, ROWS):
            glyph, fg = ("▓", SNOW) if (x * 3 + y) % 7 == 0 else ("█", SNOW_SHADE)
            put(x, y, glyph, fg)
    return grid


def render_line(row):
    parts, current = [], None
    for glyph, fg, bg in row:
        if (fg, bg) != current:
            current = (fg, bg)
            parts.append(RESET + f"\x1b[48;5;{bg}m")
            parts.append(f"\x1b[38;5;{fg}m" if fg is not None else "\x1b[39m")
        parts.append(glyph)
    parts.append(RESET)
    return "".join(parts)


def frame_text(t):
    return "\n".join(render_line(row) for row in picture(t))


def animate(out, frames=None, sleep=time.sleep):
    """Draw the forest until Ctrl+C (or for `frames` frames, for tests)."""
    out.write(HIDE + CLEAR)
    try:
        i = 0
        while frames is None or i < frames:
            out.write(HOME + frame_text(i * DELAY))
            out.flush()
            sleep(DELAY)
            i += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW + "\n")
        out.flush()
    return 0


def main(argv=None, out=None):
    argv = sys.argv[1:] if argv is None else argv
    out = out or sys.stdout
    if "--once" in argv:
        out.write(frame_text(ONCE_TIME) + RESET + "\n")
        return 0
    return animate(out)


if __name__ == "__main__":
    sys.exit(main())
