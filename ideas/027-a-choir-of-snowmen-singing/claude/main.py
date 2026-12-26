"""A choir of snowmen singing under a streetlamp."""
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
LAMP_X = 30
GROUND = 15
BEAT = 0.6  # seconds per sung syllable

# An original little song. Each word or syllable takes one beat.
SONG = (
    "Snow is fall- ing soft and slow,",
    "lamp- light paints a gold- en glow,",
    "sing with me the whole night long,",
    "ev- ery flake can hear our song.",
)

# Centre column, scarf colour, hat colour, short singer?
SINGERS = (
    (6, 196, 236, False),
    (18, 40, 88, False),
    (30, 220, 24, True),
    (42, 39, 236, False),
    (54, 170, 22, False),
)

SNOW, COAL, CARROT, WOOD = 255, 16, 208, 137


def beat_at(t):
    """Return (line number, word number) being sung at time t."""
    total = sum(len(line.split()) + 1 for line in SONG)  # +1 is a breath
    step = int(t / BEAT) % total
    for number, line in enumerate(SONG):
        length = len(line.split()) + 1
        if step < length:
            return number, step
        step -= length


def mouth_at(t, singer):
    line, word = beat_at(t)
    if word >= len(SONG[line].split()):
        return "‿"  # smile during the breath
    return "Oo0o"[(int(t / BEAT * 2) + singer) % 4]


def in_light(x, y):
    return 2 <= y and abs(x - LAMP_X) <= 4 + (y - 2) * 1.75


def background(x, y):
    if y >= GROUND:
        return 144 if in_light(x, y) else 67
    if in_light(x, y):
        spread = abs(x - LAMP_X) / (4 + (y - 2) * 1.75)
        return 94 if spread < 0.4 else 95 if spread < 0.75 else 60
    return 17


def put(grid, x, y, text, colour, solid=False):
    """Draw text, clipped to the picture. Spaces show through unless solid."""
    for i, char in enumerate(text):
        if 0 <= x + i < WIDTH and 0 <= y < HEIGHT and (solid or char != " "):
            cell = grid[y][x + i]
            cell[0], cell[1] = char, colour


def body(grid, x, y, inside):
    """One snowball row: coloured edges around a white middle."""
    half = len(inside) // 2
    put(grid, x - half - 1, y, "▐", SNOW)
    for i, char in enumerate(inside):
        cell = grid[y][x - half + i]
        cell[:] = [char, COAL, SNOW]
    put(grid, x - half + len(inside), y, "▌", SNOW)


def snowman(grid, t, number, x, scarf, hat, short):
    line, word = beat_at(t)
    # The choir sways: heads lean one way, then the other.
    sway = (-1, 0, 1, 0)[(int(t / BEAT) + number) % 4] if t >= 0 else 0
    top = 9 if short else 7
    head = x + sway
    put(grid, head - 1, top, "▄█▄", hat)
    put(grid, head - 3, top + 1, "▀▀▀▀▀▀▀", hat)
    body(grid, head, top + 2, " • • ")
    body(grid, head, top + 3, "  " + mouth_at(t, number) + "  ")
    nose = grid[top + 2][head]
    nose[0], nose[1] = "▾", CARROT
    put(grid, head - 3, top + 4, "≈≈≈≈≈≈≈", scarf, True)
    body(grid, x, top + 5, "  •  " if short else "   •   ")
    if not short:
        body(grid, x, top + 6, "   •   ")
        body(grid, x, top + 7, "       ")
        put(grid, head + 1, top + 5, "▌", scarf)
        grid[top + 5][head + 1][2] = SNOW
    # A rounded base resting on the snow.
    base = top + (6 if short else 8)
    put(grid, x - (3 if short else 4), base,
        "▝" + "▀" * (5 if short else 7) + "▘", SNOW)
    # Stick arms lift on every other word.
    up = (word + number) % 2 == 0
    reach = 4 if short else 5
    put(grid, x - reach, top + 5, "\\" if up else "─", WOOD)
    put(grid, x + reach, top + 5, "/" if up else "─", WOOD)


def lamp(grid):
    put(grid, LAMP_X, 0, "▲", 245)
    put(grid, LAMP_X - 3, 1, "▗▟███▙▖", 245)
    for y in (2, 3):
        put(grid, LAMP_X - 2, y, "▐", 245)
        for x in range(LAMP_X - 1, LAMP_X + 2):
            grid[y][x] = [" ", 230, 230 if x == LAMP_X else 222]
        put(grid, LAMP_X + 2, y, "▌", 245)
    put(grid, LAMP_X - 2, 4, "▝▀█▀▘", 245)
    for y in range(5, GROUND):
        put(grid, LAMP_X, y, "┃", 250)
    put(grid, LAMP_X - 1, GROUND - 1, "▄█▄", 250)


def flakes(grid, t):
    rng = random.Random(27)
    for _ in range(46):
        x, start = rng.randrange(WIDTH), rng.uniform(0, GROUND)
        speed, char = rng.uniform(0.7, 2.0), rng.choice("··•*∙")
        y = int((start + t * speed) % GROUND)
        cell = grid[y][(x + int(t * 0.8 + start) % 3 - 1) % WIDTH]
        if cell[0] == " " and cell[2] not in (222, 230):
            cell[0], cell[1] = char, 230 if in_light(x, y) else 153


def notes(grid, t):
    for number, (x, scarf, _, short) in enumerate(SINGERS):
        rise = (t / BEAT + number * 1.7) % 4
        y = (8 if short else 6) - int(rise)
        column = x + (5 if x <= LAMP_X else -5) + int(rise) % 2
        if short:
            column = x + 3 + int(rise) % 2
        put(grid, column, y, "♪♫"[number % 2], scarf)


def lyrics(grid, t):
    number, current = beat_at(t)
    words = SONG[number].split()
    # Join syllables that end in "-" back into whole words.
    shown = [w[:-1] if w.endswith("-") else w + " " for w in words]
    x = (WIDTH - len("".join(shown).rstrip())) // 2
    put(grid, x - 3, HEIGHT - 1, "♪", 220)
    for i, part in enumerate(shown):
        put(grid, x, HEIGHT - 1, part, 226 if i <= current else 250)
        x += len(part)
    put(grid, x + 1, HEIGHT - 1, "♪", 220)


def render(t):
    """Return the picture at time t: HEIGHT rows of [char, fg, bg] cells."""
    grid = [[[" ", SNOW, background(x, y)] for x in range(WIDTH)]
            for y in range(HEIGHT)]
    for x, y, star in ((3, 1, "✦"), (12, 3, "·"), (19, 0, "·"), (44, 1, "·"),
                       (50, 4, "✦"), (57, 0, "·"), (8, 5, "·"), (40, 3, "·")):
        put(grid, x, y, star, 189)
    for x in range(WIDTH):
        grid[HEIGHT - 1][x][2] = 17
        if x % 11 == 4:
            put(grid, x, GROUND + 1, "˙", 255)
    lamp(grid)
    flakes(grid, t)
    for number, singer in enumerate(SINGERS):
        snowman(grid, t, number, *singer)
    notes(grid, t)
    lyrics(grid, t)
    return grid


def to_ansi(grid):
    rows = []
    for row in grid:
        out, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                out.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            out.append(char)
        rows.append("".join(out) + "\x1b[0m")
    return "\n".join(rows)


def animate(out):
    # Alternate screen, hidden cursor, no line wrapping.
    out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
    start = time.monotonic()
    try:
        while True:
            out.write("\x1b[H" + to_ansi(render(time.monotonic() - start)))
            out.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(to_ansi(render(2.7)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        pass
