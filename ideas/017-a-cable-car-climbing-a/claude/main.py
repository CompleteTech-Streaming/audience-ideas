"""A cable car climbing a mountain at dusk, drawn with half blocks."""
import argparse
import math
import random
import shutil
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2  # each character cell holds two square-ish pixels
CABLE_START, CABLE_END = (5, 23), (47, 5)
TRIP_SECONDS = 24.0
STILL_TIME = 6.5  # the moment shown by --once

SKY = [(0, (16, 18, 52)), (9, (56, 38, 98)), (17, (142, 66, 122)),
       (23, (232, 106, 104)), (29, (255, 176, 96))]
CABINS = [(0.0, (214, 48, 62)), (0.5, (26, 140, 132))]
GLOW = (255, 214, 110)
DARK = (28, 22, 40)
STEEL = (222, 206, 226)
ROOF = (236, 232, 250)


def mix(a, b, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(round(p + (q - p) * amount) for p, q in zip(a, b))


def sky_colour(y):
    for (y0, a), (y1, b) in zip(SKY, SKY[1:]):
        if y <= y1:
            return mix(a, b, (y - y0) / (y1 - y0))
    return SKY[-1][1]


def ridge(x, points):
    """Height of a mountain outline at column x."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return round(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    return HEIGHT


def cable_y(x):
    (x0, y0), (x1, y1) = CABLE_START, CABLE_END
    return round(y0 + (y1 - y0) * (x - x0) / (x1 - x0))


def cabin_positions(t):
    """(x, y, colour) of each cabin's grip on the cable at time t."""
    result = []
    for phase, colour in CABINS:
        along = (t / TRIP_SECONDS + phase) % 1.0
        x = round(CABLE_START[0] + (CABLE_END[0] - CABLE_START[0]) * along)
        result.append((x, cable_y(x), colour))
    return result


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pixels[y][x] = colour


def rect(pixels, x, y, w, h, colour):
    for row in range(y, y + h):
        for col in range(x, x + w):
            put(pixels, col, row, colour)


def draw_scenery(pixels):
    # setting sun and crescent moon
    for y in range(HEIGHT):
        for x in range(WIDTH):
            d = math.hypot(x - 14, y - 25)
            if d < 10:
                pixels[y][x] = mix(pixels[y][x], (255, 214, 140), (10 - d) / 7)
            if d < 4.5:
                pixels[y][x] = (255, 232, 164)
            if math.hypot(x - 8, y - 5) < 3.2 and math.hypot(x - 9.6, y - 4) >= 3:
                pixels[y][x] = (250, 244, 214)

    far = [(0, 24), (7, 19), (13, 26), (17, 27), (25, 18), (33, 25),
           (44, 20), (59, 26)]
    main = [(12, 36), (24, 27), (29, 25), (38, 15), (41, 14), (47, 7),
            (52, 13), (54, 13), (59, 19)]
    for x in range(WIDTH):
        top = ridge(x, far)
        for y in range(top, HEIGHT):
            pixels[y][x] = mix((104, 62, 116), (150, 82, 120), (y - top) / 12)
        top = ridge(x, main)
        for y in range(top, HEIGHT):
            lit = x <= 47 + (y - 7) // 5  # the side facing the sunset
            snow_line = 16 + (x * 7) % 5 - (x % 3)
            if y < snow_line or y == top:
                colour = (255, 208, 206) if lit else (150, 144, 196)
            else:
                colour = (84, 58, 100) if lit else (52, 40, 80)
                colour = mix(colour, (36, 34, 66), (y - 20) / 16)
            pixels[y][x] = colour

        ground = 32 + round(math.sin(x / 7.0))
        for y in range(ground, HEIGHT):
            pixels[y][x] = mix((164, 160, 210), (84, 90, 146), (y - ground) / 4)


def draw_tree(pixels, x, base, size):
    for level in range(size):
        half = (level + 1) // 2
        rect(pixels, x - half, base - size + level, half * 2 + 1, 1,
             (20, 54, 58) if level % 2 else (28, 70, 68))
    put(pixels, x, base, DARK)


def draw_cable(pixels):
    for x in range(CABLE_START[0], CABLE_END[0] + 1):
        put(pixels, x, cable_y(x), STEEL)
    for x in (27,):  # support tower
        rect(pixels, x, cable_y(x), 1, 33 - cable_y(x), (150, 130, 164))
        rect(pixels, x - 1, cable_y(x), 3, 1, STEEL)


def draw_cabin(pixels, x, y, colour):
    rect(pixels, x - 1, y, 3, 1, STEEL)  # grip
    rect(pixels, x, y + 1, 1, 2, STEEL)  # hanger
    rect(pixels, x - 3, y + 3, 7, 1, mix(colour, (255, 255, 255), 0.45))
    rect(pixels, x - 4, y + 4, 9, 4, colour)
    for window in (x - 3, x, x + 3):
        rect(pixels, window - (window == x), y + 4,
             3 if window == x else 1, 2, GLOW)
    rect(pixels, x - 3, y + 8, 7, 1, mix(colour, DARK, 0.45))


def draw_stations(pixels):
    # valley station with a snowy gable
    rect(pixels, 1, 26, 7, 7, (128, 76, 66))
    for step in range(4):
        rect(pixels, 3 - step, 22 + step, 3 + 2 * step, 1, ROOF)
    for x in (2, 6):
        rect(pixels, x, 28, 1, 2, GLOW)
    rect(pixels, 3, 29, 3, 4, DARK)
    # a little hut with its lights on
    rect(pixels, 27, 33, 5, 2, (128, 76, 66))
    rect(pixels, 27, 32, 5, 1, ROOF)
    rect(pixels, 28, 31, 3, 1, ROOF)
    put(pixels, 28, 33, GLOW)
    put(pixels, 30, 33, GLOW)
    # summit station
    rect(pixels, 45, 5, 6, 4, (112, 68, 62))
    rect(pixels, 44, 4, 8, 1, ROOF)
    rect(pixels, 46, 3, 4, 1, ROOF)
    rect(pixels, 47, 6, 2, 2, GLOW)


def render_pixels(t):
    pixels = [[sky_colour(y)] * WIDTH for y in range(HEIGHT)]
    draw_scenery(pixels)
    draw_cable(pixels)
    for x, y, colour in cabin_positions(t):
        draw_cabin(pixels, x, y, colour)
    draw_stations(pixels)
    for x, base, size in [(12, 33, 5), (17, 34, 7), (22, 33, 4), (34, 33, 5),
                          (40, 34, 8), (46, 33, 5), (52, 34, 7), (57, 33, 6)]:
        draw_tree(pixels, x, base, size)
    return pixels


def sparkles(t, pixels):
    """Twinkling stars and a little snow, as {(column, row): (char, colour)}."""
    chance = random.Random(17)
    marks = {}
    for number in range(30):
        x, row = chance.randrange(WIDTH), chance.randrange(6)
        if pixels[row * 2][x] == sky_colour(row * 2) \
                and pixels[row * 2 + 1][x] == sky_colour(row * 2 + 1):
            bright = (math.sin(t * 2 + number) + 1) / 2
            char = "✦" if number % 9 == 0 else "·"
            marks[x, row] = char, mix((130, 130, 180), (255, 250, 220), bright)
    for number in range(14):
        column, start = chance.randrange(WIDTH), chance.random() * ROWS
        row = int(start + t * (0.8 + number % 3 * 0.3)) % ROWS
        x = (column + round(math.sin(t + number))) % WIDTH
        marks.setdefault((x, row), ("∙", (232, 236, 255)))
    return marks


def frame(t, width=WIDTH, rows=ROWS):
    """The picture at time t as a list of ANSI coloured lines."""
    pixels = render_pixels(t)
    marks = sparkles(t, pixels)
    lines = []
    for row in range(max(0, min(rows, ROWS))):
        parts = []
        for x in range(max(0, min(width, WIDTH))):
            top, bottom = pixels[row * 2][x], pixels[row * 2 + 1][x]
            char = "▀"
            if (x, row) in marks:
                char, top = marks[x, row]
                bottom = mix(bottom, pixels[row * 2][x], 0.5)
            parts.append("\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm%s"
                         % (*top, *bottom, char))
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def animate(out):
    start = time.monotonic()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        while True:
            size = shutil.get_terminal_size((WIDTH, ROWS))
            t = STILL_TIME + time.monotonic() - start
            # No newline after the last line, so an 18 row screen never scrolls.
            out.write("\x1b[H" + "\n".join(frame(t, size.columns, size.lines)))
            out.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one picture")
    if parser.parse_args(argv).once:
        print("\n".join(frame(STILL_TIME)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
