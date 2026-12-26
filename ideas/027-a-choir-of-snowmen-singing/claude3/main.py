"""A choir of snowmen singing under a streetlamp."""
import math
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = (ROWS - 1) * 2  # two pixels per text row; the last row holds the words
BEAT = 0.5  # seconds per syllable

SNOW = (236, 242, 252)
SHADE = (176, 192, 224)
COAL = (28, 30, 44)
CARROT = (255, 140, 40)
TWIG = (130, 88, 56)
IRON = (62, 70, 92)
GLOW = (255, 214, 130)
RED, GREEN, BLUE, PLUM, GOLD = (214, 52, 66), (40, 150, 96), (66, 120, 220), (150, 80, 180), (240, 184, 50)
HAT = (88, 72, 124)

# centre x, body centre y, body radius, head radius, hat, hat colour, scarf colour
CHOIR = (
    (7, 27, 5.8, 4.4, "top", HAT, RED),
    (18, 28, 5.0, 4.0, "bobble", GREEN, GOLD),
    (30, 30, 3.6, 3.4, "bobble", RED, GREEN),
    (42, 28, 5.0, 4.0, "muffs", PLUM, BLUE),
    (53, 27, 5.8, 4.4, "top", HAT, GREEN),
)

SONG = (
    "Snow is fall-ing soft and slow",
    "Lamp-light paints a gold-en glow",
    "Sing with us, the night is bright",
    "Warm-est wish-es, all good-night",
)


def syllables(line):
    """Split a line into pieces that join back to the line without hyphens."""
    parts = []
    for word in line.split(" "):
        pieces = word.split("-")
        pieces[-1] += " "
        parts += pieces
    parts[-1] = parts[-1].rstrip()
    return parts


def lyric_at(t):
    """Return (syllables, index being sung); index is None during a breath."""
    lines = [syllables(line) for line in SONG]
    beat = int(t / BEAT) % sum(len(parts) + 2 for parts in lines)
    for parts in lines:
        if beat < len(parts) + 2:
            return parts, beat if beat < len(parts) else None
        beat -= len(parts) + 2
    raise AssertionError("beat outside the song")


def mouth_open(singer, t):
    """How wide a mouth is: 0 closed, 1 small, 2 wide."""
    if lyric_at(t)[1] is None:
        return 0
    return 2 if (int(t / BEAT) + singer) % 3 else 1


