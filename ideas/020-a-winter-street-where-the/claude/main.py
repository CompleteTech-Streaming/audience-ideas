"""A winter street where the lamps switch on one after another."""

import sys
import time

WIDTH, HEIGHT = 60, 18
LAMPS = (2, 15, 29, 44, 57)  # column of each lamp post
LAMP_ROW = 7
FIRST_ON, GAP, RAMP, HOLD = 1.0, 1.2, 0.8, 5.0
CYCLE = FIRST_ON + GAP * len(LAMPS) + HOLD
FPS = 10

WARM = (255, 190, 90)
SNOW = (196, 210, 235)
WALLS = ((74, 46, 62), (44, 62, 84), (82, 52, 44), (46, 70, 66))
# left column, width, roof row
HOUSES = ((3, 11, 7), (17, 11, 5), (31, 12, 8), (46, 10, 6))


def mix(a, b, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def lamp_levels(t):
    """Brightness of each lamp (0 to 1) at t seconds; left lamp goes first."""
    t %= CYCLE
    return [max(0.0, min(1.0, (t - FIRST_ON - GAP * i) / RAMP))
            for i in range(len(LAMPS))]


def nearest_level(levels, x):
    return levels[min(range(len(LAMPS)), key=lambda i: abs(LAMPS[i] - x))]


def draw_sky(grid, t):
    for y in range(HEIGHT):
        sky = mix((8, 12, 34), (36, 42, 82), y / 12)
        for x in range(WIDTH):
            grid[y][x] = [" ", sky, sky]
    for i in range(34):
        x, y = (i * 23 + 7) % WIDTH, (i * 7) % 6
        twinkle = (i + int(t * 2)) % 7 == 0
        put(grid, x, y, "+" if twinkle else "·",
            (255, 255, 235) if twinkle else (140, 150, 190))
    moon = (250, 240, 200)
    for y, x, text in ((0, 48, "▄██▄"), (1, 47, "███▀"), (2, 48, "▀██▀")):
        for n, char in enumerate(text):
            put(grid, x + n, y, char, moon)


def put(grid, x, y, char, fg=None, bg=None):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        cell = grid[y][x]
        cell[0] = char
        cell[1] = fg or cell[1]
        cell[2] = bg or cell[2]


def draw_houses(grid, levels):
    for number, (left, width, roof) in enumerate(HOUSES):
        wall = WALLS[number % len(WALLS)]
        # A snowy gable, three rows high, narrowing towards the top.
        for step in range(3):
            inset = 4 - 2 * step
            first, last = left + inset, left + width - 1 - inset
            y = roof + step
            for x in range(first, last + 1):
                put(grid, x, y, " ", bg=wall)
            for x, char in ((first, "▟"), (first + 1, "▀"),
                            (last - 1, "▀"), (last, "▙")):
                put(grid, x, y, char, SNOW,
                    wall if char == "▀" else None)
            if step == 0:
                for x in range(first + 1, last):
                    put(grid, x, y, "▄" if x in (first + 1, last - 1) else "█",
                        SNOW)
        for y in range(roof + 3, 13):
            for x in range(left, left + width):
                put(grid, x, y, " ", bg=wall)
        put(grid, left + 3, roof, "▐", (130, 70, 60))
        put(grid, left + 3, roof - 1, "▂", SNOW)
        # Windows light up after the closest lamp does.
        for y in range(roof + 3, 11, 2):
            for x in range(left + 2, left + width - 3, 4):
                level = nearest_level(levels, x)
                glass = mix((24, 30, 52), (255, 206, 104), (level - 0.5) * 2)
                put(grid, x, y, "▌", wall, glass)
                put(grid, x + 1, y, "▐", wall, glass)
        door = left + width // 2
        for y in (11, 12):
            put(grid, door, y, " ", bg=(34, 24, 30))
            put(grid, door + 1, y, " ", bg=(34, 24, 30))
        put(grid, door, 11, "❀", (90, 170, 100))
        put(grid, door + 1, 12, "•", (230, 190, 90))


def draw_ground(grid):
    for y in range(13, HEIGHT):
        road = y in (15, 16)
        base = (58, 64, 92) if road else (150, 166, 204)
        for x in range(WIDTH):
            grid[y][x] = [" ", SNOW, base]
    for x in range(WIDTH):
        put(grid, x, 13, "▔", (232, 240, 255))
        put(grid, x, 15, "▔", (190, 200, 228))
        if x % 3:
            put(grid, x, 16, "═" if x % 11 else "─", (104, 112, 146))
        if (x * 7) % 13 == 0:
            put(grid, x, 17, "▁", (232, 240, 255))


def draw_glow(grid, levels):
    """Tint the scene around each lamp head and on the snow below it."""
    for column, level in zip(LAMPS, levels):
        if not level:
            continue
        for y in range(HEIGHT):
            for x in range(column - 9, column + 10):
                if not 0 <= x < WIDTH:
                    continue
                halo = 1 - (((x - column) / 7) ** 2
                            + ((y - LAMP_ROW) / 3.5) ** 2) ** 0.5
                pool = 1 - (((x - column) / 8) ** 2
                            + ((y - 14) / 2.6) ** 2) ** 0.5
                cone = 0.0
                if LAMP_ROW < y < 13:
                    spread = 1 + (y - LAMP_ROW) * 0.8
                    cone = 0.22 * max(0.0, 1 - abs(x - column) / spread)
                amount = level * max(halo * 0.6, pool * 0.75, cone)
                if amount > 0:
                    cell = grid[y][x]
                    cell[2] = mix(cell[2], WARM, amount)
                    if cell[0] != " ":
                        cell[1] = mix(cell[1], WARM, amount * 0.7)


def draw_lamps(grid, levels):
    iron = (16, 18, 28)
    for column, level in zip(LAMPS, levels):
        glass = mix((70, 78, 104), (255, 238, 170), level)
        put(grid, column, LAMP_ROW - 1, "▲", iron)
        put(grid, column - 1, LAMP_ROW - 1, "▁", SNOW)
        put(grid, column + 1, LAMP_ROW - 1, "▁", SNOW)
        put(grid, column - 1, LAMP_ROW, "▐", iron)
        put(grid, column, LAMP_ROW, "█", glass)
        put(grid, column + 1, LAMP_ROW, "▌", iron)
        put(grid, column, LAMP_ROW + 1, "▀", iron)
        for y in range(LAMP_ROW + 2, 14):
            put(grid, column, y, "┃", iron)
        put(grid, column - 1, 14, "▝", iron)
        put(grid, column, 14, "▀", iron)
        put(grid, column + 1, 14, "▘", iron)


def draw_snow(grid, t):
    for i in range(42):
        speed = 1.0 + (i % 3) * 0.5
        y = int(i * 5.3 + t * speed) % HEIGHT
        x = int(i * 17.7 + (t + i) % 4 // 2 + t * 0.4) % WIDTH
        if grid[y][x][0] == " ":
            put(grid, x, y, "*" if i % 7 == 0 else "·", (235, 242, 255))


def scene(t):
    """The whole street at t seconds, as HEIGHT rows of [char, fg, bg]."""
    grid = [[None] * WIDTH for _ in range(HEIGHT)]
    levels = lamp_levels(t)
    draw_sky(grid, t)
    draw_houses(grid, levels)
    draw_ground(grid)
    draw_glow(grid, levels)
    draw_lamps(grid, levels)
    draw_snow(grid, t)
    return grid


def render(grid):
    lines = []
    for row in grid:
        parts, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                last = (fg, bg)
                parts.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    start = time.monotonic()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            # No newline after the last row, so an 18-row screen never scrolls.
            out.write("\x1b[H" + render(scene(time.monotonic() - start)))
            out.flush()
            time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(render(scene(CYCLE - 1)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
