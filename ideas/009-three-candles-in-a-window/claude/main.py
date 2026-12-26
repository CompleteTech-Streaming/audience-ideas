#!/usr/bin/env python3
"""Three candles in a window, with a cat's silhouette behind them."""
import math
import random
import shutil
import signal
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2  # each character cell holds two pixels, drawn with "▀"

# candle: (centre column, top of the wax, phase of its flicker)
CANDLES = ((13, 21, 0.0), (30, 25, 2.1), (47, 23, 4.4))
SILL = 31
GLASS = (5, 2, 54, 30)  # left, top, right, bottom (inclusive)
CAT = (9, 6, 12)
EYES = ((27, 13), (33, 13))


def mix(a, b, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def flicker(t, phase):
    """A gentle, repeatable wobble between -1 and 1."""
    return (math.sin(t * 7.3 + phase) + 0.6 * math.sin(t * 12.9 + phase * 2)
            + 0.4 * math.sin(t * 3.1 + phase * 3)) / 2.0


def blinking(t):
    return t % 5.0 > 4.75


def inside_glass(x, y):
    left, top, right, bottom = GLASS
    if not (left <= x <= right and top <= y <= bottom):
        return False
    # rounded upper corners give the window a soft arch
    radius = 9
    dx = max(left + radius - x, x - (right - radius), 0)
    dy = max(top + radius - y, 0)
    return dx * dx + dy * dy <= radius * radius + 2


def ellipse(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0


def triangle(x, y, a, b, c):
    def side(p, q):
        return (x - q[0]) * (p[1] - q[1]) - (p[0] - q[0]) * (y - q[1])
    signs = (side(a, b), side(b, c), side(c, a))
    return all(s >= 0 for s in signs) or all(s <= 0 for s in signs)


def tail_points(t):
    """The tail rises beside the cat and its tip sways slowly."""
    sway = math.sin(t * 1.3)
    points = []
    for i in range(61):
        u = i / 60
        x = 38 + 3.5 * math.sin(u * math.pi * 0.8)
        points.append((x, 29.5 - 14 * u))
    end_x, end_y = points[-1]
    for i in range(1, 25):  # the curled tip
        angle = math.pi * i / 24 * (0.8 + 0.2 * sway)
        points.append((end_x + 2.6 * (1 - math.cos(angle)),
                       end_y - 2.6 * math.sin(angle)))
    return points


def cat_at(x, y, tail):
    if ellipse(x, y, 30, 14, 7.2, 5.6):  # head
        return True
    if (triangle(x, y, (23, 13), (23.5, 5), (29, 9.5))
            or triangle(x, y, (37, 13), (36.5, 5), (31, 9.5))):
        return True
    if ellipse(x, y, 30, 21, 6.0, 5.0):  # neck and chest
        return True
    if ellipse(x, y, 30, 29, 10.5, 9.0) and y <= 30:  # haunches
        return True
    return any((x - px) ** 2 + (y - py) ** 2 <= 2.6 for px, py in tail)


def sky(x, y, t):
    colour = mix((10, 14, 44), (58, 78, 132), (y - 2) / 26)
    moon = math.hypot(x - 45, y - 9)
    colour = mix(colour, (150, 165, 215), (1 - moon / 11) * 0.7)
    if moon <= 4.2 and math.hypot(x - 43, y - 8) > 3.4:
        colour = (255, 244, 205)
    # snowy roofs far away
    roof = 27 - max(0, 5 - abs(x - 10) * 0.7) - max(0, 4 - abs(x - 49) * 0.6)
    if y >= roof:
        colour = (150, 170, 208) if y < roof + 1 else (30, 36, 68)
    return colour


def stars_and_snow(pixels, t):
    rng = random.Random(9)
    for _ in range(22):
        x, y, phase = rng.randrange(6, 54), rng.randrange(3, 20), rng.random() * 6
        if inside_glass(x, y):
            shine = 0.45 + 0.4 * math.sin(t * 1.7 + phase)
            pixels[y][x] = mix(pixels[y][x], (255, 255, 255), shine)
    for _ in range(38):
        x0, y0 = rng.randrange(5, 55), rng.random() * 29
        speed, phase = 1.5 + rng.random() * 2.5, rng.random() * 6
        x = round(x0 + 1.4 * math.sin(t * 0.8 + phase))
        y = 2 + int((y0 + t * speed) % 29)
        if inside_glass(x, y):
            pixels[y][x] = mix(pixels[y][x], (232, 240, 255), 0.75)


def background(t):
    pixels = []
    for y in range(HEIGHT):
        row = []
        for x in range(WIDTH):
            if inside_glass(x, y):
                row.append(sky(x, y, t))
            elif any(inside_glass(x + dx, y + dy)
                     for dx in (-2, 0, 2) for dy in (-2, 0, 2)):
                row.append((112, 66, 40) if (x + y // 3) % 11 else (96, 55, 34))
            else:  # brick wall
                mortar = y % 4 == 3 or (x + (y // 4 % 2) * 5) % 10 == 0
                row.append((34, 22, 30) if mortar else (54, 28, 34))
        pixels.append(row)
    return pixels


def draw_glow(pixels, t):
    for cx, top, phase in CANDLES:
        fy = top - 3
        reach = 14 + 1.2 * flicker(t, phase)
        for y in range(HEIGHT):
            for x in range(WIDTH):
                d = math.hypot(x - cx, y - fy)
                if d < reach:
                    strength = (1 - d / reach) ** 2 * 0.62
                    pixels[y][x] = mix(pixels[y][x], (255, 150, 50), strength)


def draw_cat(pixels, t):
    tail = tail_points(t)
    body = {(x, y) for y in range(HEIGHT) for x in range(WIDTH)
            if y < SILL and cat_at(x, y, tail)}
    for x, y in body:
        colour = (9, 8, 17)
        edge = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, -1))]
        if any(point not in body for point in edge):
            # rim light: cool from the moon above, warm from the candles below
            warm = max(0.0, (y - 14) / 14)
            colour = mix((62, 70, 112), (150, 82, 38), warm)
        pixels[y][x] = colour
    for x, y in EYES:
        if blinking(t):
            pixels[y][x] = pixels[y][x + (1 if x < 30 else -1)] = (70, 60, 50)
        else:
            step = 1 if x < 30 else -1
            pixels[y][x] = (255, 214, 70)
            pixels[y][x + step] = (190, 235, 90)
    for side in (-1, 1):  # whiskers catch the light
        for i in range(5, 10):
            for y in (15 + (i > 7) * -1, 17 + (i > 7)):
                x = 30 + side * i
                pixels[y][x] = mix(pixels[y][x], (205, 200, 215), 0.3)
    pixels[15][30] = (196, 106, 120)  # nose


def draw_candles(pixels, t):
    for cx, top, phase in CANDLES:
        for y in range(top, SILL):
            for x in range(cx - 2, cx + 3):
                shade = (0.0, 0.0, 0.1, 0.35, 0.6)[x - cx + 2]
                wax = mix((250, 232, 196), (176, 128, 98), shade)
                pixels[y][x] = mix(wax, (255, 190, 100), (top + 3 - y) / 5)
        pixels[top][cx - 2] = pixels[top][cx + 2] = (255, 208, 140)
        pixels[top + 1][cx - 2] = pixels[top + 2][cx - 2] = (255, 244, 218)  # drip
        pixels[top - 1][cx] = (52, 30, 28)  # wick
        for x in range(cx - 4, cx + 5):  # brass holder
            pixels[SILL - 1][x] = mix((246, 196, 84), (140, 92, 34), (x - cx + 4) / 8)
        wobble = flicker(t, phase)
        lean = 1 if wobble > 0.45 else -1 if wobble < -0.45 else 0
        tip = top - (7 if wobble > -0.1 else 6)
        for y in range(tip, top - 1):
            up = (top - 2 - y) / max(1, top - 2 - tip)  # 0 at base, 1 at tip
            from_base = top - 2 - y
            half = (1, 2, 2, 1, 0, 0)[from_base]
            shift = lean if up > 0.55 else 0
            for dx in range(-half, half + 1):
                outer = mix((255, 176, 40), (255, 98, 24), up)
                core = abs(dx) == 0 and up < 0.6
                pixels[y][cx + shift + dx] = (255, 250, 214) if core else outer
        pixels[top - 2][cx] = (120, 160, 255)  # blue root of the flame


def draw_sill(pixels, t):
    for y in range(SILL, HEIGHT):
        for x in range(2, WIDTH - 2):
            depth = y - SILL
            colour = ((176, 112, 62), (140, 84, 48), (100, 58, 36),
                      (62, 36, 28), (38, 24, 28))[depth]
            for cx, _, phase in CANDLES:
                near = 1 - abs(x - cx) / (10 + flicker(t, phase))
                colour = mix(colour, (255, 182, 82), near * (0.55 - depth * 0.13))
            pixels[y][x] = colour


def scene(t):
    """The whole picture at time t, as HEIGHT rows of WIDTH colours."""
    pixels = background(t)
    stars_and_snow(pixels, t)
    draw_glow(pixels, t)
    draw_cat(pixels, t)
    draw_sill(pixels, t)
    draw_candles(pixels, t)
    return pixels


def to_text(pixels):
    lines = []
    for upper, lower in zip(pixels[::2], pixels[1::2]):
        line, last = [], None
        for top, bottom in zip(upper, lower):
            if (top, bottom) != last:
                line.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (top + bottom))
                last = (top, bottom)
            line.append("▀")
        lines.append("".join(line) + "\x1b[0m")
    return "\n".join(lines)


def animate(out, sleep=time.sleep):
    start = time.monotonic()
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    try:
        while True:
            size = shutil.get_terminal_size((WIDTH, ROWS))
            if size.columns < WIDTH or size.lines < ROWS:
                picture = "\x1b[2JPlease make the\nwindow 60 x 18."
            else:
                picture = to_text(scene(time.monotonic() - start))
            out.write("\x1b[H" + picture)
            out.flush()
            sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--once" in argv:
        print(to_text(scene(1.0)))
        return 0
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        animate(sys.stdout)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
