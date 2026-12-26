"""A winter street where the lamps switch on one after another."""
import math
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
LAMPS = (6, 18, 30, 42, 54)
GROUND = 13          # first row of snow
STEP = 1.1           # seconds between two lamps
FIRST = 1.0          # seconds of dusk before the first lamp
HOLD = 6.0           # seconds with the whole street lit
CYCLE = FIRST + STEP * len(LAMPS) + HOLD
WARM = (255, 176, 74)

# (left, width, roof row, wall colour)
HOUSES = (
    (0, 11, 7, (58, 38, 52)), (11, 13, 5, (34, 50, 68)),
    (24, 11, 8, (62, 44, 40)), (35, 13, 6, (40, 46, 72)),
    (48, 12, 7, (36, 56, 58)),
)


def mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def levels_at(t):
    """Brightness (0..1) of every lamp at second t; the show repeats."""
    t %= CYCLE
    levels = []
    for i in range(len(LAMPS)):
        age = t - (FIRST + i * STEP)
        if age < 0:
            level = 0.0
        elif age < 0.45:  # a short flicker as the lamp catches
            level = (0.7, 0.15, 0.85)[int(age / 0.15) % 3]
        else:
            level = 1.0
        # everything dims together just before the show starts again
        levels.append(level * min(1.0, (CYCLE - t) / 0.8))
    return levels


def glow(x, y, levels):
    """How much lamp light reaches the cell at x, y."""
    total = 0.0
    for lx, level in zip(LAMPS, levels):
        if not level:
            continue
        halo = math.hypot(x - lx, (y - 7) * 2)
        light = max(0.0, 1 - halo / 9) ** 1.6 * 0.75
        if y > 7:  # cone of light under the lamp
            spread = 1.5 + (y - 7) * 0.65
            light += max(0.0, 1 - abs(x - lx) / spread) * 0.22
        if y >= GROUND:  # pool of light on the snow
            pool = math.hypot((x - lx) / 7.5, (y - 14) / 2.6)
            light += max(0.0, 1 - pool) * 0.85
        total += light * level
    return min(1.0, total)


