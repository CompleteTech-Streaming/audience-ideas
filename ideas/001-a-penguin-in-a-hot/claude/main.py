"""A penguin in a hot-air balloon, drifting over a snowy village at night."""
import math
import shutil
import sys
import time

WIDTH, HEIGHT = 60, 22          # characters; each holds two stacked pixels
PIXELS = HEIGHT * 2
RESET = "\x1b[0m"

STRIPES = ((214, 48, 58), (250, 232, 190))
PENGUIN_COLOURS = {
    "k": (22, 24, 38), "w": (245, 247, 252), "e": (10, 10, 16),
    "o": (255, 160, 30), "r": (40, 170, 110), "g": (25, 120, 80),
}
PENGUIN = (
    "...kkkk....",
    "..kkkkkk...",
    "..kwwwwk...",
    "..wewwew...",
    "..wwooww...",
    "..rrrrrr...",
    ".kgrwwwwk..",
    "kkkwwwwwkk.",
    "k.kwwwwwk.k",
)
# left, width, wall top, wall colour
HOUSES = (
    (0, 10, 37, (112, 62, 70)),
    (12, 9, 39, (66, 86, 112)),
    (23, 11, 38, (126, 90, 60)),
    (37, 8, 39, (82, 66, 108)),
    (48, 12, 36, (60, 98, 94)),
)
TREES = ((11, 35), (35, 36), (46, 37))


def noise(*values):
    """A repeatable pseudo-random number from 0 up to 1."""
    seed = 2166136261
    for value in values:
        seed = ((seed ^ int(value)) * 16777619) & 0xFFFFFFFF
        seed ^= seed >> 15
        seed = (seed * 2246822519) & 0xFFFFFFFF
        seed ^= seed >> 13
    return seed / 2 ** 32


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < PIXELS:
        pixels[y][x] = colour


def shade(colour, factor):
    return tuple(max(0, min(255, round(c * factor))) for c in colour)


def balloon_position(t):
    """Centre column and top pixel row of the balloon at time t."""
    return round(27 + 9 * math.sin(t / 7)), round(1 + math.sin(t / 2.3))


def draw_sky(pixels, t):
    for y in range(PIXELS):
        f = y / (PIXELS - 1)
        colour = (round(8 + 30 * f), round(12 + 40 * f), round(38 + 62 * f))
        pixels[y] = [colour] * WIDTH
    for i in range(34):
        x, y = int(noise(i, 1) * WIDTH), int(noise(i, 2) * 28)
        bright = 0.55 if noise(i, int(t * 2)) < 0.15 else 1
        put(pixels, x, y, shade((200, 205, 230), bright))
    for y in range(2, 11):              # crescent moon
        for x in range(47, 57):
            if math.hypot(x - 51.5, y - 6) <= 4.2 and math.hypot(x - 49.5, y - 5) > 3.6:
                put(pixels, x, y, (255, 240, 170))


def draw_balloon(pixels, t):
    cx, top = balloon_position(t)
    for row in range(18):
        if row <= 9:                    # round crown
            half = 13 * math.sqrt(1 - ((9 - row) / 9.6) ** 2)
        else:                           # narrowing to the mouth
            half = 4 + 9 * math.cos((row - 9) / 8 * math.pi / 2)
        for dx in range(-math.floor(half), math.floor(half) + 1):
            around = math.asin(max(-1, min(1, dx / (half + 0.01))))
            stripe = int((around + math.pi / 2) / math.pi * 7) % 2
            light = 1.08 - 0.45 * ((dx + 4) / 17) ** 2
            put(pixels, cx + dx, top + row, shade(STRIPES[stripe], light))
    for dx in range(-4, 5):
        put(pixels, cx + dx, top + 18, (240, 190, 60))
    flame = (255, 225, 90) if noise(int(t * 8)) < 0.5 else (255, 140, 40)
    for x, y in ((0, 19), (0, 20), (-1, 20), (1, 20), (-1, 21), (0, 21), (1, 21)):
        put(pixels, cx + x, top + y, flame)
    for step in range(11):              # ropes
        for side in (-1, 1):
            put(pixels, cx + side * (5 + (step < 4)), top + 18 + step, (190, 160, 120))


