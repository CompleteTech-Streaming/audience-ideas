"""A cat asleep on a warm radiator while snow falls outside the window.

    python3 main.py          animation, Ctrl+C ends it
    python3 main.py --once   one picture in colour
"""
import argparse
import math
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
ONCE_FRAME = 45  # a pleasing moment: snow mid-fall, a z floating up

# Window: outer frame runs from WIN_L to WIN_R and WIN_T to WIN_B, inclusive.
WIN_L, WIN_T, WIN_R, WIN_B = 2, 0, 57, 7
BAR_X, BAR_Y = 29, 3          # the window's cross bars
DRIFT_Y = WIN_B - 1           # snow piled on the sill inside the glass
FALL_TOP, FALL_BOTTOM = WIN_T + 1, DRIFT_Y - 1  # rows where snow falls

# Radiator under the window.
RAD_X0, RAD_X1 = 14, 45
RAD_TOP = 13
CAT_X = 23                    # left edge of the cat, sitting on the radiator

# Colours (256-colour palette codes).
SNOW = "97"
FRAME = "33"
DRIFT = "97"
RAD_METAL = "38;5;250"
RAD_HOT = "38;5;166"
RAD_HOT_LOW = "38;5;130"
RAD_FOOT = "38;5;245"
HEAT = "38;5;215"
CAT = "38;5;208"
ZZZ = "38;5;117"

CAT_HEAD = ("   /\\_/\\", "  ( -.- )___")
CAT_BODY = ("  (_________)~", "  (__________)~")  # the loaf swells as the cat breathes
CAT_WIDTH = 16

FLAKE_COUNT = 26
_rng = random.Random(67)
FLAKES = [
    (_rng.uniform(4, 53), _rng.uniform(0, 5), _rng.uniform(0.12, 0.3),
     _rng.uniform(0, math.tau), _rng.choice("*+.·"))
    for _ in range(FLAKE_COUNT)
]


class Canvas:
    """A WIDTH by HEIGHT grid of (character, SGR colour code) cells."""

    def __init__(self):
        self.cells = [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, char, sgr=""):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            self.cells[y][x] = (char, sgr)

    def text(self, x, y, string, sgr=""):
        """Write text; spaces are transparent so the scene shows through."""
        for i, char in enumerate(string):
            if char != " ":
                self.put(x + i, y, char, sgr)


def snow_cells(t):
    """Where each snowflake is at frame t, as (x, y, char)."""
    span = FALL_BOTTOM - FALL_TOP + 1
    for x0, y0, speed, phase, char in FLAKES:
        x = round(x0 + math.sin(t * 0.08 + phase) * 1.5)
        x = min(max(x, WIN_L + 1), WIN_R - 1)
        y = FALL_TOP + int((y0 + t * speed) % span)
        yield x, y, char


def draw_window(c, t):
    for x, y, char in snow_cells(t):
        c.put(x, y, char, SNOW)

    c.text(WIN_L, WIN_T, "╔" + "═" * (WIN_R - WIN_L - 1) + "╗", FRAME)
    c.text(WIN_L, WIN_B, "╚" + "═" * (WIN_R - WIN_L - 1) + "╝", FRAME)
    for y in range(WIN_T + 1, WIN_B):
        c.put(WIN_L, y, "║", FRAME)
        c.put(WIN_R, y, "║", FRAME)

    # Cross bars: a horizontal sash and a vertical mullion.
    for x in range(WIN_L + 1, WIN_R):
        c.put(x, BAR_Y, "═", FRAME)
    for y in range(FALL_TOP, DRIFT_Y):
        c.put(BAR_X, y, "╬" if y == BAR_Y else "║", FRAME)
    c.put(WIN_L, BAR_Y, "╠", FRAME)
    c.put(WIN_R, BAR_Y, "╣", FRAME)
    c.put(BAR_X, WIN_T, "╦", FRAME)

    # Drifted snow on the sill.
    for x in range(WIN_L + 1, WIN_R):
        c.put(x, DRIFT_Y, "▂▃▄▃▂▁▃"[x % 7], DRIFT)


def draw_radiator(c):
    c.text(RAD_X0, RAD_TOP, "▄" * (RAD_X1 - RAD_X0 + 1), RAD_METAL)
    for x in range(RAD_X0, RAD_X1 + 1):
        fin = "▌" if (x - RAD_X0) % 4 == 3 else "█"
        c.put(x, RAD_TOP + 1, fin, RAD_HOT)
        c.put(x, RAD_TOP + 2, fin, RAD_HOT_LOW)
    c.text(RAD_X0 + 1, RAD_TOP + 3, "▀" * (RAD_X1 - RAD_X0 - 1), RAD_FOOT)
    c.put(RAD_X0 + 2, RAD_TOP + 4, "▀", RAD_FOOT)
    c.put(RAD_X1 - 2, RAD_TOP + 4, "▀", RAD_FOOT)


def draw_heat(c, t):
    """Shimmer rising off the hot metal, either side of the cat."""
    cat_right = CAT_X + CAT_WIDTH
    for x in range(RAD_X0, RAD_X1 + 1):
        if CAT_X - 1 <= x <= cat_right:
            continue
        if (x + t // 3) % 4 == 0:
            c.put(x, RAD_TOP - 1, "~", HEAT)


def draw_cat(c, t):
    breath = (t // 12) % 2
    c.text(CAT_X, RAD_TOP - 3, CAT_HEAD[0], CAT)
    c.text(CAT_X, RAD_TOP - 2, CAT_HEAD[1], CAT)
    c.text(CAT_X, RAD_TOP - 1, CAT_BODY[breath], CAT)


def draw_zs(c, t):
    """A little 'z' drifting up from the sleeping cat."""
    rise = (t // 10) % 2           # 0: sits at row 9, 1: one row higher
    letter = "z" if (t // 20) % 2 == 0 else "Z"
    c.text(CAT_X + 12 + rise, RAD_TOP - 4 - rise, letter, ZZZ)


def scene(t):
    c = Canvas()
    draw_window(c, t)
    draw_radiator(c)
    draw_heat(c, t)
    draw_cat(c, t)
    draw_zs(c, t)
    return c


def to_lines(c, color=True):
    """Turn a canvas into text lines, with ANSI colour if asked."""
    lines = []
    for row in c.cells:
        parts, current = [], ""
        for char, sgr in row:
            if color and sgr != current:
                parts.append(f"\x1b[0;{sgr}m" if sgr else RESET)
                current = sgr
            parts.append(char)
        if color and current:
            parts.append(RESET)
        lines.append("".join(parts))
    return lines


def play(out=sys.stdout, fps=8):
    """Animate until Ctrl+C, then put the cursor back and return."""
    out.write("\x1b[?25l\x1b[2J")
    out.flush()
    t = 0
    try:
        while True:
            out.write("\x1b[H" + "\n".join(to_lines(scene(t))))
            out.flush()
            time.sleep(1 / fps)
            t += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\x1b[?25h\n")
        out.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="A cat asleep on a warm radiator while snow falls outside.")
    parser.add_argument("--once", action="store_true",
                        help="print one picture and exit")
    args = parser.parse_args(argv)
    if args.once:
        sys.stdout.write("\n".join(to_lines(scene(ONCE_FRAME))) + "\n")
        return 0
    play()
    return 0


if __name__ == "__main__":
    sys.exit(main())
