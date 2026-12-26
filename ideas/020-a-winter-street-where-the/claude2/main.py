"""A winter street where the lamps switch on one after another."""
import math
import random
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2  # two pixels per character cell, drawn with half blocks

LAMPS = (6, 18, 30, 42, 54)
FIRST_ON, STEP, RAMP = 1.0, 1.2, 0.7
OFF_AT, OFF_FOR, PERIOD = 14.0, 2.0, 17.0
LANTERN_Y, GROUND_Y = 17, 30
ONCE_TIME = 10.0

# centre, roof top, wall colour: the houses stand between the lamps
HOUSES = (
    (0, 15, (58, 38, 58)),
    (12, 12, (40, 58, 86)),
    (24, 16, (86, 48, 48)),
    (36, 10, (40, 68, 66)),
    (48, 15, (66, 52, 86)),
    (60, 13, (58, 38, 58)),
)
HOUSE_WIDTH = 11
SNOW = (176, 190, 222)
WARM = (255, 184, 86)


def lamp_level(index, t):
    """Brightness of one lamp, 0 (dark) to 1 (fully lit), at time t."""
    t %= PERIOD
    since = t - (FIRST_ON + index * STEP)
    if since < 0:
        return 0.0
    level = min(1.0, since / RAMP)
    if 0.15 < since < 0.3:  # a little flicker as it catches
        level *= 0.3
    if t > OFF_AT:
        level *= max(0.0, 1 - (t - OFF_AT) / OFF_FOR)
    return level


