"""A partridge in a pear tree, for a 60 by 18 terminal."""
import argparse
import math
import random
import signal
import sys
import time

WIDTH, HEIGHT = 60, 18
SCENE_ROWS = 16                  # the last two rows hold the song
PIXEL_ROWS = SCENE_ROWS * 2      # each character cell is two pixels tall

# xterm 256-colour numbers
SKY = (17, 17, 17, 18, 18, 19)
MOON, MOON_SHADE = 230, 187
SNOW, SNOW_SHADE = 255, 189
LEAF_DARK, LEAF, LEAF_LIGHT = 22, 28, 34
TRUNK, TRUNK_DARK = 94, 58
PEAR, PEAR_SHINE, PEAR_SHADE = 184, 229, 142
GOLD, RED, WHITE = 220, 196, 231

# Partridge, facing left. One letter is one pixel, "." is see-through.
PARTRIDGE = (
    ".....bbb.........",
    "....bbbbb........",
    "...wwkwwn........",
    ".rrwwwwnn........",
    "....kwwknn.......",
    ".....kkgnnnn.....",
    "....gggggnnnnnn..",
    "....ggggdddddnnnn",
    "....ggwtwtwtnnn..",
    ".....cwtwtwtcc...",
    "......cccccc.....",
    ".......r..r......",
)
FEATHERS = {"b": 130, "n": 137, "d": 94, "w": 231, "k": 16,
            "r": 202, "g": 110, "t": 166, "c": 180}
BIRD_X, BIRD_Y = 22, 8
EYE = (5, 2)                     # position of the eye inside the sprite

PEARS = ((13, 9), (19, 17), (43, 6), (46, 15), (17, 3), (38, 19))
PEAR_SHAPE = (".s.", ".y.", "hyy", "yyo")

CANOPY = ((30, 8, 13, 8), (18, 12, 10, 8), (42, 12, 10, 8),
          (23, 6, 9, 6), (38, 6, 9, 6), (26, 18, 12, 6), (37, 18, 11, 6))


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < PIXEL_ROWS:
        pixels[y][x] = colour


