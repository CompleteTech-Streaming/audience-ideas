#!/usr/bin/env python3
"""A steam train crossing a stone bridge in a snowstorm."""
import math
import random
import signal
import sys
import time

W, H = 60, 18
DECK = 12                      # row of the rails
FRAME = 0.09                   # seconds per frame

SKY = [17] * 6 + [18] * 5 + [23] * 7

# The train faces right. Every sprite is 5 rows tall and sits on the rails.
ENGINE = [
    "               ▀██▀   ",
    "▄▄▄▄▄▄▄    ▄▄   ██    ",
    " ██▪▪██▄▄▄▟██▙▄▄██▄▄▖ ",
    " █▄▄▄▄████████████████▶",
    " (@)(@)  (@)═(@)═(@) ╲╲",
]
CAR = [
    "              ",
    "▗▄▄▄▄▄▄▄▄▄▄▄▖",
    "▐█▪▪█▪▪█▪▪██▌",
    "▐███████████▌═",
    "  (@)     (@) ",
]
# Pad the rows so that each sprite is a true rectangle.
ENGINE = [row.ljust(max(map(len, ENGINE))) for row in ENGINE]
CAR = [row.ljust(max(map(len, CAR))) for row in CAR]
# Coupled left to right; the engine leads.
TRAIN = [a + b + c for a, b, c in zip(CAR, CAR, ENGINE)]
LENGTH = len(TRAIN[0])
CHIMNEY = 2 * 14 + 16                   # two cars, then the funnel
LAMP = (LENGTH - 1, 3)
LOOP = W + LENGTH              # frames for one full crossing
ONCE_TICK = 55                 # the whole train is on the bridge


def train_x(tick):
    """Left edge of the train. It loops from off-screen left to right."""
    return tick % LOOP - LENGTH


def blank():
    return [[[" ", 255, SKY[y]] for _ in range(W)] for y in range(H)]


def put(grid, x, y, ch, fg, bg=None):
    """Draw one cell; anything off the screen is ignored."""
    if 0 <= x < W and 0 <= y < H:
        cell = grid[y][x]
        cell[0], cell[1] = ch, fg
        if bg is not None:
            cell[2] = bg


def moon(grid):
    for y, row in enumerate(("▗▄▖", "▝▀▘"), 1):
        for x, ch in enumerate(row, 51):
            put(grid, x, y, ch, 230)


