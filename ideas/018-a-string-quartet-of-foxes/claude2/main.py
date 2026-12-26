"""A string quartet of foxes in winter coats, playing in the snow."""

import os
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
NIGHT, SNOW_BG = 17, 255
WHITE, ORANGE, CREAM, DARK, WOOD, AMBER, GOLD = 231, 208, 230, 236, 94, 172, 220
FPS = 8

# Each character below is one square pixel; two pixels stack in one terminal cell.
FOX = [
    "..d.......d..",
    "..oo.....oo..",
    ".oddo...oddo.",
    ".ooooooooooo.",
    "ooooooooooooo",
    "oookoooookooo",
    "wwoooooooooww",
    ".wwwwwdwwwww.",
    "...wwwwwww...",
    "..sssssssss..",
    "..ccssssscc..",
    ".ccccccsccccc",
    ".cccccccbcccc",
    "ccccccccccccc",
    "ccccccccbcccc",
    "ccccccccccccc",
    "wwwwwwwwwwwww",
    "..dd.....dd..",
]
TAIL = ((13, 15), (13, 14), (13, 13), (14, 13), (13, 16), (14, 12), (14, 11))
# name, left column, coat colour, scarf colour
PLAYERS = [
    ("violin", 0, 160, GOLD),
    ("violin", 15, 29, 203),
    ("viola", 30, 32, WHITE),
    ("cello", 45, 97, 114),
]


def blank():
    return [[(" ", WHITE, NIGHT) for _ in range(WIDTH)] for _ in range(HEIGHT)]


