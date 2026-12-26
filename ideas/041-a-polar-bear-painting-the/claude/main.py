"""A polar bear paints the northern lights with a big brush.

    python3 main.py           animation, Ctrl+C ends it
    python3 main.py --once    one finished picture
"""

import math
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
PAINT_SECONDS = 8.0   # how long the brush takes to sweep across the sky
HOLD_SECONDS = 4.0    # how long the finished sky shimmers before it starts again
CYCLE = PAINT_SECONDS + HOLD_SECONDS
FPS = 10

NIGHT = 17            # deep navy sky
SNOW = 255            # white
SNOW_SHADE = 252
EYE = 16              # black
BRISTLE = 180         # tan brush bristles
HANDLE = 94           # brown wooden handle
STAR = 250
# Aurora colours from the top of the curtain down to the bottom.
AURORA = [129, 93, 57, 51, 49, 48, 84]
AURORA_CHARS = ["░", "▒", "▓", "█", "█", "▓", "▒"]

# The bear sits on the ice at the bottom left. 'o' is an eye.
BEAR = [
    "   ▄▄▄▄▄   ",
    " ▄█▀▀▀▀▀█▄ ",
    " █ o   o █▄",
    " █   ▀   ██",
    " ▀█▄▄▄▄▄█▀ ",
    "  █▌   ▐█  ",
    "  ▀▀   ▀▀  ",
]
BEAR_X = 2
BEAR_Y = 8
PAW = (BEAR_X + 11, BEAR_Y + 3)  # the raised paw, just right of the bear

_rng = random.Random(2024)
STARS = [
    (_rng.randrange(WIDTH), _rng.randrange(0, 9), _rng.random() * math.tau)
    for _ in range(28)
]


def progress(t):
    """How far the brush has swept across the sky, from 0.0 to 1.0."""
    return min(1.0, (t % CYCLE) / PAINT_SECONDS)


def brush_visible(t):
    return (t % CYCLE) < PAINT_SECONDS


def aurora_top(x, t):
    return 4.0 + 1.5 * math.sin(x * 0.16 + t * 0.8) + 0.8 * math.sin(x * 0.05 - t * 0.4)


def aurora_thickness(x, t):
    return 5 + round(1.5 * math.sin(x * 0.3 - t * 0.7))


def ground_top(x):
    return 14 + round(math.sin(x * 0.12))


def _put(canvas, x, y, ch, fg, bg=NIGHT):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = (ch, fg, bg)


def _line(canvas, start, end, ch, fg):
    (x0, y0), (x1, y1) = start, end
    steps = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(steps + 1):
        x = round(x0 + (x1 - x0) * i / steps)
        y = round(y0 + (y1 - y0) * i / steps)
        _put(canvas, x, y, ch, fg)


def frame(t):
    """Return the HEIGHT rows of one picture at time t, as ANSI-coloured strings."""
    canvas = [[(" ", SNOW, NIGHT) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    for x, y, phase in STARS:
        twinkle = math.sin(t * 2.5 + phase)
        _put(canvas, x, y, "*" if twinkle > 0.3 else ".", STAR)

    head = progress(t) * (WIDTH - 1)
    for x in range(int(head) + 1):
        base = round(aurora_top(x, t))
        thick = aurora_thickness(x, t)
        for d in range(thick):
            idx = min(len(AURORA) - 1, d * len(AURORA) // thick)
            _put(canvas, x, base + d, AURORA_CHARS[idx], AURORA[idx])

    for x in range(WIDTH):
        top = ground_top(x)
        for y in range(top, HEIGHT):
            if y == top:
                _put(canvas, x, y, "▄", SNOW)
            else:
                _put(canvas, x, y, "█", SNOW_SHADE)

    # The brush paints at the sweep's head, then the bear holds it up beside itself.
    if brush_visible(t):
        hx = round(head)
        hy = round(aurora_top(hx, t)) + 1
    else:
        hx, hy = PAW[0] + 3, 1
    _line(canvas, PAW, (hx, hy + 2), "/" if hx > PAW[0] else "\\", HANDLE)
    for dx in (-1, 0, 1):
        for dy in (0, 1):
            _put(canvas, hx + dx, hy + dy, "▓", BRISTLE)

    for dy, line in enumerate(BEAR):
        for dx, ch in enumerate(line):
            if ch == " ":
                _put(canvas, BEAR_X + dx, BEAR_Y + dy, " ", SNOW, NIGHT)
            elif ch == "o":
                _put(canvas, BEAR_X + dx, BEAR_Y + dy, "o", EYE, SNOW)
            else:
                _put(canvas, BEAR_X + dx, BEAR_Y + dy, ch, SNOW)

    return [_render_row(row) for row in canvas]


def _render_row(row):
    out = []
    current = None
    for ch, fg, bg in row:
        if (fg, bg) != current:
            out.append(f"\033[38;5;{fg};48;5;{bg}m")
            current = (fg, bg)
        out.append(ch)
    out.append("\033[0m")
    return "".join(out)


def animate():
    out = sys.stdout
    start = time.monotonic()
    out.write("\033[?25l\033[2J")
    try:
        while True:
            t = time.monotonic() - start
            out.write("\033[H" + "\n".join(frame(t)))
            out.flush()
            time.sleep(1.0 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\033[0m\033[?25h\n")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        # Halfway through the hold: the sky is fully painted, the brush is down.
        print("\n".join(frame(PAINT_SECONDS + HOLD_SECONDS / 2)))
        return 0
    animate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
