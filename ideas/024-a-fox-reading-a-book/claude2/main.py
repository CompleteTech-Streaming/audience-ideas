"""A fox reading a book by a frozen waterfall.

The picture is 60 x 36 pixels, shown as 60 x 18 characters with half blocks.
"""
import math
import random
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2
FPS = 8

# 256-colour palette used by the sprites
PALETTE = {
    "K": 233, "O": 208, "D": 166, "W": 230, "B": 52,
    "R": 124, "P": 223, "L": 137,
}

FOX = (
    "...K..............K...",
    "..KDK............KDK..",
    "..DWDO..........ODWD..",
    "..DWWOO........OOWWD..",
    "..OOWOOOOOOOOOOOOWOO..",
    "..OOOOOOOOOOOOOOOOOO..",
    ".OOOOOOOOOOOOOOOOOOOO.",
    ".OOOKKOOOOOOOOOOKKOOO.",
    "WWWOKKOOOOOOOOOOKKOWWW",
    ".WWWWWWOOOOOOOOWWWWWW.",
    "...WWWWWWWKKWWWWWWW...",
    ".....WWWWWWWWWWWW.....",
    "....DOOOWWWWWWOOOD....",
    ".RPPPPPPPPRRPPPPPPPPR.",
    ".RPLLLLLPPRRPPLLLLLPR.",
    ".RPPPPPPPPRRPPPPPPPPR.",
    "BBPLLLLPPPRRPPPLLLLPBB",
    "BBPPPPPPPPRRPPPPPPPPBB",
    ".RRRRRRRRRRRRRRRRRRRR.",
    "..DOOOOOWWWWWWOOOOOD..",
    "..BBBBB........BBBBB..",
)
FOX_X, FOX_Y = 30, 12
EYE_ROW = 7                      # the upper row of the open eyes
EYE_COLS = (4, 5, 16, 17)
BOOK_TOP = 13

TAIL = (
    "....WW..",
    "...WWWW.",
    "...WWWWW",
    "..OOWWWO",
    "..OOOOOO",
    "..OOOOOO",
    ".OOOOOOD",
    "OOOOOODD",
    "OOOOODD.",
    "OOODDD..",
)
TAIL_X, TAIL_Y = 50, 22

WATER_LEFT, WATER_RIGHT = 5, 24
LIP, POOL = 6, 28                # where the fall starts and lands


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pixels[y][x] = colour


