"""Woolliam, a sheep in a scarf, counts snowflakes. Ctrl+C to say goodnight."""

import random
import sys
import time

WIDTH, HEIGHT = 60, 18
GROUND = HEIGHT - 2
LIMIT = 10000  # the big number has room for four digits

WOOL, FACE, EYE, PINK, RED, CREAM = 255, 223, 16, 211, 160, 230
CURL = 250
GOLD, SNOW, DIM, FRAME, PINE, WOOD = 220, 195, 67, 110, 29, 130

DIGITS = {
    "0": ("█▀█", "█ █", "▀▀▀"), "1": ("▄█ ", " █ ", "▀▀▀"),
    "2": ("▀▀█", "█▀▀", "▀▀▀"), "3": ("▀▀█", " ▀█", "▀▀▀"),
    "4": ("█ █", "▀▀█", "  ▀"), "5": ("█▀▀", "▀▀█", "▀▀▀"),
    "6": ("█▀▀", "█▀█", "▀▀▀"), "7": ("▀▀█", "  █", "  ▀"),
    "8": ("█▀█", "█▀█", "▀▀▀"), "9": ("█▀█", "▀▀█", "▀▀▀"),
}


class World:
    """The falling snow and the sheep's running total."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.tick = 0
        self.count = 0
        self.flakes = []  # [column, row, speed, shape]
        self.sparks = []  # [column, ticks left]
        for _ in range(28):
            self.flakes.append(self.new_flake(self.rng.uniform(0, GROUND - 1)))

    def new_flake(self, row=0.0):
        return [self.rng.randrange(WIDTH), row,
                self.rng.uniform(0.15, 0.35), self.rng.choice("**+··.")]

    def step(self):
        self.tick += 1
        self.sparks = [[x, t - 1] for x, t in self.sparks if t > 1]
        falling = []
        for flake in self.flakes:
            flake[1] += flake[2]
            if flake[1] >= GROUND:
                self.count = (self.count + 1) % LIMIT
                self.sparks.append([flake[0], 6])
                continue
            if self.rng.random() < 0.05:
                flake[0] = (flake[0] + self.rng.choice((-1, 1))) % WIDTH
            falling.append(flake)
        self.flakes = falling
        while len(self.flakes) < 28 and self.rng.random() < 0.6:
            self.flakes.append(self.new_flake())


def put(grid, x, y, text, colour, see_through=False):
    """Write text onto the grid, clipped at the edges."""
    for i, char in enumerate(text):
        if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
            if not (see_through and char == " "):
                grid[y][x + i] = (char, colour)


def draw_scenery(grid):
    put(grid, 52, 1, "▄█▀", GOLD)
    put(grid, 51, 2, "██", GOLD)
    put(grid, 52, 3, "▀█▄", GOLD)
    for row, branch in enumerate(("▲", "▲▲▲", "▲▲▲▲▲", "▲▲▲", "▲▲▲▲▲", "▲▲▲▲▲▲▲")):
        put(grid, 53 - len(branch) // 2, 9 + row, branch, PINE)
    put(grid, 52, 15, "███", WOOD)


def draw_sheep(grid, tick):
    x, y = 3, 2
    wool = [
        (5, 0, ".-~-.-~-.-~-."),
        (3, 1, "(             )"),
        (2, 2, "(               )"),
        (3, 9, "(             )"),
        (1, 10, "(                 )"),
        (0, 11, "(                   )"),
        (1, 12, "`-~-._.-~-._.-~-'"),
    ]
    for dx, dy, line in wool:
        put(grid, x + dx, y + dy, line, WOOL)
        # curly fleece between the outline's two brackets
        if line.startswith("("):
            for i in range(1, len(line) - 1):
                put(grid, x + dx + i, y + dy, "@" if (i + dy) % 2 else "o", CURL)
    # ears, face
    put(grid, x + 2, y + 3, "◄▓▓█", FACE)
    put(grid, x + 3, y + 3, "▓▓", PINK)
    put(grid, x + 17, y + 3, "█▓▓►", FACE)
    put(grid, x + 18, y + 3, "▓▓", PINK)
    for dy, line in enumerate((".-~~~~~~~-.", "|         |", "|         |",
                               "\\         /", " '-.___.-' "), start=2):
        put(grid, x + 6, y + dy, line, FACE, see_through=dy in (2, 6))
    eyes = "-     -" if tick % 40 in (0, 1, 2) else "o     o"
    put(grid, x + 8, y + 3, eyes, WOOL)
    put(grid, x + 7, y + 4, "°", PINK)
    put(grid, x + 15, y + 4, "°", PINK)
    put(grid, x + 11, y + 4, "▾", PINK)
    put(grid, x + 11, y + 5, "o" if tick % 16 < 8 else "‿", PINK)
    put(grid, x + 11, y, "*", SNOW)  # one flake has landed on the fleece
    # striped scarf, with a tail that sways
    for i in range(15):
        put(grid, x + 4 + i, y + 7, "█", RED if i // 2 % 2 == 0 else CREAM)
        if 1 <= i <= 13:
            put(grid, x + 4 + i, y + 8, "▀", RED if i // 2 % 2 == 0 else CREAM)
    sway = 1 if tick % 20 >= 10 else 0
    for row in range(3):
        put(grid, x + 14 + (sway if row else 0), y + 8 + row, "███",
            CREAM if row == 1 else RED)
    put(grid, x + 14 + sway, y + 11, "╿╿╿", RED)
    for leg in (5, 14):
        put(grid, x + leg, y + 13, "█ █", FACE)


def draw_counter(grid, count):
    left, top, inner = 31, 4, 17
    put(grid, left, top, "╭" + "─" * inner + "╮", FRAME)
    for row in range(1, 7):
        put(grid, left, top + row, "│" + " " * inner + "│", FRAME)
    put(grid, left, top + 7, "╰" + "─" * inner + "╯", FRAME)
    put(grid, left - 2, top + 3, "──┤", FRAME)
    number = str(count % LIMIT)
    start = left + 1 + (inner - (4 * len(number) - 1)) // 2
    for i, digit in enumerate(number):
        for row, line in enumerate(DIGITS[digit]):
            put(grid, start + 4 * i, top + 2 + row, line, GOLD)
    label = "snowflake" if count == 1 else "snowflakes"
    put(grid, left + 1, top + 6, label.center(inner), SNOW)


def frame(world):
    """Return the picture as HEIGHT rows of (character, colour) cells."""
    grid = [[(" ", None)] * WIDTH for _ in range(HEIGHT)]
    draw_scenery(grid)
    for x, row, speed, shape in world.flakes:
        put(grid, x, int(row), shape, SNOW if speed > 0.23 else DIM)
    draw_sheep(grid, world.tick)
    draw_counter(grid, world.count)
    for x in range(WIDTH):
        put(grid, x, GROUND, "▄" if x % 11 in (3, 4) else "▁", SNOW)
    for x, _ in world.sparks:
        put(grid, x, GROUND, "✦", GOLD)
    put(grid, 0, HEIGHT - 1, "Woolliam is counting. Shh...".center(WIDTH), DIM)
    return grid


def paint(row):
    """Turn a row of cells into text with ANSI 256 colours."""
    out, current = [], None
    for char, colour in row:
        if char != " " and colour != current:
            out.append(f"\x1b[38;5;{colour}m")
            current = colour
        out.append(char)
    return "".join(out) + "\x1b[0m"


def picture(world):
    return "\n".join(paint(row) for row in frame(world))


def animate():
    world = World()
    out = sys.stdout
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        while True:
            out.write("\x1b[H" + picture(world))
            out.flush()
            time.sleep(0.1)
            world.step()
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        world = World(seed=24)
        for _ in range(180):
            world.step()
        print(picture(world))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