def mix(a, b, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def put(pixels, x, y, colour):
    x, y = math.floor(x), math.floor(y)
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pixels[y][x] = colour


def rect(pixels, x0, y0, x1, y1, colour):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(pixels, x, y, colour)


def ball(pixels, cx, cy, r):
    """A snowball, lit from above by the lamp."""
    lx = 0.35 if cx < 30 else -0.35 if cx > 30 else 0.0
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            if dx * dx + dy * dy <= r * r:
                dark = ((dx / r - lx) ** 2 + (dy / r + 0.45) ** 2) - 0.45
                put(pixels, x, y, mix(SNOW, SHADE, dark))


def background(t):
    pixels = []
    for y in range(HEIGHT):
        row = []
        for x in range(WIDTH):
            colour = mix((8, 12, 38), (30, 40, 84), y / HEIGHT)
            spread = 5 + y * 1.0
            off = abs(x + 0.5 - 30) / spread
            if y >= 6 and off < 1:
                colour = mix(colour, GLOW, 0.26 * (1 - off * off))
            halo = math.hypot(x + 0.5 - 30, y + 0.5 - 4)
            colour = mix(colour, GLOW, 0.6 * max(0.0, 1 - halo / 11) ** 1.5)
            if y >= 31:  # the snowy ground, warm where the light lands
                colour = mix((150, 170, 214), (255, 232, 180), 1 - abs(x - 30) / 32)
                if y > 31 + math.sin(x * 0.45):
                    colour = mix(colour, (255, 255, 255), 0.35)
            row.append(colour)
        pixels.append(row)
    for i in range(22):  # twinkling stars, away from the lamp
        x, y = (i * 37 + 3) % WIDTH, (i * 11) % 13
        if abs(x - 30) > 11:
            bright = 0.35 + 0.3 * math.sin(t * 2 + i * 1.7)
            put(pixels, x, y, mix(pixels[y][x], (255, 255, 255), bright))
    return pixels


def lamp(pixels):
    rect(pixels, 29, 8, 30, 31, IRON)
    rect(pixels, 28, 0, 31, 0, IRON)
    rect(pixels, 26, 1, 33, 1, IRON)
    rect(pixels, 27, 2, 32, 6, (255, 224, 140))
    rect(pixels, 29, 3, 30, 5, (255, 250, 220))
    rect(pixels, 27, 7, 32, 7, IRON)


def snowman(pixels, index, t):
    cx, by, br, hr, hat, hat_colour, scarf = CHOIR[index]
    opening = mouth_open(index, t)
    sway = 0 if index == 2 else round(math.sin(t * math.pi + (index > 2) * math.pi))
    hx = cx + sway
    hy = int(by - br - hr + 1.8)
    r = int(hr)
    for side in (-1, 1):  # twig arms, lifted on the loud notes
        lift = 1 if opening == 2 else 0
        for step in range(4 if br > 4 else 3):
            x = cx + side * (br - 1 + step) - (side < 0)
            y = by - 3 - step * (0.4 + 0.4 * lift)
            put(pixels, x, y, TWIG)
        put(pixels, x, y - 1, TWIG)
    ball(pixels, cx, by, br)
    ball(pixels, hx, hy, hr)
    for y in (by - 1, by + 2):
        if y < 31:
            put(pixels, cx, y, COAL)
    neck = int(by - br)
    rect(pixels, hx - r + 1, neck, hx + r - 2, neck + 1, scarf)
    rect(pixels, hx + 1, neck + 2, hx + 2, neck + 3, mix(scarf, COAL, 0.2))
    eye = hy - 2
    put(pixels, hx - 2, eye, COAL)
    put(pixels, hx + 1, eye, COAL)
    nose = -1 if cx > 30 else 0
    put(pixels, hx + nose, eye + 1, CARROT)
    put(pixels, hx + nose + (1 if cx < 30 else -1 if cx > 30 else 0), eye + 1, CARROT)
    if opening:
        rect(pixels, hx - 1, eye + 2, hx, eye + 1 + opening, COAL)
    else:
        rect(pixels, hx - 1, eye + 3, hx, eye + 3, COAL)
    top = int(hy - hr)
    if hat == "top":
        rect(pixels, hx - r, top, hx + r - 1, top, hat_colour)
        rect(pixels, hx - r + 2, top - 4, hx + r - 3, top - 1, hat_colour)
        rect(pixels, hx - r + 2, top - 1, hx + r - 3, top - 1, scarf)
    elif hat == "bobble":
        rect(pixels, hx - r + 1, top, hx + r - 2, top + 1, hat_colour)
        rect(pixels, hx - r + 2, top - 1, hx + r - 3, top - 1, hat_colour)
        rect(pixels, hx - 1, top - 3, hx, top - 2, SNOW)
    else:
        rect(pixels, hx - r + 1, top, hx + r - 2, top, hat_colour)
        for x in (hx - r, hx + r - 2):
            rect(pixels, x, eye - 1, x + 1, eye + 1, hat_colour)


def flakes(t):
    """Positions of the falling snow, as (column, row) text cells."""
    for i in range(34):
        speed = 1.2 + (i % 5) * 0.35
        x = (i * 23 + 5 + round(1.5 * math.sin(t + i))) % WIDTH
        y = int(i * 7.3 + t * speed) % (ROWS - 2)
        yield x, y


def notes(t):
    """Music notes rising from the singers, as (column, row, symbol, colour)."""
    colours = (GOLD, (130, 220, 160), (255, 130, 150), (140, 190, 255), (220, 160, 255))
    # gaps between hats, so notes never cover a face
    starts = (13, 2, 36, 46, 58)
    for i, x in enumerate(starts):
        if lyric_at(t)[1] is None:
            continue
        age = (t * 1.6 + i * 1.9) % 6
        drift = round(math.sin(age * 1.8 + i))
        yield min(WIDTH - 1, max(0, x + drift)), 7 - int(age), "♪♫"[i % 2], colours[i]


def frame(t):
    """The scene at time t: ROWS lists of WIDTH (char, fg, bg) cells."""
    pixels = background(t)
    sky = [row[:] for row in pixels]
    lamp(pixels)
    for index in range(len(CHOIR)):
        snowman(pixels, index, t)
    grid = []
    for row in range(ROWS - 1):
        top, low = pixels[row * 2], pixels[row * 2 + 1]
        grid.append([("▀", top[x], low[x]) for x in range(WIDTH)])

    def stamp(x, y, char, colour):
        # only over open sky, so nothing covers the choir or the lamp
        if all(pixels[p][x] == sky[p][x] for p in (y * 2, y * 2 + 1)):
            grid[y][x] = (char, colour, mix(sky[y * 2][x], sky[y * 2 + 1][x], 0.5))

    for i, (x, y) in enumerate(flakes(t)):
        stamp(x, y, "·*•"[i % 7 % 3], (214, 226, 255))
    for x, y, symbol, colour in notes(t):
        stamp(x, y, symbol, colour)
    grid.append(words(t))
    return grid


def words(t):
    parts, now = lyric_at(t)
    night = (16, 22, 50)
    text = "".join(parts)
    row = [(" ", SNOW, night)] * WIDTH
    x = (WIDTH - len(text)) // 2
    row[x - 2] = ("♪", GOLD, night)
    row[x + len(text) + 1] = ("♪", GOLD, night)
    for i, part in enumerate(parts):
        colour = (255, 220, 90) if i == now else SNOW if now is None or i < now else (130, 145, 190)
        for char in part:
            row[x] = (char, colour, night)
            x += 1
    return row


def render(grid):
    """Turn a grid into lines of ANSI true-colour text."""
    lines = []
    for row in grid:
        out, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                out.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))
                last = (fg, bg)
            out.append(char)
        lines.append("".join(out) + "\x1b[0m")
    return lines


def animate(out):
    start = time.monotonic()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        while True:
            lines = render(frame(time.monotonic() - start))
            out.write("".join("\x1b[%d;1H%s" % (n, line) for n, line in enumerate(lines, 1)))
            out.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(frame(2.7))))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