def scene(levels, t=0.0):
    """Return HEIGHT rows of WIDTH cells, each [char, colour, background]."""
    lit = sum(levels) / len(levels)
    grid = []
    for y in range(HEIGHT):
        if y < GROUND:
            back = mix((8, 11, 34), (38, 48, 92), y / GROUND)
        else:
            back = mix((112, 130, 174), (66, 80, 124), (y - GROUND) / 4)
        grid.append([[" ", back, back] for _ in range(WIDTH)])

    def put(x, y, char, colour=None, back=None):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            cell = grid[y][x]
            cell[0] = char
            if colour:
                cell[1] = colour
            if back:
                cell[2] = back

    rng = random.Random(7)
    for _ in range(38):  # stars
        x, y, phase = rng.randrange(WIDTH), rng.randrange(6), rng.random() * 6
        shine = 0.5 + 0.5 * math.sin(t * 1.7 + phase)
        put(x, y, rng.choice("··.+"), mix((100, 110, 160), (240, 240, 255), shine))
    moon = (250, 240, 200)
    for dx, dy, char in ((0, 0, "▄"), (1, 0, "█"), (2, 0, "▀"),
                         (0, 1, "▀"), (1, 1, "█"), (2, 1, "▄")):
        put(52 + dx, 1 + dy, char, moon)

    for n, (left, width, roof, wall) in enumerate(HOUSES):
        snow = (188, 202, 236)
        chimney = left + 2 + n % 2 * (width - 6)
        brick = mix(wall, (130, 70, 60), 0.6)
        for i, smoke in enumerate("∙··"):
            drift = int(math.sin(t * 1.3 + n + i) + i * 0.7)
            put(chimney + drift, roof - 3 - i, smoke, (150, 158, 190))
        for x in range(left, left + width):
            edge = x in (left, left + width - 1)
            put(x, roof, "▗" if x == left else "▖" if edge else "▄", snow)
            put(x, roof + 1, "▀", snow, wall)
            for y in range(roof + 2, GROUND):
                put(x, y, " ", back=wall)
            put(x, GROUND - 1, "▁", snow)
        for x in range(left + 2, left + width - 2):  # snowy ridge
            end = x in (left + 2, left + width - 3)
            char = "▄" if not end else "▗" if x == left + 2 else "▖"
            put(x, roof - 1, char, snow)
            put(x, roof, "█", snow)
        put(chimney, roof - 2, "▄", snow, brick)
        put(chimney, roof - 1, "█", brick)
        for wy in range(roof + 2, GROUND - 1, 2):
            # one window each side, clear of the lamp post in the middle
            for wx in (left + 2, left + width - 4):
                # a window wakes when the nearest lamp is on
                near = min(range(len(LAMPS)), key=lambda i: abs(LAMPS[i] - wx))
                on = (wx + wy + n) % 5 != 0 and levels[near] > 0.9
                pane = (255, 208, 112) if on else (16, 20, 40)
                put(wx, wy, "▐", pane)
                put(wx + 1, wy, "▌", pane)

    # a little pine between two lamps
    for y, row in enumerate(("  ▲  ", " ▟█▙ ", "▟███▙", "  █  "), GROUND - 2):
        for x, char in enumerate(row, 10):
            if char != " ":
                trunk = y == GROUND + 1
                put(x, y, char, (96, 66, 50) if trunk else (38, 104, 82))

    for x, y in ((2, 16), (5, 15), (9, 16), (12, 15), (16, 16), (19, 15)):
        put(x, y, "∙", (60, 72, 112))  # footprints

    # a snowman with a red scarf
    white = (226, 234, 250)
    for x, y, char, colour in (
            (47, 12, "▄", (30, 30, 44)), (47, 13, "█", white),
            (46, 14, "▝", (214, 66, 70)), (47, 14, "▀", (214, 66, 70)),
            (48, 14, "▘", (214, 66, 70)), (46, 15, "▐", white),
            (47, 15, "█", white), (48, 15, "▌", white)):
        put(x, y, char, colour)

    # light falls on everything drawn so far
    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            light = glow(x, y, levels)
            if y >= GROUND:
                cell[2] = mix(cell[2], (255, 214, 140), light * 0.85)
            else:
                cell[2] = mix(cell[2], WARM, light * 0.55)
            if cell[0] != " ":
                cell[1] = mix(cell[1], WARM, light * 0.4)

    for x, level in zip(LAMPS, levels):
        iron = mix((10, 12, 24), (74, 54, 40), level)
        glass = mix((52, 62, 96), (255, 236, 160), level)
        for dx, char in zip((-1, 0, 1), "▄█▄"):
            put(x + dx, 6, char, iron)
        put(x - 1, 7, "▐", glass)
        put(x, 7, "█", mix(glass, (255, 255, 232), level))
        put(x + 1, 7, "▌", glass)
        put(x, 8, "▀", iron)
        for y in range(9, 15):
            put(x, y, "┃", iron)
        put(x - 1, 14, "▗", iron)
        put(x, 14, "█", iron)
        put(x + 1, 14, "▖", iron)

    for _ in range(34):  # falling snow
        x0, y0 = rng.randrange(WIDTH), rng.random() * HEIGHT
        speed, phase = 0.8 + rng.random() * 1.4, rng.random() * 6
        y = int(y0 + t * speed) % HEIGHT
        x = int(x0 + math.sin(t + phase) * 1.5) % WIDTH
        if grid[y][x][0] == " ":
            flake = mix((170, 184, 220), (255, 255, 255), lit)
            put(x, y, rng.choice("·*·"), flake)
    return grid


def paint(grid):
    """Turn a grid into text with 24-bit ANSI colours."""
    lines = []
    for row in grid:
        parts, last = [], None
        for char, colour, back in row:
            if (colour, back) != last:
                parts.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (colour + back))
                last = (colour, back)
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    start = time.monotonic()
    try:
        # alternate screen, hidden cursor, no line wrap
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        while True:
            t = time.monotonic() - start
            out.write("\x1b[H" + paint(scene(levels_at(t), t)))
            out.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(paint(scene([1.0] * len(LAMPS), 2.0)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