def mix(a, b, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(int(x + (y - x) * amount) for x, y in zip(a, b))


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pixels[y][x] = colour


def draw_sky(pixels, t):
    for y in range(HEIGHT):
        colour = mix((8, 10, 32), (44, 48, 92), y / GROUND_Y)
        pixels[y] = [colour] * WIDTH
    rng = random.Random(7)
    for _ in range(34):
        x, y, phase = rng.randrange(WIDTH), rng.randrange(15), rng.random() * 6
        twinkle = 0.45 + 0.35 * math.sin(t * 2 + phase)
        put(pixels, x, y, mix(pixels[y][x], (255, 250, 225), twinkle))
    for y in range(1, 9):  # crescent moon
        for x in range(42, 51):
            if math.hypot(x - 45.5, y - 4.5) <= 3.8 and math.hypot(x - 47.5, y - 3.5) > 3.2:
                put(pixels, x, y, (250, 240, 196))


def draw_houses(pixels, t):
    for centre, top, wall in HOUSES:
        left, eaves = centre - HOUSE_WIDTH // 2, top + HOUSE_WIDTH // 2
        for y in range(top - 2, top + 3):  # chimney
            for x in (centre + 2, centre + 3):
                put(pixels, x, y, SNOW if y == top - 2 else (96, 62, 60))
        for y in range(top, GROUND_Y):
            half = y - top + 1 if y < eaves else HOUSE_WIDTH // 2
            for x in range(centre - half, centre + half + 1):
                roof = y < eaves and abs(x - centre) > half - 2
                put(pixels, x, y, SNOW if roof else wall)
        # windows light up once a lamp beside the house is on
        nearest = min(range(len(LAMPS)), key=lambda i: abs(LAMPS[i] - centre))
        glow = lamp_level(nearest, t - 0.6) if t % PERIOD > 0.6 else 0.0
        pane = mix((18, 22, 44), (255, 208, 112), glow)
        for wx in (left + 1, left + HOUSE_WIDTH - 3):
            for y in (22, 23):
                put(pixels, wx, y, pane)
                put(pixels, wx + 1, y, pane)
            put(pixels, wx, 24, SNOW)
            put(pixels, wx + 1, 24, SNOW)
        for y in range(24, GROUND_Y):  # front door with a wreath
            for x in (centre - 1, centre, centre + 1):
                put(pixels, x, y, (34, 22, 30))
        for x, y in ((0, 25), (-1, 26), (1, 26), (0, 27)):
            put(pixels, centre + x, y, (62, 156, 88))
        put(pixels, centre, 27, (222, 62, 66))


def draw_cat(pixels, t):
    """A cat watching from the pavement; it turns green-eyed under the light."""
    fur = (30, 24, 34)
    shape = ("#.#....",
             "###....",
             "###....",
             ".###...",
             ".####.#",
             ".#####.")
    for dy, row in enumerate(shape):
        for dx, mark in enumerate(row):
            if mark == "#":
                put(pixels, 33 + dx, GROUND_Y - 2 + dy, fur)
    if lamp_level(2, t) > 0.5 and t % 4 > 0.2:  # blinks now and then
        put(pixels, 33, GROUND_Y - 1, (150, 230, 120))
        put(pixels, 35, GROUND_Y - 1, (150, 230, 120))


def draw_ground(pixels):
    for y in range(GROUND_Y, HEIGHT):
        colour = mix((150, 166, 204), (84, 98, 142), (y - GROUND_Y) / 5)
        pixels[y] = [colour] * WIDTH
    for x in range(WIDTH):  # footprints wandering along the pavement
        if x % 4 == 1:
            put(pixels, x, 33 + (x // 4) % 2, (72, 84, 124))


def add_light(pixels, t):
    for index, lamp in enumerate(LAMPS):
        level = lamp_level(index, t)
        if not level:
            continue
        for y in range(HEIGHT):
            for x in range(max(0, lamp - 12), min(WIDTH, lamp + 13)):
                halo = max(0.0, 1 - math.hypot(x - lamp, y - LANTERN_Y) / 9)
                pool = max(0.0, 1 - math.hypot((x - lamp) / 9, (y - 31) / 4))
                strength = level * max(0.62 * halo ** 1.5, 0.75 * pool)
                if strength:
                    pixels[y][x] = mix(pixels[y][x], WARM, strength)


def draw_lamps(pixels, t):
    iron = (12, 12, 20)
    for index, x in enumerate(LAMPS):
        level = lamp_level(index, t)
        glass = mix((58, 66, 92), (255, 236, 158), level)
        for y in range(LANTERN_Y + 2, GROUND_Y + 2):
            put(pixels, x, y, iron)
        for dx in (-1, 0, 1):
            put(pixels, x + dx, GROUND_Y + 1, iron)
            put(pixels, x + dx, LANTERN_Y + 2, iron)
            put(pixels, x + dx, LANTERN_Y - 2, iron)
            for y in range(LANTERN_Y - 1, LANTERN_Y + 2):
                put(pixels, x + dx, y, glass)
        put(pixels, x, LANTERN_Y, mix(glass, (255, 255, 236), level))
        put(pixels, x, LANTERN_Y - 3, SNOW)


def snowflakes(t, count=55):
    """Positions of the falling snow at time t, always inside the picture."""
    rng = random.Random(20)
    flakes = []
    for _ in range(count):
        x, y = rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT)
        speed, phase = rng.uniform(2, 5), rng.uniform(0, 6)
        flakes.append((int(x + 1.5 * math.sin(t + phase)) % WIDTH,
                       int(y + speed * t) % HEIGHT))
    return flakes


def render(t):
    """The whole scene as HEIGHT rows of WIDTH (r, g, b) pixels."""
    pixels = [[(0, 0, 0)] * WIDTH for _ in range(HEIGHT)]
    draw_sky(pixels, t)
    draw_houses(pixels, t)
    draw_ground(pixels)
    add_light(pixels, t)
    draw_lamps(pixels, t)
    draw_cat(pixels, t)
    for x, y in snowflakes(t):
        pixels[y][x] = mix(pixels[y][x], (255, 255, 255), 0.65)
    return pixels


def to_ansi(pixels):
    lines = []
    for row in range(0, len(pixels), 2):
        parts, last = [], None
        for top, bottom in zip(pixels[row], pixels[row + 1]):
            if (top, bottom) != last:
                parts.append("\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm" % (top + bottom))
                last = (top, bottom)
            parts.append("▀")
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate():
    out = sys.stdout
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        start = time.monotonic()
        while True:
            out.write("\x1b[H" + to_ansi(render(time.monotonic() - start)))
            out.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(to_ansi(render(ONCE_TIME)))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
