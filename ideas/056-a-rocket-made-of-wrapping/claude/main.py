"""A rocket wrapped in festive paper flies past the moon.

Run `python3 main.py` for the animation (Ctrl+C ends it).
Run `python3 main.py --once` for one finished picture.
Standard library only.
"""

import math
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
PERIOD = 9.0       # seconds for one flight across the sky
FRAME_TIME = 0.1   # about ten frames a second
ONCE_PROGRESS = 0.8  # where the rocket is in its flight for --once

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR = "\x1b[2J"
HOME = "\x1b[H"

MOON_X, MOON_Y, MOON_R = 44, 5, 4
CRATERS = ((-3, -1), (2, 1), (-1, 2), (4, -2))
STAR_COUNT = 22
ROCKET_START_X, ROCKET_SPAN = -17, 77
CAPTION = " Wrapping-paper rocket, past the moon"


def _make_stars():
    rng = random.Random(56)
    stars = []
    while len(stars) < STAR_COUNT:
        x = rng.randrange(WIDTH)
        y = rng.randrange(HEIGHT - 1)  # the bottom row is for the caption
        if abs(x - MOON_X) < 10 and abs(y - MOON_Y) < 6:
            continue
        stars.append((x, y, rng.random() * math.tau))
    return stars


STARS = _make_stars()


def new_grid():
    """A blank frame: a list of rows, each cell is (character, ANSI style)."""
    return [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]


def put(grid, x, y, ch, style=""):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (ch, style)


def rocket_position(t):
    """Return (x, y, progress) of the rocket's centre row at time t."""
    progress = (t % PERIOD) / PERIOD
    x = round(ROCKET_START_X + progress * ROCKET_SPAN)
    y = 13 + round(math.sin(t * 2.2))
    return x, y, progress


def draw_stars(grid, t):
    for x, y, phase in STARS:
        twinkle = math.sin(t * 2.0 + phase)
        if twinkle > 0.6:
            put(grid, x, y, "*", "1;97")
        elif twinkle > -0.3:
            put(grid, x, y, "+", "37")
        else:
            put(grid, x, y, ".", "90")


def draw_moon(grid):
    for dy in range(-MOON_R, MOON_R + 1):
        for dx in range(-2 * MOON_R, 2 * MOON_R + 1):
            # Characters are about twice as tall as they are wide, so x is halved.
            if (dx / 2) ** 2 + dy * dy <= MOON_R * MOON_R + 0.5:
                put(grid, MOON_X + dx, MOON_Y + dy, " ", "47")
    for dx, dy in CRATERS:
        put(grid, MOON_X + dx, MOON_Y + dy, " ", "100")
        put(grid, MOON_X + dx + 1, MOON_Y + dy, " ", "100")


def paper_cell(dx, dy):
    """The wrapping paper pattern: red paper, gold dots, green stripes, a gold ribbon."""
    if dx == 4:
        return " ", "43"          # ribbon band around the body
    if (dx + 2 * dy) % 5 == 0:
        return " ", "103"         # gold dot
    if (dx + dy) % 6 == 0:
        return " ", "42"          # green stripe
    return " ", "41"              # red paper


def draw_rocket(grid, x, y, t):
    flicker = int(t * 12)
    # Trail of confetti behind the rocket.
    for i in range(8):
        tx = x - 4 - i * 3 - (i % 3)
        ty = y + (i * 5) % 3 - 1
        if (i + flicker) % 2:
            put(grid, tx, ty, "*", "93")
        else:
            put(grid, tx, ty, ".", "97")
    # Flame out of the tail.
    for dx, dy in ((-1, 0), (-2, -1), (-2, 0), (-2, 1), (-3, -1), (-3, 0),
                   (-3, 1), (-4, 0), (-5, 0)):
        phase = (dx * 3 + dy + flicker) % 3
        if phase == 0:
            put(grid, x + dx, y + dy, "^", "1;93")
        elif phase == 1:
            put(grid, x + dx, y + dy, "^", "91")
        else:
            put(grid, x + dx, y + dy, "*", "1;97")
    # Body: 14 columns, tapering at the nose.
    for dx in range(0, 14):
        if dx == 13:
            rows = (0,)
        elif dx in (0, 11, 12):
            rows = (-1, 0, 1)
        else:
            rows = range(-2, 3)
        for dy in rows:
            ch, style = paper_cell(dx, dy)
            put(grid, x + dx, y + dy, ch, style)
    # Green tail fins, nose tip, porthole and bow.
    put(grid, x, y - 2, " ", "42")
    put(grid, x, y + 2, " ", "42")
    put(grid, x + 14, y, ">", "1;91")
    put(grid, x + 7, y, "o", "1;97;44")
    put(grid, x + 3, y - 3, "(", "1;93")
    put(grid, x + 4, y - 3, "@", "1;91")
    put(grid, x + 5, y - 3, ")", "1;93")


def build_frame(t):
    grid = new_grid()
    draw_stars(grid, t)
    draw_moon(grid)
    x, y, _ = rocket_position(t)
    draw_rocket(grid, x, y, t)
    for i, ch in enumerate(CAPTION[:WIDTH]):
        put(grid, i, HEIGHT - 1, ch, "93")
    return grid


def plain_lines(grid):
    return ["".join(ch for ch, _ in row) for row in grid]


def ansi_lines(grid):
    lines = []
    for row in grid:
        parts = []
        for ch, style in row:
            parts.append(RESET + (f"\x1b[{style}m" if style else "") + ch)
        parts.append(RESET)
        lines.append("".join(parts))
    return lines


def once_text():
    return "\n".join(ansi_lines(build_frame(PERIOD * ONCE_PROGRESS)))


def animate(out=None, frames=None, clock=time.monotonic, sleep=time.sleep):
    """Draw the flight until Ctrl+C (or for `frames` frames, used by tests)."""
    out = sys.stdout if out is None else out
    out.write(HIDE_CURSOR + CLEAR)
    start = clock()
    drawn = 0
    try:
        while frames is None or drawn < frames:
            t = clock() - start
            out.write(HOME + "\n".join(ansi_lines(build_frame(t))))
            out.flush()
            drawn += 1
            sleep(FRAME_TIME)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + "\nHappy holidays!\n")
        out.flush()
    return 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--once" in args:
        print(once_text())
        return 0
    return animate()


if __name__ == "__main__":
    raise SystemExit(main())
