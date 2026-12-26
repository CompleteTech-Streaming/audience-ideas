"""A frozen harbour with boats covered in lights."""
import math
import random
import sys
import time

W, H = 60, 18
ICE_TOP = 12  # first row of the frozen water
LIGHTS = (196, 220, 46, 51, 201, 208)
SKY = (17, 17, 17, 17, 18, 18, 18, 19, 19, 24, 24, 24)
ICE = (67, 67, 61, 60, 24, 23)


def put(grid, x, y, ch, fg, bg=None):
    """Draw one cell, ignoring anything off screen. bg=None keeps what is there."""
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = (ch, fg, grid[y][x][2] if bg is None else bg)


def text(grid, x, y, s, fg, bg=None):
    """Draw a string; spaces are see-through."""
    for i, ch in enumerate(s):
        if ch != " ":
            put(grid, x + i, y, ch, fg, bg)


def rope(x0, y0, x1, y1):
    """Cells along a sagging string of lights, with no gaps."""
    steps = max(abs(x1 - x0), abs(y1 - y0))
    cells = []
    for i in range(steps + 1):
        t = i / steps if steps else 0
        sag = 0.6 * 4 * t * (1 - t)
        x = round(x0 + (x1 - x0) * t)
        cells.append((x, min(max(y0, y1), round(y0 + (y1 - y0) * t + sag))))
    return cells


def light_colour(i, tick):
    """Lights chase slowly along each string."""
    return LIGHTS[(i + tick // 3) % len(LIGHTS)]


def boat(grid, left, deck, width, mast, hull, tick):
    """A boat whose deck is on row `deck`, with a mast `mast` rows tall."""
    mid = left + width // 2
    top = deck - mast
    for y in range(top + 1, deck):
        put(grid, mid, y, "│", 180)
    inner = (left + width // 4, left + width - 1 - width // 4)
    for n, end in enumerate((left, left + width - 1, *inner)):
        for i, (x, y) in enumerate(rope(mid, top, end, deck - 1)[1:]):
            if x != mid:
                on = (i + tick // 2 + n) % 7 != 0
                put(grid, x, y, "●" if on else "·", light_colour(i + left, tick))
    put(grid, mid, top, "★", 226 if tick // 4 % 3 else 230)
    # cabin with warm windows
    cabin = width // 3
    text(grid, mid - cabin // 2, deck - 1, "▟" + "▪" * (cabin - 2) + "▙", 222, 94)
    # hull: a lit rail, then the body narrowing into the ice
    for x in range(left, left + width):
        put(grid, x, deck, "•", light_colour(x, tick + 3), hull)
    put(grid, left - 1, deck, "◥", hull)
    put(grid, left + width, deck, "◤", hull)
    text(grid, left, deck + 1, "◥" + "█" * (width - 2) + "◤", hull)
    # reflections shimmering on the ice
    for depth, y in enumerate(range(deck + 2, min(H, deck + 5))):
        for x in range(left + depth, left + width - depth):
            if (x * 7 + y * 3 + tick // 3) % (4 + depth) == 0:
                put(grid, x, y, "╎" if depth else "¦", light_colour(x, tick + 3))
    put(grid, mid, deck + 2, "┆", 226)


def scenery(grid, tick):
    stars = random.Random(7)
    for _ in range(38):
        x, y = stars.randrange(W), stars.randrange(7)
        bright = (x + tick // 5) % 9 != 0
        put(grid, x, y, stars.choice("··.˙+"), 253 if bright else 61)
    text(grid, 4, 1, "▄█▀", 230)
    text(grid, 3, 2, "██", 230)
    text(grid, 4, 3, "▀█▄", 230)
    # aurora: soft curtains that ripple across the sky
    for x in range(11, 51):
        y = round(1.5 + math.sin((x + tick / 3) / 6))
        for dy, (ch, fg) in enumerate((("▂", 48), ("▒", 36), ("░", 30), ("░", 24))):
            if grid[y + dy][x][0] == " " and (dy < 2 or (x + dy) % 2):
                put(grid, x, y + dy, ch, fg)
    # snowy town along the far shore
    town = random.Random(3)
    x = 0
    while x < 52:
        width, tall = town.randrange(3, 7), town.randrange(1, 4)
        base = ICE_TOP - 1
        for i in range(width):
            for y in range(base - tall + 1, base + 1):
                lit = (i % 2 == 1) and town.random() < 0.6
                put(grid, x + i, y, "▪" if lit else " ", 221, 235)
            put(grid, x + i, base - tall, "▄", 255)
        x += width + town.randrange(0, 2)
    # lighthouse with a turning beam
    for y in range(6, ICE_TOP):
        text(grid, 55, y, "███", 196 if y % 2 else 255)
    text(grid, 55, 4, "▗▄▖", 250)
    text(grid, 55, 5, "▐", 250)
    put(grid, 56, 5, "●", 226, 58)
    put(grid, 57, 5, "▌", 250)
    side = -1 if tick // 12 % 2 == 0 else 1
    for i in range(1, 12 if side < 0 else 3):
        put(grid, 56 + side * (i + 1), 5, "━" if i < 4 else "╌", 229)
    # ice cracks and glints
    ice = random.Random(11)
    for _ in range(55):
        x, y = ice.randrange(W), ice.randrange(ICE_TOP, H)
        put(grid, x, y, ice.choice("___‗╱╲˙"), 153)
    text(grid, 0, ICE_TOP, "▔" * W, 195)


def snow(tick):
    """Snowflake positions; they fall, drift a little and wrap around."""
    r = random.Random(5)
    flakes = []
    for _ in range(34):
        x, y, speed = r.randrange(W), r.randrange(H), r.choice((2, 3, 4))
        fall = tick // speed
        flakes.append(((x + (fall + y) // 3 % 2) % W, (y + fall) % H))
    return flakes


def picture(tick=0):
    """The whole scene as H rows of W (char, fg, bg) cells."""
    grid = [[(" ", 255, SKY[y] if y < ICE_TOP else ICE[y - ICE_TOP])
             for _ in range(W)] for y in range(H)]
    scenery(grid, tick)
    boat(grid, 3, 13, 13, 6, 124, tick)
    boat(grid, 39, 13, 14, 7, 28, tick + 5)
    boat(grid, 20, 14, 16, 9, 130, tick + 2)
    for x, y in snow(tick):
        if grid[y][x][0] == " ":
            put(grid, x, y, "*" if (x + y) % 5 == 0 else "·", 255)
    return grid


def render(tick=0):
    """The picture as ANSI text: H lines, no trailing newline."""
    lines = []
    for row in picture(tick):
        out, last = [], None
        for ch, fg, bg in row:
            if (fg, bg) != last:
                out.append(f"\033[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            out.append(ch)
        lines.append("".join(out) + "\033[0m")
    return "\n".join(lines)


def animate():
    write = sys.stdout.write
    try:
        # alternate screen, hide cursor, no line wrap, clear
        write("\033[?1049h\033[?25l\033[?7l\033[2J")
        tick = 0
        while True:
            write("\033[H" + render(tick))
            sys.stdout.flush()
            time.sleep(0.15)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        write("\033[0m\033[?7h\033[?25h\033[?1049l")
        sys.stdout.flush()


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if "--once" in argv:
        print(render(8))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
