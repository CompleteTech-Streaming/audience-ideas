"""A sheep in a scarf counting snowflakes. Ctrl+C to say goodnight."""
import random
import shutil
import sys
import time

WIDTH, HEIGHT = 60, 18
GROUND = HEIGHT - 2          # row where flakes land
GOAL = 100                   # at this count the sheep dozes off
NAP_TICKS = 40
SHEEP_X, SHEEP_Y = 17, 5

COLOURS = {
    " ": "",
    "w": "1;97",   # wool
    "s": "38;5;250",
    "f": "38;5;223",  # face
    "e": "1;38;5;117",
    "p": "38;5;217",  # pink
    "r": "1;38;5;196",  # scarf red
    "g": "1;38;5;40",   # scarf green
    "y": "1;38;5;221",
    "b": "38;5;111",
    "d": "38;5;67",
    "n": "38;5;94",
    "t": "38;5;29",
}

# Each row: the art, then one colour letter per character.
SHEEP = [
    ("       .-~-.-~~-.-~-.       ", "       wwwwwwwwwwwwww       "),
    ("     (~   .-~~~~-.   ~)     ", "     ww   wwwwwwww   ww     "),
    ("  __(    /  o  o  \\    )__  ", "  fff    f  e  e  f    fff  "),
    (" (pp(   |    ..    |   )pp) ", " fppw   f    pp    f   wppf "),
    ("    (~   \\  ╰──╯  /   ~)    ", "    ww   f  ffff  f   ww    "),
    ("   (   ▓▓▓▓▓▓▓▓▓▓▓▓▓▓   )   ", "   w   rrggrrggrrggrr   w   "),
    ("  (~     ▀▀▀▀▀▀▀▓▓▓     ~)  ", "  ww     rrggrrgrrr     ww  "),
    ("   (            ▓▓▓     )   ", "   w            ggg     w   "),
    ("    `-~-.-~-.-~-▓▓▓-~-'     ", "    wwwwwwwwwwwwrrrwwww     "),
    ("        █ █     ╵╵╵ █ █      ", "        s s     ggg s s      "),
    ("        ▀ ▀         ▀ ▀     ", "        n n         n n     "),
]


class World:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.flakes = []      # [x, y, kind]
        self.drift = [0] * WIDTH
        self.count = 0
        self.nap = 0
        self.tick = 0

    def step(self):
        self.tick += 1
        if self.nap:
            self.nap -= 1
            if not self.nap:
                self.count = 0
                self.drift = [0] * WIDTH
        falling = []
        for x, y, kind in self.flakes:
            y += 1
            if self.rng.random() < 0.25:
                x = (x + self.rng.choice((-1, 1))) % WIDTH
            if y < GROUND:
                falling.append([x, y, kind])
            else:
                self.land(x)
        self.flakes = falling
        if self.rng.random() < 0.6:
            self.flakes.append([self.rng.randrange(WIDTH), 0,
                                self.rng.choice("**+··.")])

    def land(self, x):
        self.drift[x] = min(self.drift[x] + 1, 3)
        if not self.nap:
            self.count += 1
            if self.count >= GOAL:
                self.count = GOAL
                self.nap = NAP_TICKS

    def words(self):
        if self.nap:
            return "%d... so sleepy... zzz" % GOAL
        if self.count == 0:
            return "Ready? Let's count!"
        if self.count % 10 == 0:
            return "%d! Baa-rilliant!" % self.count
        return "%d snowflake%s..." % (self.count, "" if self.count == 1 else "s")


def put(grid, x, y, text, colour):
    for i, ch in enumerate(text):
        if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
            grid[y][x + i] = (ch, colour)


def draw(world):
    """Return HEIGHT rows of WIDTH (character, colour key) cells."""
    grid = [[(" ", " ")] * WIDTH for _ in range(HEIGHT)]
    for tx, ty in ((2, 9), (48, 10)):
        for i in range(5):
            put(grid, tx + 4 - i, ty + i, "▲" * (2 * i + 1), "t")
        put(grid, tx + 4, ty + 5, "█", "n")
    for x, y, kind in world.flakes:
        put(grid, x, y, kind, "w" if kind in "*+" else "b")
    for row, part in enumerate(("▄██", "██ ", " ▀██")):
        put(grid, 51 + (row == 0), 1 + row, part.rstrip(), "y")
    for x, depth in enumerate(world.drift):
        put(grid, x, GROUND, "▁▂▂▃"[depth], "w")
    for row, (art, paint) in enumerate(SHEEP):
        start = len(art) - len(art.lstrip())
        for i in range(start, len(art.rstrip())):
            ch = art[i]
            if ch == "o" and row == 2 and (world.nap or world.tick % 30 == 0):
                ch = "-"
            put(grid, SHEEP_X + i, SHEEP_Y + row, ch, paint[i])
    put(grid, SHEEP_X + 9, SHEEP_Y - 1, "*", "e")   # one to keep
    if world.nap:
        put(grid, 43, 6, "z", "b")
        put(grid, 45, 5, "Z", "e")
    text = world.words()
    left = (WIDTH - len(text) - 4) // 2
    put(grid, left, 1, "╭" + "─" * (len(text) + 2) + "╮", "s")
    put(grid, left, 2, "│ " + " " * len(text) + " │", "s")
    put(grid, left + 2, 2, text, "y")
    put(grid, left, 3, "╰" + "─" * (len(text) + 2) + "╯", "s")
    put(grid, 29, 3, "┬", "s")
    put(grid, 29, 4, "╵", "s")
    filled = world.count * 20 // GOAL
    put(grid, 14, HEIGHT - 1, "sleepy-meter ", "s")
    put(grid, 27, HEIGHT - 1, "■" * filled, "e")
    put(grid, 27 + filled, HEIGHT - 1, "·" * (20 - filled), "d")
    return grid


def render(world):
    lines = []
    for row in draw(world):
        out, last = [], ""
        for ch, key in row:
            code = COLOURS[key]
            if ch != " " and code != last:
                out.append("\x1b[0;%sm" % code)
                last = code
            out.append(ch)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate(world, delay=0.15):
    write = sys.stdout.write
    try:
        write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            size = shutil.get_terminal_size((WIDTH, HEIGHT))
            if size.columns < WIDTH or size.lines < HEIGHT:
                write("\x1b[H\x1b[2JPlease make me %dx%d" % (WIDTH, HEIGHT))
            else:
                write("\x1b[H" + render(world))
            sys.stdout.flush()
            world.step()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


def main(argv):
    if "--once" in argv:
        world = World(seed=24)
        for _ in range(70):
            world.step()
        print(render(world))
    else:
        animate(World())


if __name__ == "__main__":
    main(sys.argv[1:])