def draw_penguin_and_basket(pixels, t):
    cx, top = balloon_position(t)
    for row, line in enumerate(PENGUIN):
        for col, key in enumerate(line):
            if key != ".":
                put(pixels, cx - 5 + col, top + 22 + row, PENGUIN_COLOURS[key])
    for row in range(6):
        half = 7 if row == 0 else 6 if row < 4 else 5
        for dx in range(-half, half + 1):
            if row == 0:
                colour = (214, 160, 90)
            else:
                colour = (150, 96, 48) if (dx + row) % 2 else (112, 70, 36)
            put(pixels, cx + dx, top + 29 + row, colour)


def draw_village(pixels, t):
    for index, (left, width, wall, colour) in enumerate(HOUSES):
        for y in range(wall, PIXELS - 2):
            for x in range(left, left + width):
                put(pixels, x, y, colour)
        peak = (width - 1) // 2
        for step in range(peak):        # snowy roof
            y = wall - 1 - step
            for x in range(left + step, left + width - step):
                edge = x in (left + step, left + width - step - 1) or step == peak - 1
                put(pixels, x, y, (232, 240, 255) if edge else (178, 192, 224))
        for number, wx in enumerate(range(left + 1, left + width - 2, 4)):
            lit = noise(index, number, int(t * 1.5 + noise(index, number) * 9)) > 0.18
            glow = (255, 205, 80) if lit else (120, 84, 50)
            for x in (wx, wx + 1):
                for y in (wall + 1, wall + 2):
                    put(pixels, x, y, glow)
    for x, top in TREES:
        for y in range(top, PIXELS - 2):
            half = min(2, (y - top + 1) // 2)
            for dx in range(-half, half + 1):
                snowy = y == top or (abs(dx) == half and (y - top) % 2)
                put(pixels, x + dx, y, (220, 232, 250) if snowy else (24, 90, 66))
    for x in range(WIDTH):              # snowy ground
        drift = round(0.6 + 0.6 * math.sin(x / 4))
        for y in range(PIXELS - 2 - drift, PIXELS):
            put(pixels, x, y, (226, 235, 252) if y < PIXELS - 1 else (184, 198, 232))


def snowflakes(t):
    """Map of (column, row) to the flake drawn there at time t."""
    flakes = {}
    for i in range(70):
        speed = 1.2 + 2 * noise(i, 3)
        row = int((noise(i, 4) * HEIGHT + t * speed) % HEIGHT)
        sway = 1.5 * math.sin(t * 0.8 + i)
        column = int(noise(i, 5) * WIDTH + sway) % WIDTH
        flakes[column, row] = "*" if i % 11 == 0 else "•" if i % 4 == 0 else "·"
    return flakes


def render(t):
    """The scene at time t as HEIGHT rows of (character, foreground, background)."""
    pixels = [None] * PIXELS
    draw_sky(pixels, t)
    sky = [row[:] for row in pixels]
    draw_village(pixels, t)
    draw_balloon(pixels, t)
    draw_penguin_and_basket(pixels, t)
    flakes = snowflakes(t)
    frame = []
    for row in range(HEIGHT):
        cells = []
        for x in range(WIDTH):
            upper, lower = pixels[row * 2][x], pixels[row * 2 + 1][x]
            open_sky = upper == sky[row * 2][x] and lower == sky[row * 2 + 1][x]
            if open_sky and (x, row) in flakes:
                cells.append((flakes[x, row], (232, 240, 255), upper))
            else:
                cells.append(("▀", upper, lower))
        frame.append(cells)
    return frame


def to_ansi(cells):
    """One row of cells as text with 24-bit colour codes."""
    parts, last = [], None
    for char, fg, bg in cells:
        if (fg, bg) != last:
            parts.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))
            last = (fg, bg)
        parts.append(char)
    return "".join(parts) + RESET


def screen(t, columns, lines):
    """The frame at time t, cut to fit a terminal of the given size."""
    frame = render(t)[-max(1, lines):]
    return "\n".join(to_ansi(row[:max(1, columns)]) for row in frame)


def animate(out):
    start = time.monotonic()
    size = None
    try:
        out.write("\x1b[?1049h\x1b[?25l")
        while True:
            now = shutil.get_terminal_size((WIDTH, 24))
            clear = "\x1b[2J" if now != size else ""
            size = now
            out.write(clear + "\x1b[H" + screen(time.monotonic() - start, *size))
            out.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print("\n".join(to_ansi(row) for row in render(3.0)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
