"""A paper boat sailing through a rain of stars.

The picture is a 60 x 36 pixel canvas drawn with half blocks, so it fills
60 x 18 characters. Everything is a function of the time t, in seconds.
"""
import math
import random
import shutil
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2
HORIZON = 23          # first pixel row of the sea
ONCE_TIME = 7.3       # the moment shown by --once

SKY = [(8, 10, 34), (24, 24, 66), (66, 46, 104)]
SEA = [(30, 62, 108), (12, 30, 66), (5, 13, 36)]
STAR_COLOURS = [(255, 236, 150), (255, 255, 255), (150, 215, 255), (255, 180, 215)]
PAPER = (250, 246, 232)
PAPER_SHADE = (196, 196, 214)
PAPER_DARK = (146, 148, 180)


def mix(a, b, amount):
    """Blend colour a towards colour b; amount is clamped to 0..1."""
    amount = max(0.0, min(1.0, amount))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def gradient(colours, amount):
    scaled = max(0.0, min(1.0, amount)) * (len(colours) - 1)
    index = min(int(scaled), len(colours) - 2)
    return mix(colours[index], colours[index + 1], scaled - index)


def put(canvas, x, y, colour, amount=1.0):
    """Paint one pixel. Pixels outside the canvas are ignored."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = mix(canvas[y][x], colour, amount)


def make_stars(count=22, seed=13):
    rng = random.Random(seed)
    stars = []
    for i in range(count):
        stars.append({
            # spread evenly across the sky, with a little jitter
            "x": (i * (WIDTH + 12) / count + rng.uniform(-1, 1)) % (WIDTH + 12),
            "speed": rng.uniform(6, 12),
            "offset": rng.uniform(0, 100),
            "land": rng.randint(HORIZON + 2, HEIGHT - 2),
            "colour": STAR_COLOURS[i % len(STAR_COLOURS)],
            "big": i % 3 == 0,
        })
    return stars


STARS = make_stars()


def star_state(star, t):
    """Return ("fall", x, y) or ("splash", x, age) for a star at time t."""
    fall_time = (star["land"] + 4) / star["speed"]
    splash_time = 0.9
    phase = (t + star["offset"]) % (fall_time + splash_time)
    if phase < fall_time:
        y = phase * star["speed"] - 4
        x = star["x"] - y * 0.35
        return "fall", round(x), int(y)
    x = star["x"] - star["land"] * 0.35
    return "splash", round(x), phase - fall_time


def boat_position(t):
    """Left-to-right sailing, wrapping round once the boat has left the screen."""
    x = (29 + (t - ONCE_TIME) * 2.0 + 15) % (WIDTH + 30) - 15
    y = 27 + round(math.sin(t * 1.7) * 0.8)
    return round(x), y


def boat_pixels(x, y):
    """The folded paper boat; (x, y) is the middle of its waterline."""
    pixels = {}
    # tall folded peak: lit on the left, shaded on the right
    for row in range(10):
        dy = y - 14 + row
        half = row * 7 // 9
        for dx in range(-half, half + 1):
            pixels[(x + dx, dy)] = PAPER if dx < 0 else PAPER_SHADE
    # hull: a flat rim sweeping up into two pointed ends
    for dx in range(-15, 16):
        rim = y - 6 - max(0, (abs(dx) - 8) // 2)
        for dy in range(rim, y):
            if abs(dx) > 15 - (dy - (y - 9)) * 2 // 3 - max(0, dy - (y - 4)):
                continue
            if abs(dx) <= (dy - (y - 6)) * 2:
                colour = PAPER          # the front fold
            elif dx < 0:
                colour = PAPER_SHADE
            else:
                colour = PAPER_DARK
            pixels[(x + dx, dy)] = colour
        pixels[(x + dx, rim)] = PAPER   # light catching the rim
    return pixels


def draw_sky(canvas, t):
    rng = random.Random(5)
    for _ in range(38):
        x, y = rng.randrange(WIDTH), rng.randrange(HORIZON - 3)
        glow = 0.25 + 0.3 * (1 + math.sin(t * 2 + rng.uniform(0, 6))) / 2
        put(canvas, x, y, (220, 225, 255), glow)
    # crescent moon with a soft halo
    for y in range(12):
        for x in range(40, 58):
            distance = math.hypot(x - 50, y - 5)
            bite = math.hypot(x - 52.5, y - 3.5)
            if distance <= 3.6 and bite > 3.2:
                put(canvas, x, y, (255, 240, 190))
            elif distance < 8:
                put(canvas, x, y, (190, 170, 210), (8 - distance) / 30)


def draw_sea(canvas, t):
    for y in range(HORIZON, HEIGHT):
        depth = y - HORIZON
        for x in range(WIDTH):
            wave = math.sin(x * 0.45 + t * 2.2 + depth * 1.9) + math.sin(x * 0.17 - t + depth)
            if wave > 1.25:
                put(canvas, x, y, (110, 165, 210), 0.45)
        # moonlight shimmering on the water
        half = 1 + depth // 3
        sway = round(math.sin(t * 3 + depth * 1.4) * 1.5)
        for dx in range(-half, half + 1):
            if (dx + depth) % 2 == 0:
                put(canvas, 50 + dx + sway, y, (255, 228, 170), 0.55 - depth * 0.03)


def draw_boat(canvas, t):
    x, y = boat_position(t)
    pixels = boat_pixels(x, y)
    # wobbly reflection under the hull
    for (px, py), colour in pixels.items():
        mirrored = y + (y - py) // 2
        wobble = round(math.sin(t * 3 + mirrored))
        put(canvas, px + wobble, mirrored, colour, 0.22)
    for (px, py), colour in pixels.items():
        put(canvas, px, py, colour)
    # foam along the waterline and a short wake behind
    for dx in range(-22, 12):
        if (dx + int(t * 6)) % 3:
            put(canvas, x + dx, y, (170, 210, 235), 0.75 if dx > -10 else 0.35)


def draw_stars(canvas, t):
    for star in STARS:
        kind, x, value = star_state(star, t)
        if kind == "fall":
            for step in range(6, 0, -1):
                put(canvas, x + round(step * 0.35), value - step, star["colour"], 0.75 - step * 0.11)
            put(canvas, x, value, star["colour"])
            if star["big"]:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    put(canvas, x + dx, value + dy, star["colour"], 0.65)
        else:
            radius = 1 + int(value * 5)
            fade = 1 - value / 0.9
            for dx in (-radius, radius):
                put(canvas, x + dx, star["land"], star["colour"], fade)
            if value < 0.25:
                for dx, dy in ((0, 0), (-1, -1), (1, -1), (0, -2)):
                    put(canvas, x + dx, star["land"] + dy, star["colour"])


def paint(t):
    """Return the canvas for time t as HEIGHT rows of WIDTH (r, g, b) colours."""
    canvas = []
    for y in range(HEIGHT):
        if y < HORIZON:
            colour = gradient(SKY, y / (HORIZON - 1))
        else:
            colour = gradient(SEA, (y - HORIZON) / (HEIGHT - HORIZON - 1))
        canvas.append([colour] * WIDTH)
    draw_sky(canvas, t)
    draw_sea(canvas, t)
    draw_boat(canvas, t)
    draw_stars(canvas, t)
    return canvas


def render(canvas, width=WIDTH, rows=ROWS):
    """Turn the canvas into lines of half blocks, clipped to width x rows."""
    lines = []
    for row in range(min(rows, ROWS)):
        parts, last = [], None
        for x in range(min(width, WIDTH)):
            top, bottom = canvas[row * 2][x], canvas[row * 2 + 1][x]
            if (top, bottom) != last:
                parts.append("\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm" % (top + bottom))
                last = (top, bottom)
            parts.append("▀")
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def animate(out):
    start = time.monotonic()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            size = shutil.get_terminal_size((WIDTH, ROWS))
            t = ONCE_TIME + time.monotonic() - start
            lines = render(paint(t), size.columns, size.lines)
            out.write("\x1b[H" + "\n".join(lines))
            out.flush()
            time.sleep(0.08)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print("\n".join(render(paint(ONCE_TIME))))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