def put(grid, x, y, char, colour, bg=None):
    """Draw one cell. Anything off the screen is ignored."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (char, colour, grid[y][x][2] if bg is None else bg)


def text(grid, x, y, words, colour, bg=None):
    for i, char in enumerate(words):
        put(grid, x + i, y, char, colour, bg)


def sky(grid, frame):
    rng = random.Random(18)
    for _ in range(26):
        x, y, phase = rng.randrange(WIDTH), rng.randrange(1, 8), rng.randrange(12)
        put(grid, x, y, "+" if (frame + phase) % 12 == 0 else "·", 146)
    text(grid, 52, 1, "▄██▄", 229)
    text(grid, 51, 2, "███▀", 229)
    text(grid, 52, 3, "▀██▀", 229)


def snow(grid, frame):
    """Flakes drift down through empty sky and never cover a fox."""
    rng = random.Random(2026)
    for i in range(34):
        x, y, speed = rng.randrange(WIDTH), rng.randrange(15), rng.choice((2, 3, 4))
        row = (y + frame // speed) % 15
        col = (x + (frame // (speed * 3) + i) % 3 - 1) % WIDTH
        if row > 0 and grid[row][col][0] in " ·":
            put(grid, col, row, "*" if speed == 2 else "•" if speed == 3 else "·", WHITE)


def ground(grid):
    for y in (15, 16, 17):
        for x in range(WIDTH):
            put(grid, x, y, " ", 24, SNOW_BG)
    for x in (7, 14, 29, 44, 58):
        put(grid, x, 16, "˙", 110)


def line(pixels, x0, y0, x1, y1, colour):
    steps = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(steps + 1):
        x = x0 + round((x1 - x0) * i / steps)
        y = y0 + round((y1 - y0) * i / steps)
        pixels[x, y] = colour


def shape(pixels, x, y, rows, colour):
    for dy, row in enumerate(rows):
        for dx, mark in enumerate(row):
            if mark != ".":
                pixels[x + dx, y + dy] = DARK if mark == "d" else colour


def violin(pixels, stroke, viola):
    """A violin or viola under the chin, with the bow sliding across it."""
    body = (".###.", "#####", ".#d#.", "#####", ".###.")
    if viola:
        body = (".####.", "######", ".#dd#.", "######", "######", ".####.")
    line(pixels, 10, 9, 12, 7, WOOD)
    shape(pixels, 6, 9, body, 136 if viola else 130)
    pixels[12, 8] = ORANGE
    line(pixels, 2 + stroke, 10, 10 + stroke, 14, CREAM)
    shape(pixels, 1 + stroke, 9, ("##", "##"), ORANGE)


def cello(pixels, stroke):
    shape(pixels, 5, 7, ("##", ".#", ".#"), WOOD)
    body = (".###.", "#####", "#d#d#", ".###.", "#d#d#", "#####", "#####", ".###.")
    shape(pixels, 4, 10, body, 130)
    line(pixels, 6, 9, 6, 16, CREAM)
    line(pixels, 1 + stroke, 14, 11 + stroke, 14, WHITE)
    shape(pixels, stroke, 13, ("##", "##"), ORANGE)


def fox(name, coat, scarf, stroke, blink, swish):
    """The pixels of one player as {(x, y): colour}."""
    colours = {"o": ORANGE, "w": CREAM, "d": DARK, "k": 16, "c": coat, "s": scarf, "b": GOLD}
    pixels = {}
    for y, row in enumerate(FOX):
        for x, key in enumerate(row):
            if key != ".":
                pixels[x, y] = colours["o" if blink and key == "k" else key]
    if blink:
        for x in (2, 3, 9, 10):
            pixels[x, 5] = DARK
    for i, (x, y) in enumerate(TAIL):
        pixels[x, y - (swish if y < 13 else 0)] = CREAM if i >= 5 else ORANGE
    if name == "cello":
        cello(pixels, stroke)
    else:
        violin(pixels, stroke, name == "viola")
    return pixels


def stamp(grid, pixels, left, top):
    """Turn pixels into half-block characters, keeping the sky behind them."""
    for x in {x for x, _ in pixels}:
        for row in range(len(FOX) // 2):
            upper, lower = pixels.get((x, row * 2)), pixels.get((x, row * 2 + 1))
            if upper is None and lower is None:
                continue
            if upper is None:
                put(grid, left + x, top + row, "▄", lower, NIGHT)
            elif upper == lower:
                put(grid, left + x, top + row, "█", upper, NIGHT)
            else:
                put(grid, left + x, top + row, "▀", upper, NIGHT if lower is None else lower)


def notes(grid, frame):
    """Every player sends notes up into the night, each in their own colour."""
    for i, (_, left, _, scarf) in enumerate(PLAYERS):
        for k in range(2):
            age = (frame + i * 5 + k * 8) % 16
            x = left + 6 + ((age // 3 + k) % 3 - 1) * 2
            put(grid, x, 5 - age // 4, "♫" if (i + k) % 2 else "♪", scarf)


def render(frame):
    """Return the picture for one moment as rows of (char, colour, background)."""
    grid = blank()
    sky(grid, frame)
    ground(grid)
    for i, (name, left, coat, scarf) in enumerate(PLAYERS):
        stroke = (0, 1, 2, 1)[(frame // 2 + i) % 4]
        blink = (frame + i * 11) % 34 < 2
        swish = (frame // 4 + i) % 2
        stamp(grid, fox(name, coat, scarf, stroke, blink, swish), left, 6)
        text(grid, left + (13 - len(name)) // 2, 16, name, 24)
    notes(grid, frame)
    snow(grid, frame)
    text(grid, 9, 0, "❄  The Winter Coat Quartet of Foxes  ❄", GOLD)
    return grid


def to_ansi(grid):
    lines = []
    for row in grid:
        out, last = [], None
        for char, colour, bg in row:
            if (colour, bg) != last:
                out.append(f"\x1b[38;5;{colour};48;5;{bg}m")
                last = (colour, bg)
            out.append(char)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate(out, frames=None, delay=1 / FPS):
    """Play until Ctrl+C (or for a set number of frames), then tidy the terminal."""
    frame = 0
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while frames is None or frame < frames:
            size = os.get_terminal_size() if out.isatty() else (WIDTH, HEIGHT)
            if size[0] < WIDTH or size[1] < HEIGHT:
                picture = "\x1b[2JPlease make the window 60x18."[: max(0, size[0] + 4)]
            else:
                picture = to_ansi(render(frame))
            out.write("\x1b[H" + picture)
            out.flush()
            time.sleep(delay)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print(to_ansi(render(5)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
