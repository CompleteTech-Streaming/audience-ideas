"""A paper boat sailing through a rain of stars.

The scene is a 60x36 pixel canvas shown as 60x18 text cells: each cell is a
half block, so it holds two pixels. Stars are text glyphs laid on top.
Every frame depends only on the time t, so it is easy to test.
"""

import math
import shutil
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2
HORIZON = 23          # first pixel row of the sea
WATERLINE = 30        # where the boat floats
STARS = 34
ONCE_TIME = 7.3

GOLD = (255, 214, 110)
BLUE = (160, 205, 255)
PINK = (255, 170, 205)
WHITE = (255, 250, 235)
STAR_COLOURS = (GOLD, WHITE, BLUE, GOLD, PINK)


def mix(a, b, f):
    """Blend colour a towards colour b by f (0..1)."""
    return tuple(round(x + (y - x) * f) for x, y in zip(a, b))


def noise(*keys):
    """A repeatable pseudo-random number in [0, 1)."""
    n = 2166136261
    for k in keys:
        n = ((n ^ (k & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
        n ^= n >> 13
    n = (n * 0x5BD1E995) & 0xFFFFFFFF
    return (n ^ (n >> 15)) / 2**32


def background():
    canvas = []
    for y in range(HEIGHT):
        if y < HORIZON:
            colour = mix((8, 10, 34), (52, 40, 92), y / HORIZON)
        else:
            colour = mix((30, 58, 100), (6, 18, 46), (y - HORIZON) / (HEIGHT - HORIZON))
        canvas.append([colour] * WIDTH)
    return canvas


def on_moon(x, y):
    return math.hypot(x - 50, y - 6) <= 5.2 and math.hypot(x - 53, y - 4.4) > 4.4


def draw_moon(canvas):
    for y in range(HORIZON):
        for x in range(WIDTH):
            glow = 1 - math.hypot(x - 50, y - 6) / 11
            if on_moon(x, y):
                canvas[y][x] = (255, 236, 170)
            elif glow > 0:
                canvas[y][x] = mix(canvas[y][x], (150, 130, 170), glow * 0.45)


def boat_position(t):
    """Centre column and waterline row of the boat at time t."""
    return round(28 + 5 * math.sin(t * 0.23)), WATERLINE + round(0.8 * math.sin(t * 1.7))


def boat_pixels():
    """The folded paper boat as {(dx, dy): colour}; dy = 0 is the bottom."""
    pixels = {}
    # Middle peak: lit on the left of the fold, shaded on the right.
    for row in range(11):
        dy = -17 + row
        half = round(row * 0.9)
        for dx in range(-half, half + 1):
            pixels[dx, dy] = (252, 248, 236) if dx < 0 else (200, 201, 218)
        pixels[0, dy] = (160, 160, 186)
    # Hull: a wide tray with two raised, pointed ends.
    for row in range(7):
        dy = -6 + row
        half = 17 - row
        for dx in range(-half, half + 1):
            colour = (236, 231, 220) if dx < 0 else (188, 188, 208)
            if abs(dx) < 9 - row:          # the front fold
                colour = (255, 252, 242) if dx < 0 else (214, 214, 230)
            if row == 0:
                colour = (150, 150, 180)   # shadow inside the rim
            pixels[dx, dy] = colour
    for side in (-1, 1):
        for dx, dy in ((17, -7), (18, -7), (18, -8), (19, -8), (19, -9)):
            pixels[side * dx, dy] = (240, 236, 226) if side < 0 else (196, 196, 214)
    # A small red heart drawn on the paper.
    for dx, dy in ((-1, -4), (1, -4), (-1, -3), (0, -3), (1, -3), (0, -2)):
        pixels[dx, dy] = (224, 74, 92)
    return pixels


def draw_boat(canvas, t):
    cx, base = boat_position(t)
    for (dx, dy), colour in boat_pixels().items():
        x, y = cx + dx, base + dy
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            canvas[y][x] = colour
        # Wobbly reflection below the waterline.
        ry = base + 1 - dy // 3
        rx = x + round(math.sin(ry * 1.3 + t * 3))
        if 0 <= rx < WIDTH and base < ry < HEIGHT:
            canvas[ry][rx] = mix(canvas[ry][rx], colour, 0.22)


def draw_wave(canvas, t, y, i):
    """One line of wave crests around pixel row y; wave number i."""
    for x in range(WIDTH):
        crest = math.sin(x * (0.55 - i * 0.07) + t * (1.2 + i * 0.5) + i * 2)
        row = y + (crest < -0.3)
        if (crest > 0.2 or i == 2) and 0 <= row < HEIGHT:
            strength = 0.6 if crest > 0.75 else 0.35
            canvas[row][x] = mix(canvas[row][x], (140, 195, 240), strength)


def star_state(i, t):
    """Falling star number i at time t: (column, pixel row, age since splash).

    The age is None while the star is still in the air.
    """
    land = HORIZON + 1 + int(noise(i, 1) * (HEIGHT - HORIZON - 2))
    speed = 6 + 9 * noise(i, 2)
    fall = land / speed
    period = fall + 0.9
    cycle, clock = divmod(t + noise(i, 3) * period, period)
    start = noise(i, int(cycle), 4) * (WIDTH + 8)
    if clock < fall:
        row = clock * speed
        return int(start - row * 0.28), int(row), None
    return int(start - land * 0.28), land, clock - fall


def star_glyphs(t):
    """All star and splash characters as {(column, text row): (char, colour)}."""
    glyphs = {}

    def put(x, row, char, colour):
        if 0 <= x < WIDTH and 0 <= row < ROWS:
            glyphs[x, row] = (char, colour)

    # Still stars that twinkle far away.
    for i in range(30):
        x, row = int(noise(i, 10) * WIDTH), int(noise(i, 11) * 9)
        glow = 0.5 + 0.5 * math.sin(t * 2 + i * 1.7)
        if math.hypot(x - 50, row * 2 - 6) > 7:     # keep the moon clear
            put(x, row, "·", mix((70, 66, 120), (190, 190, 235), glow))
    for i in range(STARS):
        x, y, age = star_state(i, t)
        colour = STAR_COLOURS[i % len(STAR_COLOURS)]
        row = y // 2
        if age is None:
            put(x + 1, row - 2, "·", mix(colour, (40, 35, 80), 0.65))
            put(x, row - 1, "╱", mix(colour, (40, 35, 80), 0.45))
            put(x, row, "✦" if i % 3 else "*", colour)
        elif age < 0.3:
            put(x, row, "✧", colour)
        elif age < 0.8:
            spread = 1 if age < 0.55 else 2
            faded = mix(colour, (30, 55, 100), age - 0.2)
            put(x - spread, row, "(", faded)
            put(x + spread, row, ")", faded)
    return glyphs


def frame(t):
    """The picture at time t: ROWS lists of WIDTH (char, fg, bg) cells."""
    canvas = background()
    draw_moon(canvas)
    draw_wave(canvas, t, HORIZON + 1, 0)        # far waves, behind the boat
    draw_wave(canvas, t, HORIZON + 4, 1)
    behind = [row[:] for row in canvas]
    draw_boat(canvas, t)
    base = boat_position(t)[1]
    boat = {
        (x, y)
        for y in range(base + 1) for x in range(WIDTH)
        if canvas[y][x] != behind[y][x]
    }
    draw_wave(canvas, t, base, 2)               # near waves, in front
    draw_wave(canvas, t, HEIGHT - 2, 3)
    glyphs = star_glyphs(t)
    cells = []
    for row in range(ROWS):
        line = []
        for x in range(WIDTH):
            top, bottom = canvas[row * 2][x], canvas[row * 2 + 1][x]
            hidden = (x, row * 2) in boat or (x, row * 2 + 1) in boat
            if (x, row) in glyphs and not hidden:     # stars fall behind the boat
                char, colour = glyphs[x, row]
                line.append((char, colour, mix(top, bottom, 0.5)))
            elif top == bottom:
                line.append((" ", top, bottom))
            else:
                line.append(("▀", top, bottom))
        cells.append(line)
    return cells


def render(t, width=WIDTH, rows=ROWS):
    """The frame as ANSI text, cropped around the middle to fit width x rows."""
    width, rows = max(1, min(width, WIDTH)), max(1, min(rows, ROWS))
    left, top = (WIDTH - width) // 2, ROWS - rows
    lines = []
    for line in frame(t)[top:]:
        out, last = [], None
        for char, fg, bg in line[left:left + width]:
            if (fg, bg) != last:
                out.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))
                last = (fg, bg)
            out.append(char)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate(out=sys.stdout):
    start = time.monotonic()
    size = None
    try:
        out.write("\x1b[?25l\x1b[2J")
        while True:
            now = shutil.get_terminal_size((WIDTH, ROWS))
            if now != size:
                size = now
                out.write("\x1b[0m\x1b[2J")
            t = time.monotonic() - start
            out.write("\x1b[H" + render(t, size.columns, size.lines))
            out.flush()
            time.sleep(0.08)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\n")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(render(ONCE_TIME))
    else:
        animate()


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:       # Ctrl+C outside the animation loop
        pass
