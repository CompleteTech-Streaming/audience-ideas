"""A frozen harbour with boats covered in lights."""
import math
import random
import signal
import sys
import time

W, H = 60, 18
SHORE = 8  # first row of ice
SKY = (16, 17, 17, 17, 18, 18, 18, 19)
ICE = (110, 74, 68, 67, 61, 60, 25, 24, 24, 23)
LIGHTS = (196, 220, 46, 51, 207, 208)
# mast column, mast top, deck row, half width, hull colour
BOATS = ((13, 4, 11, 7, 124), (47, 3, 12, 9, 29), (28, 7, 15, 11, 94))


def put(grid, x, y, ch, fg, bg=None):
    """Draw one cell; anything off screen is ignored."""
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = (ch, fg, grid[y][x][2] if bg is None else bg)


def text(grid, x, y, s, fg, bg=None):
    for i, ch in enumerate(s):
        if ch != " ":
            put(grid, x + i, y, ch, fg, bg)


def light(i, t):
    """Colour and shape of bulb i at time t: most glow, a few twinkle."""
    colour = LIGHTS[(i + int(t * 2)) % len(LIGHTS)]
    return ("+" if (i * 5 + int(t * 4)) % 11 == 0 else "●"), colour


def sky(grid, t):
    rng = random.Random(7)
    for i in range(30):
        x, y = rng.randrange(W), rng.randrange(SHORE - 2)
        bright = (i + int(t * 3)) % 9 == 0
        put(grid, x, y, "✦" if bright else "·", 231 if bright else 146)
    # crescent moon
    text(grid, 53, 0, "▄█▀", 230)
    text(grid, 52, 1, "██", 230)
    text(grid, 53, 2, "▀█▄", 230)


def far_shore(grid, t):
    for x in range(W):
        height = 1 + int(1.3 + math.sin(x / 7) + 0.7 * math.sin(x / 3.1))
        for k in range(height):
            y = SHORE - 1 - k
            put(grid, x, y, "▄" if k == height - 1 else " ", 235,
                None if k == height - 1 else 235)
    # village windows, one of which now and then goes dark
    for i, x in enumerate((17, 19, 22, 33, 36, 38, 55, 57)):
        if (int(t) + i * 3) % 17:
            put(grid, x, SHORE - 1, "▪", 221, 235)
    # lighthouse with a sweeping beam
    for y, colour in zip(range(3, SHORE), (196, 255, 196, 255, 196)):
        text(grid, 1, y, "██", colour)
    text(grid, 1, 2, "▐▌", 226)
    text(grid, 1, 1, "▄▄", 244)
    beam = int(t) % 4
    if beam < 2:
        text(grid, 3, 2, "━━━───┄┄┄"[: 6 + beam * 4], 229)


def ice(grid):
    rng = random.Random(11)
    for _ in range(18):
        x, y = rng.randrange(W), rng.randrange(SHORE, H)
        text(grid, x, y, rng.choice(("──", "╲_", "_╱", "·", "‾‾")), 153)


def boat(grid, n, spec, t):
    mast, top, deck, half, hull = spec
    height = deck - top
    for y in range(top, deck):
        put(grid, mast, y, "│", 223)
    # two strings of bulbs from the masthead down to bow and stern
    for side, wire in ((-1, "╱"), (1, "╲")):
        for dx in range(1, half + 1):
            y = top + round(dx * (height - 1) / half)
            if dx % 2:
                ch, colour = light(n * 7 + dx + (side > 0), t)
            else:
                ch, colour = wire, 180
            put(grid, mast + side * dx, y, ch, colour)
    put(grid, mast, top - 1, "✦", 226 if int(t * 2 + n) % 2 else 230)
    # cabin with warm windows
    text(grid, mast - 3, deck - 1, "▐", 252)
    text(grid, mast - 2, deck - 1, "▪ │ ▪", 214, 252)
    put(grid, mast, deck - 1, "│", 94, 252)
    text(grid, mast + 3, deck - 1, "▌", 252)
    # hull, with bulbs along the rail
    for x in range(mast - half, mast + half + 1):
        ch, colour = light(n + x, t) if (x - mast) % 2 == 0 else ("▔", 223)
        put(grid, x, deck, ch, colour, hull)
    put(grid, mast - half - 1, deck, "▜", hull)
    put(grid, mast + half + 1, deck, "▛", hull)
    text(grid, mast - half, deck + 1, "▜" + "█" * (2 * half - 1) + "▛", hull)
    text(grid, mast - half + 1, deck + 2, "▔" * (2 * half - 1), 195)
    # broken reflections of the rail lights on the ice
    for x in range(mast - half + 1, mast + half, 2):
        colour = light(n + x + (x - mast) % 2, t)[1]
        put(grid, x, deck + 2, "╵" if (x + int(t * 3)) % 4 else "¦", colour)


def snow(grid, t):
    rng = random.Random(3)
    for i in range(22):
        x0, y0 = rng.randrange(W), rng.randrange(H)
        speed = 0.8 + rng.random()
        x = int(x0 + 1.5 * math.sin(t * 0.7 + i)) % W
        y = int(y0 + t * speed) % H
        if grid[y][x][0] == " ":  # snow drifts behind the boats and lights
            put(grid, x, y, "*" if i % 7 == 0 else "·", 231)


def frame(t=0.0):
    """The whole scene at time t as H rows of W (char, fg, bg) cells."""
    grid = [[(" ", 231, SKY[y] if y < SHORE else ICE[y - SHORE])
             for _ in range(W)] for y in range(H)]
    sky(grid, t)
    far_shore(grid, t)
    ice(grid)
    for n, spec in enumerate(BOATS):  # far boats first
        boat(grid, n, spec, t)
    snow(grid, t)
    return grid


def ansi(grid):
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


def animate():
    signal.signal(signal.SIGINT, signal.default_int_handler)
    out = sys.stdout
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        start = time.monotonic()
        while True:
            out.write("\x1b[H" + ansi(frame(time.monotonic() - start)))
            out.flush()
            time.sleep(0.15)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(ansi(frame(0.0)))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
