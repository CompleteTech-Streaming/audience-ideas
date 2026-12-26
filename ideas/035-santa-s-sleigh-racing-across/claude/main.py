"""Santa's sleigh racing across a city skyline, drawn with text and ANSI colours.

    python3 main.py          the animation, Ctrl+C ends it
    python3 main.py --once   one picture, then the program ends
"""

import math
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
FRAME_SECONDS = 0.12
SEED = 35

RESET = "\x1b[0m"
COLOURS = {
    "R": "\x1b[91m",  # bright red
    "W": "\x1b[97m",  # bright white
    "Y": "\x1b[93m",  # bright yellow
    "B": "\x1b[33m",  # gold brown
    "K": "\x1b[90m",  # grey
    "L": "\x1b[34m",  # night blue
}

# A sprite is a list of rows. Each row is (characters, colour letters).
# A space in the characters is see-through; a space in the colours is the default colour.
SLEIGH = (
    ("  ▟██▙   ", "  RRRR   "),
    (" (◕‿◕)   ", " WWWWW   "),
    ("▐▓▓▓▓▓▓▓▌", "BBBBBBBBB"),
    ("╘═══════╛", "YYYYYYYYY"),
)
REINDEER_LEGS = (
    ("/|  |\\", "BB  BB"),
    ("\\|  |/", "BB  BB"),
)
REINDEER_BODY = (
    ("\\ /\\ /", "BBBBBB"),
    (" (oo) ", " BBRB "),
)
REINDEER_COUNT = 3
REINDEER_X = 11  # column of the first reindeer, measured from the sleigh's left edge
REINDEER_STEP = 7
TRAIN_WIDTH = REINDEER_X + REINDEER_STEP * (REINDEER_COUNT - 1) + len(REINDEER_BODY[0][0])
ONCE_TICK = TRAIN_WIDTH + 12  # the whole train is on screen at this tick

def blank_canvas():
    """A HEIGHT x WIDTH grid of (character, colour code) cells."""
    return [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]


def put(canvas, x, y, char, colour=""):
    if char != " " and 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = (char, COLOURS.get(colour, ""))


def put_sprite(canvas, sprite, x, y):
    for dy, (text, colours) in enumerate(sprite):
        for dx, char in enumerate(text):
            put(canvas, x + dx, y + dy, char, colours[dx])


def build_city(rng):
    """Return the city as a list of (x, y, character, colour) cells, sitting on the ground row."""
    ground = HEIGHT - 2
    cells = []
    x = 0
    while x < WIDTH:
        width = rng.randint(4, 8)
        height = rng.randint(3, 9)
        for dy in range(height):
            for dx in range(width):
                cells.append((x + dx, ground - dy, "▓", "L"))
        for dy in range(1, height - 1, 2):
            for dx in range(1, width - 1, 2):
                if rng.random() < 0.55:
                    cells.append((x + dx, ground - dy, "▪", "Y"))
        x += width + rng.randint(1, 2)
    return cells


def make_stars(rng):
    return [(rng.randrange(WIDTH), rng.randrange(1, 8)) for _ in range(22)]


CITY = build_city(random.Random(SEED))
STARS = make_stars(random.Random(SEED + 1))
MOON_X, MOON_Y = 52, 2


def sleigh_x(tick):
    """Left edge of the sleigh. The train enters from the left and leaves on the right."""
    return tick % (WIDTH + TRAIN_WIDTH) - TRAIN_WIDTH


def sleigh_y(tick):
    return 5 + round(1.2 * math.sin(tick / 4))


def draw_sky(canvas, tick):
    put(canvas, MOON_X, MOON_Y, "◐", "Y")
    for i, (x, y) in enumerate(STARS):
        twinkle = (tick // 3 + i) % 4 == 0
        put(canvas, x, y, "*" if twinkle else "·", "W" if twinkle else "K")
    for col, char in enumerate("HO HO HO!"):
        put(canvas, 1 + col, 0, char, "R")


def draw_snow(canvas, tick):
    for k in range(10):
        x = (k * 11 + tick * (k % 3 + 1)) % WIDTH
        y = (k * 7 + tick // 2) % (HEIGHT - 2)
        put(canvas, x, y, "•", "W")


def draw_city(canvas):
    for x, y, char, colour in CITY:
        put(canvas, x, y, char, colour)
    for x in range(WIDTH):
        put(canvas, x, HEIGHT - 1, "▄", "W")


def draw_sleigh(canvas, tick):
    x, y = sleigh_x(tick), sleigh_y(tick)
    for col in range(x + len(SLEIGH[0][0]), x + TRAIN_WIDTH):
        put(canvas, col, y + 2, "~", "Y")  # reins
    put_sprite(canvas, SLEIGH, x, y)
    legs = REINDEER_LEGS[(tick // 3) % 2]
    reindeer = tuple(REINDEER_BODY) + (legs,)
    for i in range(REINDEER_COUNT):
        put_sprite(canvas, reindeer, x + REINDEER_X + i * REINDEER_STEP, y + 1)


def draw_scene(tick):
    canvas = blank_canvas()
    draw_sky(canvas, tick)
    draw_snow(canvas, tick)
    draw_city(canvas)
    draw_sleigh(canvas, tick)
    return canvas


def render(canvas):
    lines = []
    for row in canvas:
        parts = []
        current = ""
        for char, colour in row:
            if colour != current:
                parts.append(RESET + colour)
                current = colour
            parts.append(char)
        parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def animate(out):
    out.write("\x1b[?25l\x1b[2J")  # hide the cursor and clear the screen
    out.flush()
    try:
        tick = 0
        while True:
            out.write("\x1b[H" + render(draw_scene(tick)))
            out.flush()
            time.sleep(FRAME_SECONDS)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\x1b[?25h\x1b[2J\x1b[HMerry Christmas!\n")
        out.flush()


def main(argv=None, out=None):
    argv = sys.argv[1:] if argv is None else argv
    out = sys.stdout if out is None else out
    if "--once" in argv:
        out.write(render(draw_scene(ONCE_TICK)) + "\n")
        out.flush()
        return 0
    animate(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