def background():
    """Everything that never moves."""
    rng = random.Random(24)
    sky = (17, 17, 17, 17, 18, 18, 18, 24)
    pixels = [[sky[min(y // 3, len(sky) - 1)]] * WIDTH for y in range(HEIGHT)]
    for _ in range(26):
        put(pixels, rng.randrange(WIDTH), rng.randrange(14), rng.choice((60, 146, 189)))
    # crescent moon
    for y in range(2, 10):
        for x in range(46, 56):
            if math.hypot(x - 50.5, y - 5.5) <= 3.6 and math.hypot(x - 52.3, y - 4.5) > 3.2:
                put(pixels, x, y, 230)
    # far pine trees
    for cx, top, base in ((31, 17, 29), (37, 21, 29), (55, 15, 29), (59, 20, 29), (27, 22, 29)):
        for y in range(top, base):
            half = (y - top) // 3 + (y - top) % 3 // 2
            for x in range(cx - half, cx + half + 1):
                edge = abs(x - cx) == half and (y - top) % 3 == 2
                put(pixels, x, y, 152 if edge else 23)
        put(pixels, cx, top, 189)
    # cliffs on both sides of the fall, with snowy tops
    for x in range(0, 30):
        if x < WATER_LEFT:
            top = 2 + x // 2
        elif x <= WATER_RIGHT:
            top = LIP
        else:
            top = 5 + (x - WATER_RIGHT) * 3
        for y in range(top, POOL):
            rock = 238 if (x * 7 + (y // 3) * 11) % 13 > 3 else 236
            put(pixels, x, y, rock)
        put(pixels, x, top, 255)
        put(pixels, x, top + 1, 252 if x % 3 else 255)
    # the frozen fall: pale columns of ice
    ice = (31, 74, 117, 153, 195, 117, 74, 110, 153, 67)
    for x in range(WATER_LEFT, WATER_RIGHT + 1):
        shift = rng.randrange(3)
        for y in range(LIP, POOL + rng.randrange(3)):
            put(pixels, x, y, ice[(x * 3 + shift + (y + shift * 4) // 9) % len(ice)])
        put(pixels, x, LIP - 1, 255)
        put(pixels, x, LIP, 231 if x % 2 else 195)
    # icicles hanging from a second ledge, with deep shadow behind them
    for x in range(WATER_LEFT, WATER_RIGHT + 1):
        lip = 13 + round(math.sin(x / 3.0))
        put(pixels, x, lip - 1, 231)
        put(pixels, x, lip, 195)
        for y in range(lip + 1, lip + 7):
            put(pixels, x, y, 24 if y < lip + 4 else 31)
    for x, length in zip(range(WATER_LEFT, WATER_RIGHT + 1, 2), (4, 8, 3, 10, 5, 9, 3, 7, 5, 4)):
        start = 14 + round(math.sin(x / 3.0))
        for y in range(start, start + length):
            put(pixels, x, y, 231 if y < start + 2 else 195 if y < start + length - 2 else 153)
        put(pixels, x + 1, start, 195)
        put(pixels, x + 1, start + 1, 153)
    # frozen pool, then the snow bank
    for y in range(POOL, HEIGHT):
        for x in range(WIDTH):
            edge = POOL + 3 + round(math.sin(x / 6.0) * 1.4) - (3 if x > 27 else 0)
            if y >= edge:
                put(pixels, x, y, 255 if y < edge + 2 else 253 if y < edge + 4 else 189)
            else:
                put(pixels, x, y, 153 if (x + y * 5) % 17 < 3 else 67)
    # mounds of frozen spray where the fall lands
    for cx, cy, radius in ((7, 29, 4), (13, 30, 3), (19, 29, 4), (24, 30, 3)):
        for y in range(cy - radius, cy + 2):
            for x in range(cx - radius - 1, cx + radius + 2):
                d = math.hypot((x - cx) / 1.4, y - cy)
                if d <= radius * 0.85:
                    put(pixels, x, y, 231 if y < cy - radius / 2 else 195 if y < cy else 153)
    # soft shadow under the fox
    for x in range(FOX_X - 1, TAIL_X + 6):
        put(pixels, x, FOX_Y + len(FOX), 146)
    return pixels


BACKGROUND = background()


def draw_sprite(pixels, sprite, left, top):
    for dy, line in enumerate(sprite):
        for dx, key in enumerate(line):
            if key != ".":
                put(pixels, left + dx, top + dy, PALETTE[key])


def is_blinking(frame):
    return frame % 37 in (30, 31)


def page_phase(frame):
    """0 while reading; 1, 2, 3 while a page turns."""
    step = frame % 56 - 50
    return step // 2 + 1 if step >= 0 else 0


def draw_fox(pixels, frame):
    swish = (0, 0, 0, 1)[(frame // 6) % 4]
    draw_sprite(pixels, TAIL, TAIL_X, TAIL_Y - swish)
    draw_sprite(pixels, FOX, FOX_X, FOX_Y)
    if is_blinking(frame):
        for col in EYE_COLS:
            put(pixels, FOX_X + col, FOX_Y + EYE_ROW, PALETTE["O"])
    phase = page_phase(frame)
    if phase:
        # a single page lifts on the right, stands up, and lands on the left
        x = FOX_X + (16, 11, 6)[phase - 1]
        for dy in range(-1 if phase == 2 else 0, 4):
            for dx in (0, 1):
                put(pixels, x + dx, FOX_Y + BOOK_TOP + dy, 231)


def snowflakes(frame):
    """(column, row, character) for each falling flake."""
    rng = random.Random(7)
    flakes = []
    for _ in range(34):
        x, y = rng.randrange(WIDTH), rng.uniform(0, ROWS)
        speed, sway = rng.uniform(0.08, 0.3), rng.uniform(0, 6.28)
        char = rng.choice("..··*")
        col = int(x + math.sin(frame / 9.0 + sway) * 1.5) % WIDTH
        row = int(y + frame * speed) % ROWS
        flakes.append((col, row, char))
    return flakes


def on_fox(col, row):
    """True if a character cell would cover part of the fox or its tail."""
    for sprite, left, top in ((FOX, FOX_X, FOX_Y), (TAIL, TAIL_X, TAIL_Y - 1)):
        for y in (row * 2, row * 2 + 1, row * 2 + 2):
            dy, dx = y - top, col - left
            if 0 <= dy < len(sprite) and 0 <= dx < len(sprite[dy]) and sprite[dy][dx] != ".":
                return True
    return False


def scene(frame):
    """A grid of ROWS x WIDTH cells: (character, foreground, background)."""
    pixels = [row[:] for row in BACKGROUND]
    # a glint slides down the ice
    for x in range(WATER_LEFT, WATER_RIGHT + 1, 5):
        put(pixels, x, LIP + 1 + (frame // 2 + x * 7) % (POOL - LIP - 2), 231)
    draw_fox(pixels, frame)
    cells = [[("▀", pixels[r * 2][c], pixels[r * 2 + 1][c]) for c in range(WIDTH)]
             for r in range(ROWS)]
    for col, row, char in snowflakes(frame):
        if not on_fox(col, row):
            # a flake takes one cell; the cell keeps the colour of its lower half
            under = pixels[row * 2 + 1][col]
            cells[row][col] = (char, 39 if under >= 250 else 255, under)
    return cells


def render(frame):
    """The frame as ROWS lines of coloured text."""
    lines = []
    for row in scene(frame):
        parts, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def animate(out):
    frame = 0
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            out.write("\x1b[H" + "\n".join(render(frame)))
            out.flush()
            frame += 1
            time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(12)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