def mountains(grid):
    peaks = ((5, 7), (21, 9), (39, 6), (54, 8))
    for x in range(W):
        top = min(p + abs(x - c) // 2 for c, p in peaks)
        for y in range(top, H):
            snowy = y < top + 1
            put(grid, x, y, " ", 255, 103 if snowy else 60)


def snow(grid, tick, count, chars, color, fall, drift, seed, keep=()):
    """One layer of flakes. Wind blows them down and to the left."""
    rng = random.Random(seed)
    for _ in range(count):
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
        speed = rng.uniform(0.8, 1.2)
        ch = rng.choice(chars)
        y = int(y0 + tick * fall * speed) % H
        wobble = math.sin(tick * 0.2 + x0)
        x = int(x0 - tick * drift * speed + wobble) % W
        if (x, y) not in keep:
            put(grid, x, y, ch, color)


def bridge(grid):
    for x in range(W):
        put(grid, x, DECK, "▀", 255, 240)          # snow on the rails
        put(grid, x, DECK + 1, "▄" if x % 4 else "▙", 95, 138)
        p = (x + 5) % 15                           # one arch every 15 cells
        for y in range(DECK + 2, H):
            depth = y - DECK - 2
            half = (3.2, 4.6, 5.2, 5.2)[depth]
            if abs(p - 9) <= half:
                if depth == 0 and abs(p - 9) > 2:
                    put(grid, x, y, "▀", 95, SKY[y])
                continue                           # see through the arch
            brick = "▁" if (x + 2 * y) % 5 else "▏"
            put(grid, x, y, brick, 52, 95 if p != 1 else 138)


def river(grid, tick):
    for x in range(W):
        if grid[H - 1][x][2] not in (95, 138):
            ripple = "~" if (x + tick // 2) % 7 < 2 else " "
            put(grid, x, H - 1, ripple, 153, 23)


def icicles(grid):
    for x in range(2, W, 7):
        put(grid, x, DECK + 2, "▾", 195)


def smoke(grid, tick):
    """Puffs stay where they were let out, then rise and blow back."""
    for age in range(30, 0, -2):
        born = tick - (age + tick % 2)
        if born < 0 or born // LOOP != tick // LOOP:
            continue
        x = train_x(born) + CHIMNEY - int(age * 0.5)
        y = DECK - 6 - int(math.sqrt(age) * 1.05)
        color = 255 if age < 8 else 252 if age < 16 else 248 if age < 24 else 245
        if age < 5:
            shape = ((0, 0, "▟"), (1, 0, "▙"))
        elif age < 12:
            shape = ((-1, 0, "▝"), (0, 0, "█"), (1, 0, "█"), (2, 0, "▘"),
                     (0, -1, "▄"), (1, -1, "▄"))
        elif age < 22:
            shape = ((-2, 0, "▗"), (-1, 0, "█"), (0, 0, "█"), (1, 0, "█"),
                     (2, 0, "▖"), (-1, -1, "▗"), (0, -1, "█"), (1, -1, "▖"))
        else:
            shape = ((-2, 0, "░"), (-1, 0, "▒"), (0, 0, "░"), (2, 0, "░"))
        for dx, dy, ch in shape:
            put(grid, x + dx, y + dy, ch, color)


def paint(ch, row, col):
    """Colour of one piece of the train."""
    car_width = len(CAR[0])
    in_car = col < 2 * car_width
    if ch == "▪":
        return 220, 124 if in_car else 22
    if ch in "(@)O═":
        return (252 if ch in "@O" else 248), 236
    if ch == "╲":
        return 250, None
    if ch == "▶":
        return 160, None
    engine_col = col - 2 * car_width
    if row == 1 and engine_col in (11, 12):
        return 214, None                           # brass dome
    if row == 3 and engine_col in (10, 14, 18):
        return 214, 22                             # boiler bands
    if in_car:
        return (255 if row == 1 else 124), None    # snowy roof, red coach
    if row == 0 or (row == 1 and col < 2 * car_width + 8):
        return (255 if row == 1 else 240), None
    return (22 if col < 2 * car_width + 7 else 234), None


def train(grid, tick):
    """Draw the train and return the cells it covers."""
    left, top = train_x(tick), DECK - len(TRAIN)
    covered = set()
    for row, line in enumerate(TRAIN):
        for col, ch in enumerate(line):
            if ch == " ":
                continue
            if row == 3 and col - 2 * len(CAR[0]) in (10, 14, 18):
                ch = "▐"
            if ch == "@" and tick % 2:
                ch = "O"                           # turning wheels
            fg, bg = paint(ch, row, col)
            put(grid, left + col, top + row, ch, fg, bg)
            covered.add((left + col, top + row))
    lx, ly = left + LAMP[0], top + LAMP[1]
    for i, ch in enumerate("▓▒▒░░░", 1):           # headlamp beam
        put(grid, lx + i, ly, ch, 229 if i < 4 else 187)
    return covered


def render(tick):
    """Return the picture at this tick as H rows of W [char, fg, bg] cells."""
    grid = blank()
    moon(grid)
    snow(grid, tick, 45, "··.", 110, 0.15, 0.35, seed=1)
    mountains(grid)
    bridge(grid)
    river(grid, tick)
    icicles(grid)
    smoke(grid, tick)
    covered = train(grid, tick)
    snow(grid, tick, 34, "•·*", 189, 0.3, 0.8, seed=2, keep=covered)
    snow(grid, tick, 14, "*•", 231, 0.5, 1.3, seed=3, keep=covered)
    return grid


def to_ansi(grid):
    lines = []
    for row in grid:
        out, last = [], None
        for ch, fg, bg in row:
            if (fg, bg) != last:
                out.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            out.append(ch)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    running = [True]

    def stop(*_):
        running[0] = False

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    try:
        tick = ONCE_TICK
        while running[0]:
            out.write("\x1b[H" + to_ansi(render(tick)))
            out.flush()
            time.sleep(FRAME)
            tick += 1
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(to_ansi(render(ONCE_TICK)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