def draw_sky(pixels, frame):
    for y in range(PIXEL_ROWS):
        pixels[y] = [SKY[y * len(SKY) // PIXEL_ROWS]] * WIDTH
    stars = random.Random(12)
    for index in range(34):
        x, y = stars.randrange(WIDTH), stars.randrange(22)
        put(pixels, x, y, WHITE if (frame // 4 + index) % 7 else 103)
    for y in range(1, 10):
        for x in range(48, 58):
            if math.hypot(x - 52.5, y - 5) <= 4.2:
                if math.hypot(x - 50.5, y - 4) > 3.4:
                    put(pixels, x, y, MOON)


def draw_ground(pixels):
    for x in range(WIDTH):
        top = 28 + round(math.sin(x / 7) * 0.8)
        for y in range(top, PIXEL_ROWS):
            put(pixels, x, y, SNOW if y < top + 2 else SNOW_SHADE)


def draw_tree(pixels):
    for y in range(20, 30):
        half = 2 if y < 27 else y - 24
        for x in range(30 - half, 30 + half):
            put(pixels, x, y, TRUNK if x < 30 else TRUNK_DARK)
    speckle = random.Random(1)
    for y in range(PIXEL_ROWS):
        for x in range(WIDTH):
            inside = any(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
                         for cx, cy, rx, ry in CANOPY)
            roll = speckle.random()
            if not inside:
                continue
            light = (30 - x) / 30 + (12 - y) / 14 + roll - 0.5
            colour = LEAF_LIGHT if light > 0.45 else LEAF
            put(pixels, x, y, LEAF_DARK if light < -0.35 else colour)
    # The branch the partridge stands on.
    for x in range(17, 44):
        put(pixels, x, 20, TRUNK)
        if 21 < x < 39:
            put(pixels, x, 21, TRUNK_DARK)


def draw_pears(pixels):
    colours = {"s": TRUNK_DARK, "y": PEAR, "h": PEAR_SHINE, "o": PEAR_SHADE}
    for left, top in PEARS:
        for dy, row in enumerate(PEAR_SHAPE):
            for dx, mark in enumerate(row):
                if mark != ".":
                    put(pixels, left + dx, top + dy, colours[mark])


def draw_fallen_pear(pixels):
    for x, y, colour in ((45, 28, TRUNK_DARK), (45, 29, PEAR_SHINE),
                         (46, 29, PEAR), (44, 30, PEAR_SHINE), (45, 30, PEAR),
                         (46, 30, PEAR), (47, 30, PEAR_SHADE)):
        put(pixels, x, y, colour)


def is_blinking(frame):
    return frame % 30 in (24, 25)


def is_singing(frame):
    return frame % 50 < 28


def draw_partridge(pixels, frame):
    # A dark shadow around the bird keeps it clear of the leaves.
    leaves = (LEAF, LEAF_LIGHT)
    for dy, row in enumerate(PARTRIDGE):
        for dx, mark in enumerate(row):
            if mark == ".":
                continue
            for x, y in ((dx - 1, dy), (dx + 1, dy), (dx, dy - 1), (dx, dy + 1)):
                x, y = BIRD_X + x, BIRD_Y + y
                if pixels[y][x] in leaves:
                    pixels[y][x] = LEAF_DARK
    for dy, row in enumerate(PARTRIDGE):
        for dx, mark in enumerate(row):
            if mark == ".":
                continue
            if (dx, dy) == EYE and is_blinking(frame):
                mark = "n"
            put(pixels, BIRD_X + dx, BIRD_Y + dy, FEATHERS[mark])


def to_cells(pixels):
    """Pack two pixel rows into one row of (char, foreground, background)."""
    rows = []
    for y in range(0, PIXEL_ROWS, 2):
        row = []
        for top, bottom in zip(pixels[y], pixels[y + 1]):
            if top == bottom:
                row.append((" ", top, top))
            else:
                row.append(("▀", top, bottom))
        rows.append(row)
    return rows


def overlay(rows, x, y, char, colour):
    """Put a character on top of the scene, keeping the colour behind it."""
    if 0 <= x < WIDTH and 0 <= y < len(rows):
        rows[y][x] = (char, colour, rows[y][x][2])


def snowflakes(frame):
    """Where the falling flakes are. They wrap from the ground to the sky."""
    flakes = random.Random(25)
    places = []
    for _ in range(22):
        x, y = flakes.randrange(WIDTH), flakes.randrange(14)
        speed = flakes.choice((0.25, 0.35, 0.5))
        drift = math.sin(frame / 8 + x)
        places.append((int(x + drift) % WIDTH, int(y + frame * speed) % 14,
                       "•" if speed > 0.4 else "·"))
    return places


def render(frame):
    """Return the whole picture as 18 rows of 60 cells."""
    pixels = [[0] * WIDTH for _ in range(PIXEL_ROWS)]
    draw_sky(pixels, frame)
    draw_ground(pixels)
    draw_tree(pixels)
    draw_pears(pixels)
    draw_fallen_pear(pixels)
    draw_partridge(pixels, frame)
    rows = to_cells(pixels)

    for x, y, flake in snowflakes(frame):
        behind = rows[y][x]
        if behind[0] == " " and behind[2] in SKY:
            overlay(rows, x, y, flake, WHITE)
    if is_singing(frame):
        lift = frame // 4 % 2
        overlay(rows, 18, 4 - lift, "♪", GOLD)
        overlay(rows, 14, 3 + lift, "♫", WHITE)

    lines = (("On the first day of Christmas my true love gave to me", SNOW),
             ("✦  A partridge in a pear tree  ✦", GOLD))
    for text, colour in lines:
        row = [(" ", colour, SKY[0])] * WIDTH
        start = (WIDTH - len(text)) // 2
        for i, char in enumerate(text):
            row[start + i] = (char, RED if char == "✦" else colour, SKY[0])
        rows.append(row)
    return rows


def to_lines(rows):
    lines = []
    for row in rows:
        parts, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def animate(out):
    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            lines = to_lines(render(frame))
            out.write("".join(f"\x1b[{y};1H{line}"
                              for y, line in enumerate(lines, 1)))
            out.flush()
            time.sleep(0.12)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true",
                        help="print one picture and end")
    args = parser.parse_args(argv)
    if args.once:
        print("\n".join(to_lines(render(8))))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
