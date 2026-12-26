"""A squirrel skiing down a snowy rooftop. Ctrl+C to stop."""
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
ROOF_END = 40          # last column of the roof
GROUND = HEIGHT - 1
RIDE, FLIGHT, REST = 46, 16, 14
CYCLE = RIDE + FLIGHT + REST

STAR, MOON, FLAKE, SNOW = 229, 230, 255, 231
ROOF, ROOF_DARK, BRICK, WALL = 167, 131, 130, 95
GLASS, FUR, BELLY, TAIL = 221, 208, 223, 172
SCARF, SKI, TREE, SMOKE = 196, 51, 29, 246

SPRITE = [
    " ▄▓▓▄",
    "▓▓▀▀▓▓ ▲ ▲",
    "▓▓    (  •>",
    "▀▓▓▄ ≈≈≈╯",
    "  ▀▓▓(░░)─╲",
    "      ╯ ╰  ╲",
]


def surface(x):
    """Row of the snow on the roof at column x."""
    return 7 + x * 7 // ROOF_END


def put(grid, x, y, text, colour, skip_spaces=True):
    """Draw text, silently dropping anything outside the picture."""
    for i, ch in enumerate(text):
        if 0 <= x + i < WIDTH and 0 <= y < HEIGHT and not (skip_spaces and ch == " "):
            grid[y][x + i] = (ch, colour)


def squirrel_position(tick):
    """Return (column of the ski centre, row of the skis, phase)."""
    t = tick % CYCLE
    if t < RIDE:
        x = 9 + round((ROOF_END - 9) * (t / RIDE) ** 1.3)
        return x, surface(x) - 1, "ride"
    if t < RIDE + FLIGHT:
        p = (t - RIDE) / FLIGHT
        start = surface(ROOF_END) - 1
        x = ROOF_END + round(9 * p)
        y = round(start + (GROUND - 1 - start) * p - 16 * p * (1 - p))
        return x, y, "fly"
    return ROOF_END + 9, GROUND - 1, "rest"


