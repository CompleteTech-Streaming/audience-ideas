"""A frozen harbour at night, with boats covered in lights."""

import math
import random
import sys
import time

WIDTH, ROWS = 60, 17          # terminal cells, one short of 18 so nothing scrolls
HEIGHT = ROWS * 2             # each cell holds two pixels: upper half block
HORIZON = 17                  # first pixel row of the ice

BULBS = [(255, 70, 80), (255, 200, 60), (80, 230, 120), (80, 170, 255), (235, 110, 255)]
SNOW = (235, 242, 255)
WOOD = (150, 120, 110)

# (centre x, waterline y, half length, mast height, hull colour)
BOATS = [
    (10, 25, 7, 12, (170, 45, 55)),
    (46, 24, 8, 14, (35, 110, 100)),
    (28, 30, 10, 18, (45, 70, 140)),
]


def mix(a, b, t):
    """Blend colour a towards colour b; t runs from 0 to 1."""
    t = max(0.0, min(1.0, t))
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def put(canvas, x, y, colour):
    """Paint one pixel, ignoring anything outside the canvas."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = colour


def line(canvas, x0, y0, x1, y1, colour):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        put(canvas, round(x0 + (x1 - x0) * i / steps),
            round(y0 + (y1 - y0) * i / steps), colour)


def draw_sky(canvas, t):
    for y in range(HORIZON):
        base = mix((8, 12, 36), (48, 52, 100), y / HORIZON)
        for x in range(WIDTH):
            # A slow green aurora ribbon.
            band = 4 + 2.2 * math.sin(x / 9 + t * 0.4) + math.sin(x / 4 - t * 0.3)
            glow = max(0.0, 1 - abs(y - band) / 3.2)
            shimmer = 0.34 + 0.12 * math.sin(x / 2.5 + t)
            canvas[y][x] = mix(base, (50, 210, 160), glow * shimmer)
    rng = random.Random(7)
    for _ in range(34):
        x, y = rng.randrange(WIDTH), rng.randrange(HORIZON - 5)
        bright = 0.45 + 0.45 * math.sin(t * 2 + rng.random() * 6.3)
        put(canvas, x, y, mix(canvas[y][x], (255, 250, 220), bright))
    # Full moon with a soft halo.
    for y in range(0, 11):
        for x in range(46, 59):
            d = math.hypot(x - 52, y - 4.5)
            if d <= 3.2:
                crater = (x, y) in ((51, 4), (53, 6), (53, 3))
                put(canvas, x, y, (222, 214, 180) if crater else (255, 244, 200))
            elif d < 6.5:
                put(canvas, x, y, mix(canvas[y][x], (255, 240, 200), 0.22 * (6.5 - d) / 3.3))


def draw_shore(canvas, t):
    """Far hills, a little village and a lighthouse."""
    for x in range(WIDTH):
        top = round(13.5 + 1.6 * math.sin(x / 7) + 0.8 * math.sin(x / 3 + 1))
        for y in range(top, HORIZON):
            put(canvas, x, y, (150, 165, 205) if y == top else (38, 44, 80))
    for left, width, high in ((17, 4, 3), (22, 3, 4), (34, 5, 3), (40, 3, 2)):
        for x in range(left, left + width):
            for y in range(HORIZON - high, HORIZON):
                put(canvas, x, y, (24, 24, 48))
            put(canvas, x, HORIZON - high - 1, SNOW)
        put(canvas, left + 1, HORIZON - 2, (255, 190, 80))
    for y in range(8, HORIZON):                       # lighthouse tower
        stripe = (215, 70, 70) if y % 4 < 2 else (225, 225, 235)
        for x in (2, 3, 4):
            put(canvas, x, y, stripe)
    lit = 0.6 + 0.4 * math.sin(t * 1.7)
    for x in (2, 3, 4):
        put(canvas, x, 6, (50, 40, 60))
        put(canvas, x, 7, mix((120, 90, 40), (255, 245, 170), lit))
    for x in range(5, 16):                            # its beam
        y = 7
        put(canvas, x, y, mix(canvas[y][x], (255, 245, 170), lit * (1 - (x - 5) / 14)))


def draw_ice(canvas):
    for y in range(HORIZON, HEIGHT):
        depth = (y - HORIZON) / (HEIGHT - HORIZON)
        for x in range(WIDTH):
            canvas[y][x] = mix((66, 88, 138), (150, 188, 222), depth)
    rng = random.Random(3)
    for _ in range(26):                               # streaks and cracks
        x, y = rng.randrange(WIDTH), rng.randrange(HORIZON + 1, HEIGHT)
        for i in range(rng.randrange(2, 7)):
            if x + i < WIDTH:
                put(canvas, x + i, y, mix(canvas[y][x + i], SNOW, 0.28))


def boat_pixels(boat, t):
    """Return (body pixels, light pixels) for one boat as {(x, y): colour}."""
    cx, water, half, mast, hull = boat
    body, lights = {}, {}
    canvas_like = [[None] * WIDTH for _ in range(HEIGHT)]
    deck = water - 3
    top = deck - mast
    line(canvas_like, cx, top, cx, deck, WOOD)
    for row in range(3):                              # hull narrows downwards
        for x in range(cx - half + row, cx + half - row + 1):
            put(canvas_like, x, deck + row, SNOW if row == 0 else hull)
    for x in range(cx - half // 2 - 1, cx - 1):       # cabin
        put(canvas_like, x, deck - 1, (105, 75, 70))
        put(canvas_like, x, deck - 2, SNOW)
    put(canvas_like, cx - half // 2, deck - 1, (255, 210, 110))
    for y, row in enumerate(canvas_like):
        for x, colour in enumerate(row):
            if colour:
                body[x, y] = colour

    # Strings of bulbs sag from the mast top to bow and stern.
    phase = int(t * 3)
    n = 0
    for end in (cx - half, cx + half):
        length = max(abs(end - cx), deck - 1 - top)
        for i in range(1, length + 1):
            f = i / length
            x = round(cx + (end - cx) * f)
            y = round(top + (deck - 1 - top) * f + 1.6 * math.sin(math.pi * f))
            if i % 2:
                body.setdefault((x, y), (95, 95, 130))     # the wire
                continue
            colour = BULBS[(n + phase) % len(BULBS)]
            if (n * 5 + phase) % 7 == 0:
                colour = mix(colour, (255, 255, 255), 0.65)
            lights[x, y] = colour
            n += 1
    for i, x in enumerate(range(cx - half + 1, cx + half, 3)):    # hull lamps
        lights[x, deck + 1] = BULBS[(i - phase) % len(BULBS)]
    gold = (255, 250, 170) if phase % 2 else (255, 215, 90)
    for dx, dy in ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
        lights[cx + dx, top + dy] = gold
    return body, lights


def draw_boat(canvas, boat, t):
    water = boat[1]
    body, lights = boat_pixels(boat, t)
    # Reflections first: mirrored about the waterline, wobbling and fading.
    for pixels, strength in ((body, 0.35), (lights, 0.75)):
        for (x, y), colour in pixels.items():
            ry = 2 * water - y - 1
            rx = x + round(math.sin(ry * 1.3 + t * 2) * 0.6)
            if water <= ry < HEIGHT and 0 <= rx < WIDTH:
                fade = strength * (1 - (ry - water) / 18)
                put(canvas, rx, ry, mix(canvas[ry][rx], colour, fade))
    for x in range(boat[0] - boat[2], boat[0] + boat[2] + 1):     # snow bank
        put(canvas, x, water, mix(canvas[water][x], SNOW, 0.35))
    for (x, y), colour in body.items():
        put(canvas, x, y, colour)
    for (x, y), colour in lights.items():
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < WIDTH and 0 <= ny < HEIGHT and (nx, ny) not in lights:
                canvas[ny][nx] = mix(canvas[ny][nx], colour, 0.16)
        put(canvas, x, y, colour)


def draw_snow(canvas, t):
    rng = random.Random(11)
    for _ in range(30):
        x0, y0 = rng.randrange(WIDTH), rng.randrange(HEIGHT)
        speed, swing = 1.5 + rng.random() * 2.5, rng.random() * 6.3
        x = round(x0 + math.sin(t + swing) * 1.5) % WIDTH
        y = int(y0 + t * speed) % HEIGHT
        put(canvas, x, y, mix(canvas[y][x], SNOW, 0.55))


def paint(t):
    """Build the whole scene at time t as rows of (r, g, b) pixels."""
    canvas = [[(0, 0, 0)] * WIDTH for _ in range(HEIGHT)]
    draw_sky(canvas, t)
    draw_shore(canvas, t)
    draw_ice(canvas)
    for boat in BOATS:                                # far boats first
        draw_boat(canvas, boat, t)
    draw_snow(canvas, t)
    return canvas


def render(canvas):
    """Turn pixel rows into ANSI text, two pixel rows per line."""
    lines = []
    for y in range(0, HEIGHT, 2):
        parts, last = [], None
        for top, bottom in zip(canvas[y], canvas[y + 1]):
            if (top, bottom) != last:
                parts.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (top + bottom))
                last = (top, bottom)
            parts.append("▀")
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out, sleep=time.sleep, clock=time.monotonic):
    """Run until Ctrl+C, then give the terminal back as it was."""
    start = clock()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            out.write("\x1b[H" + render(paint(clock() - start)))
            out.flush()
            sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print(render(paint(2.0)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
