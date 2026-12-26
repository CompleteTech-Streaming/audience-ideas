"""A steam train crossing a stone viaduct in a snowstorm."""
import math
import random
import sys
import time

W, H = 60, 18
DECK = 11          # row of the rails
SPEED = 9.0        # train, columns per second
ONCE_T = 6.1       # moment shown by --once

CAR = [
    "  ▄▄▄▄▄▄▄▄▄▄▄ ",
    "  █ ▀▀ ▀▀ ▀▀ █ ",
    "══███████████══",
    "   @@     @@  ",
]
LOCO = [
    " ▄▄▄▄▄▄       ▜█▛   ",
    " █ ▀▀ █▄▄▄▟█▙▄▄█▄▄  ",
    " █████████████████● ",
    "  @@@   @─@─@   ◣◣◣ ",
]
TRAIN = [CAR[i][:15] + CAR[i][:15] + LOCO[i] for i in range(4)]
TRAIN_W = max(len(row) for row in TRAIN)
FUNNEL = 30 + 15   # column of the funnel inside the train
CYCLE = W + TRAIN_W + 12

# 256-colour codes
SKY = [17, 17, 17, 18, 18, 18, 23, 23, 24, 24, 60, 60]
STONE, STONE_DARK, SNOW, WATER = 95, 59, 255, 24
RED, GREEN, BLACK, GOLD, LAMP = 160, 29, 16, 220, 229


def train_x(t):
    """Left edge of the train; it enters on the left and leaves on the right."""
    return math.floor(t * SPEED) % CYCLE - TRAIN_W


def put(grid, x, y, ch, fg, bg=None):
    """Draw one cell, ignoring anything off the picture."""
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = [ch, fg, grid[y][x][2] if bg is None else bg]


def draw_sky(grid):
    for y in range(DECK + 1):
        # two ranges of far mountains
        for x in range(W):
            far = 6 + abs((x + 7) % 26 - 13) * 0.42
            near = 8 + abs((x + 21) % 34 - 17) * 0.3
            if y >= int(near):
                put(grid, x, y, "▓" if y == int(near) else " ",
                    153, 236)
            elif y >= int(far):
                put(grid, x, y, "▒" if y == int(far) else " ",
                    110, 60)
    for y, moon in enumerate((" ▄▄▄ ", "█████", " ▀▀▀ ")):
        for x, ch in enumerate(moon):
            if ch != " ":
                put(grid, 49 + x, y + 1, ch, 230)


def arch_open(x, y):
    """Is this half-cell (y counts half rows below the deck) open air?"""
    dx = ((x - 2) % 19 - 10.5) / 8.0
    if abs(dx) >= 1:
        return False
    return y >= 1 + 4.5 * (1 - math.sqrt(1 - dx * dx))


def draw_bridge(grid):
    for row in range(DECK + 1, H):
        for x in range(W):
            behind = WATER if row >= H - 2 else SKY[-1]
            half = (row - DECK - 1) * 2
            top, low = arch_open(x, half), arch_open(x, half + 1)
            stone = STONE if (x + 3 * row) % 7 else STONE_DARK
            if top and low:
                put(grid, x, row, " ", 153, behind)
            elif low:
                put(grid, x, row, "▄", behind, stone)
            else:
                put(grid, x, row, "▁" if (x + 2 * row) % 4 == 0 else " ",
                    STONE_DARK, stone)
    for x in range(W):
        put(grid, x, DECK, "▀", SNOW, STONE_DARK)


def draw_water(grid, t):
    for row in (H - 2, H - 1):
        for x in range(W):
            if grid[row][x][2] == WATER and (x + row * 5 + int(t * 3)) % 9 < 2:
                put(grid, x, row, "~", 117)


def wheel(t):
    return "◐◓◑◒"[int(t * 8) % 4]