def draw_sky(grid, tick):
    rng = random.Random(7)
    for i in range(22):
        x, y = rng.randrange(WIDTH), rng.randrange(9)
        put(grid, x, y, "+" if (tick // 4 + i) % 9 == 0 else "·", STAR)
    for row, part in enumerate(["▄██▄", "███ ", "▀██▀"]):
        put(grid, 52, 1 + row, part, MOON)


def draw_snowfall(grid, tick):
    rng = random.Random(3)
    for i in range(34):
        x, y, speed = rng.randrange(WIDTH), rng.randrange(HEIGHT), rng.choice((2, 3, 4))
        fy = (y + tick // speed) % HEIGHT
        fx = (x + (tick + i * 5) // 11 % 3) % WIDTH
        if grid[fy][fx][0] == " ":
            put(grid, fx, fy, "*" if speed == 2 else "·", FLAKE)


def draw_house(grid, tick):
    for x in range(ROOF_END + 1):
        top = surface(x)
        step = x > 0 and surface(x - 1) != top
        put(grid, x, top, "▄" if step else "█", SNOW)
        for y in range(top + 1, min(top + 3, HEIGHT)):
            shingle = "▚" if (x + y * 2) % 4 < 2 else "▞"
            put(grid, x, y, shingle, ROOF if y == top + 1 else ROOF_DARK)
        for y in range(top + 3, HEIGHT):
            if 2 <= x <= ROOF_END - 3:
                put(grid, x, y, "▒", WALL)
        if x % 5 == 2 and x > 2:
            put(grid, x, top + 3, "╹" if x % 2 else "╵", FLAKE)
    for x in (6, 17):
        put(grid, x, 14, "┌─┬─┐", BRICK)
        put(grid, x, 15, "│▓│▓│", GLASS)
        put(grid, x, 16, "└─┴─┘", BRICK)
    put(grid, 30, 15, "╭──╮", BRICK)
    put(grid, 30, 16, "│ •│", BRICK, skip_spaces=False)
    put(grid, 30, 17, "│  │", BRICK, skip_spaces=False)


def draw_chimney(grid, tick):
    put(grid, 1, 3, "▄▄▄▄", SNOW)
    for y in range(4, surface(2)):
        put(grid, 1, y, "▓▓▓▓", BRICK)
    for i in range(3):
        phase = (tick // 3 + i * 2) % 6
        put(grid, 3 + phase // 2 + i, 2 - phase // 2, "°o°"[i], SMOKE)


def draw_yard(grid):
    put(grid, 0, GROUND, "▄" * 2, SNOW)
    put(grid, ROOF_END - 2, GROUND, "▂▂▃▄▄▅▅▆▆▆▆▆▅▅▄▃▂▂▁▁▁", SNOW)
    for row, part in enumerate(["★", "▲", "▲▲▲", "▲▲▲▲▲"]):
        put(grid, 57 - len(part) // 2, 13 + row, part, GLASS if row == 0 else TREE)
    put(grid, 57, 17, "█", BRICK)


def draw_squirrel(grid, tick):
    x, y, phase = squirrel_position(tick)
    if phase == "rest":
        for row, part in enumerate(["▄▓▄   ▲ ▲", "▓▓▓▓ ( ^o^)ノ", " ▀▓▓▓(░░)"]):
            put(grid, x - 7, y - 2 + row, part.replace("ノ", "/"), FUR)
        put(grid, x - 7, y - 2, "▄▓▄", TAIL)
        put(grid, x - 7, y - 1, "▓▓▓▓", TAIL)
        put(grid, x - 6, y, "▀▓▓▓", TAIL)
        put(grid, x - 4, y + 1, "▆▆▆▆▆▆▆", SNOW)
        put(grid, x - 10, y - 1, "╲", SKI)
        put(grid, x + 6, y - 2, "╱", SKI)
        put(grid, x - 2, y - 4, "wheee!", GLASS)
        return
    left = x - 5
    # skis first, so that the feet stand on top of them; level in the air
    previous = None
    for col in range(-1, 12):
        sx = left + col
        sy = surface(max(sx, 0)) - 1 if phase == "ride" and sx <= ROOF_END else y
        if previous is not None and sy > previous:
            put(grid, sx, previous, "╮", SKI)
            put(grid, sx, sy, "╰", SKI)
        else:
            put(grid, sx, sy, "╮" if col == 11 else "━", SKI)
        previous = sy
    colours = {"▄": TAIL, "▓": TAIL, "▀": TAIL, "≈": SCARF, "•": SNOW,
               "░": BELLY, ">": BRICK, "╲": SMOKE}
    for row, line in enumerate(SPRITE):
        for col, ch in enumerate(line):
            if ch != " ":
                put(grid, left + col, y - 6 + row, ch, colours.get(ch, FUR))
    # the end of the scarf flutters behind
    put(grid, left + 4, y - 3, "~" if tick % 4 < 2 else "≈", SCARF)
    if phase == "ride" and 14 < tick % CYCLE < 34:
        put(grid, left + 13, y - 5, "wheee!", GLASS)
    if phase == "ride":
        for i in range(1, 5):
            sx = left - 1 - i * 2 + tick % 2
            if sx >= 0:
                put(grid, sx, surface(sx) - 1 - (i + tick) % 2, "∴·˙."[i - 1], SNOW)


def render(tick):
    """Build one frame as HEIGHT rows of (character, colour) cells."""
    grid = [[(" ", 0)] * WIDTH for _ in range(HEIGHT)]
    draw_sky(grid, tick)
    draw_house(grid, tick)
    draw_chimney(grid, tick)
    draw_yard(grid)
    draw_snowfall(grid, tick)
    draw_squirrel(grid, tick)
    return grid


def to_ansi(grid):
    lines = []
    for row in grid:
        out, last = [], None
        for ch, colour in row:
            if ch != " " and colour != last:
                out.append(f"\x1b[38;5;{colour}m")
                last = colour
            out.append(ch)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    out.write("\x1b[?25l\x1b[2J")
    tick = 0
    try:
        while True:
            out.write("\x1b[H" + to_ansi(render(tick)))
            out.flush()
            tick += 1
            time.sleep(0.09)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\n")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(to_ansi(render(24)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