def draw_train(grid, t):
    left = train_x(t)
    for i, line in enumerate(TRAIN):
        y = DECK - 4 + i
        for col, ch in enumerate(line):
            x = left + col
            car = col < 30
            body = (GREEN if col < 15 else RED) if car else RED
            cab = not car and col - 30 < 7
            if ch == " ":
                # fill the gaps inside a carriage or the cab, not around it
                if i == 1 and (2 < col % 15 < 12 if car else col - 30 in (2, 5)):
                    put(grid, x, y, " ", body, body)
                continue
            fg, bg = body if car or cab else BLACK, None
            if ch == "@":
                ch, fg = wheel(t), 252
            elif ch in "═─":
                fg = 252
            elif ch == "◣":
                fg = GOLD
            elif ch == "●":
                fg, bg = LAMP, BLACK
            elif ch == "▀" and i == 1:
                fg, bg = GOLD, body          # lit window
            elif i == 0:
                fg = 231 if car else BLACK if not cab else 88   # snowy roofs
            put(grid, x, y, ch, fg, bg)
    # headlight beam
    nose = left + 30 + 19
    for d in range(8):
        for dy in range(-(d // 3), d // 3 + 1):
            x, y = nose + d, DECK - 2 + dy
            if 0 <= x < W and y < DECK:
                grid[y][x][2] = 101 if d < 4 else 59


def draw_smoke(grid, t):
    """Round puffs from the funnel, shaped in half rows so they look soft."""
    step = 0.25
    newest = math.floor(t / step)
    halves = {}                       # (x, half row) -> shade
    for n in range(max(newest - 15, 0), newest + 1):   # newest wins
        age = t - n * step
        cx = train_x(n * step) + FUNNEL - age * 5.5
        cy = 2 * (DECK - 4) - 1 - min(age * 4.5, 10.0) + math.sin(n * 1.7)
        r = 1.5 + age * 0.6
        shade = 255 if age < 0.8 else 252 if age < 1.6 else 249 if age < 2.6 else 103
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            for h in range(int(cy - r) - 1, int(cy + r) + 2):
                if (x - cx) ** 2 + (h - cy) ** 2 <= r * r:
                    halves[x, h] = shade
    for x, y in {(x, h // 2) for x, h in halves}:
        if not (0 <= x < W and 0 <= y < DECK):
            continue
        top, low = halves.get((x, 2 * y)), halves.get((x, 2 * y + 1))
        behind = grid[y][x][2]
        if top and low:
            put(grid, x, y, "▀", top, low)
        elif top:
            put(grid, x, y, "▀", top, behind)
        else:
            put(grid, x, y, "▄", low, behind)


def draw_snow(grid, t):
    rng = random.Random(22)
    gust = math.sin(t * 0.7) * 2.0
    for i in range(210):
        near = i % 4 == 0
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
        fall = rng.uniform(3.0, 5.0) if near else rng.uniform(1.2, 2.6)
        wind = 11.0 if near else 6.0
        x = int(x0 - t * wind - gust) % W
        y = int(y0 + t * fall) % H
        if grid[y][x][0] != " ":
            continue      # a flake over a shape would punch a hole in it
        if near:
            put(grid, x, y, "*", 231)
        else:
            put(grid, x, y, "·" if i % 2 else ".", 189 if i % 3 else 146)


def frame(t):
    """The picture at time t, as H rows of W cells [char, fg, bg]."""
    grid = [[[" ", 255, SKY[min(y, len(SKY) - 1)]] for _ in range(W)]
            for y in range(H)]
    draw_sky(grid)
    draw_bridge(grid)
    draw_water(grid, t)
    draw_smoke(grid, t)
    draw_train(grid, t)
    draw_snow(grid, t)
    return grid


def render(grid):
    """Turn a grid into lines of ANSI colour text."""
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


def animate(out, sleep=time.sleep):
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        start = time.monotonic()
        while True:
            t = time.monotonic() - start + 3.0
            out.write("\x1b[H" + render(frame(t)))
            out.flush()
            sleep(0.08)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print(render(frame(ONCE_T)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
