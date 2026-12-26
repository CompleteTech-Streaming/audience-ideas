"""A sheep in a scarf counting snowflakes. Standard library only."""
import argparse
import os
import random
import sys
import time

W, H = 60, 18
GROUND = 16          # a flake that reaches this row has landed
SLEEPY = 30          # counting this high sends the sheep to sleep
NAP = 40             # ticks of snoozing before starting over
SHEEP_X, SHEEP_Y = 5, 6
FLAKES = "*+·.'"

# 256-colour codes: (foreground, background)
SKY = 17
STYLES = {
    "t": (255, SKY), "d": (110, SKY), "y": (229, SKY), "w": (240, 255),
    "f": (253, 238), "n": (217, 238), "e": (238, 255), "r": (160, SKY), "c": (231, 160),
    "F": (160, SKY), "l": (250, SKY), "s": (153, 255), "b": (16, 231),
    "g": (34, SKY), "o": (130, SKY),
}

def _sheep():
    """Build the sheep, mirrored about column 12, as (characters, colours)."""
    rows = [[[" ", " "] for _ in range(25)] for _ in range(10)]

    def paint(row, col, text, colour):
        for i, ch in enumerate(text):
            rows[row][col + i] = [ch, colour]

    # fleece: (row, left edge, inside)
    for row, left, inside in (
        (0, 6, "@@@@@@@@@@@"), (1, 4, "   @     @     @ "),
        (2, 2, "  @               @ "), (3, 1, "                     "),
        (4, 2, "  @               @ "), (5, 3, "     @       @     "),
        (7, 2, "    @     @     @    "), (8, 4, " @   @   @   @ "),
    ):
        inside = inside[:25 - 2 * left - 2].ljust(25 - 2 * left - 2)
        paint(row, left, "(" + inside.replace("@", "~") + ")", "w")
    paint(0, 6, ".-~-.-~-.-~-.", "w")
    for row, left in ((2, 9), (3, 8), (4, 9), (5, 10)):
        paint(row, left, " " * (25 - 2 * left), "f")
    paint(3, 4, "▄███", "e")      # droopy ears
    paint(3, 17, "███▄", "e")
    paint(4, 4, "▀▀", "e")
    paint(4, 19, "▀▀", "e")
    paint(4, 12, "▾", "n")
    paint(5, 11, "`-'", "f")
    for col in range(5, 20):      # striped scarf
        paint(6, col, "█", "r" if (col - 5) // 3 % 2 == 0 else "c")
    paint(9, 8, "▐▌", "l")
    paint(9, 15, "▐▌", "l")
    return [("".join(c for c, _ in r), "".join(k for _, k in r)) for r in rows]


SHEEP = _sheep()
EYES = (10, 14)      # columns of the eyes inside the sheep


class Sim:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.flakes = []     # [x, y, char, pace]
        self.snow = [0] * W  # how deep the ground snow is, 0..3
        self.count = 0
        self.nap = 0
        self.tick = 0
        self.last_x = W // 2

    @property
    def asleep(self):
        return self.nap > 0

    def step(self):
        self.tick += 1
        if self.nap:
            self.nap -= 1
            if not self.nap:     # wake up and start all over again
                self.count = 0
                self.snow = [0] * W
        falling = []
        for x, y, ch, pace in self.flakes:
            if (self.tick + pace) % 4 == 0:     # drift down, out of step
                y += 1
                x = (x + self.rng.choice((-1, 0, 0, 1))) % W
            if y >= GROUND:
                self.land(x)
            else:
                falling.append([x, y, ch, pace])
        self.flakes = falling
        if self.tick % 3 == 0:
            rng = self.rng
            self.flakes.append(
                [rng.randrange(W), 1, rng.choice(FLAKES), rng.randrange(4)])

    def land(self, x):
        self.snow[x] = min(3, self.snow[x] + 1)
        if self.asleep:
            return               # nobody counts in their sleep
        self.count += 1
        self.last_x = x
        if self.count >= SLEEPY:
            self.nap = NAP

    def speech(self):
        if self.asleep:
            return ["Zzz... so many", "sheep... er, flakes"]
        if self.count == 0:
            return ["Ready?", "Let's count!"]
        if self.count % 10 == 0:
            return [f"{self.count}!", "Baa-rilliant!"]
        if self.count >= SLEEPY - 5:
            return [f"{self.count}... *yawn*", "getting sleepy"]
        return [f"{self.count}!", "snowflakes"]


def tally(n):
    """Tally marks in bundles of five."""
    full, rest = divmod(n, 5)
    return ["╫╫╫╫"] * full + (["|" * rest] if rest else [])


def put(grid, x, y, text, style):
    for i, ch in enumerate(text):
        if 0 <= y < H and 0 <= x + i < W:
            grid[y][x + i] = (ch, style)


def draw_sheep(grid, sim):
    for row, (chars, colours) in enumerate(SHEEP):
        for col, (ch, style) in enumerate(zip(chars, colours)):
            if style != " ":
                put(grid, SHEEP_X + col, SHEEP_Y + row, ch, style)
    y = SHEEP_Y + 3
    if sim.asleep or sim.tick % 23 == 0:
        eye, shift = "-", 0
        if not sim.asleep:
            eye = "~"
    else:                        # watch the latest flake
        eye = "●"
        middle = SHEEP_X + 12
        shift = -1 if sim.last_x < middle - 8 else 1 if sim.last_x > middle + 8 else 0
    for col in EYES:
        put(grid, SHEEP_X + col + shift, y, eye, "f")
    # the loose end of the scarf, swaying in the breeze
    sway = (sim.tick // 6) % 2
    tx = SHEEP_X + 16
    put(grid, tx, SHEEP_Y + 7, "███", "r")
    put(grid, tx + sway, SHEEP_Y + 8, "███", "r")
    put(grid, tx + sway, SHEEP_Y + 9, "╿╿╿", "F")


def draw_bubble(grid, lines):
    width = max(len(s) for s in lines) + 2
    x, y = 32, 4
    put(grid, x, y, "╭" + "─" * width + "╮", "b")
    for i, text in enumerate(lines, 1):
        put(grid, x, y + i, "│" + text.center(width) + "│", "b")
    put(grid, x, y + len(lines) + 1, "╰" + "─" * width + "╯", "b")
    put(grid, x - 2, y + len(lines) + 2, "╱", "t")


def draw_sign(grid, count):
    x, y = 36, 10
    put(grid, x, y, "┌" + "─" * 18 + "┐", "o")
    marks = tally(count)
    for row in range(2):
        text = " ".join(marks[row * 3:row * 3 + 3])
        put(grid, x, y + 1 + row, "│ " + text.ljust(16) + " │", "o")
    put(grid, x, y + 3, "└────────┬─────────┘", "o")
    put(grid, x + 9, y + 4, "│", "o")
    put(grid, x + 9, y + 5, "│", "o")


def render(sim):
    grid = [[(" ", "t")] * W for _ in range(H)]
    put(grid, 50, 2, "▄█▀", "y")         # crescent moon
    put(grid, 49, 3, "██", "y")
    put(grid, 50, 4, "▀█▄", "y")
    for x, y, ch, _ in sim.flakes:
        put(grid, x, y, ch, "t" if ch in "*+" else "d")
    put(grid, 2, 12, "★", "y")           # little pine
    put(grid, 1, 13, "▟█▙", "g")
    put(grid, 0, 14, "▟███▙", "g")
    put(grid, 2, 15, "█", "o")
    for x in range(W):
        depth = sim.snow[x]
        if depth:
            if grid[GROUND - 1][x][0] == " ":
                put(grid, x, GROUND - 1, " ▁▂▃"[depth], "t")
        put(grid, x, GROUND, " ", "s")
        put(grid, x, GROUND + 1, "·" if x % 7 == 3 else " ", "s")
    draw_sign(grid, sim.count)
    draw_sheep(grid, sim)
    draw_bubble(grid, sim.speech())
    if sim.asleep:
        for i, z in enumerate("zzZ"):
            put(grid, 25 + i * 2, 6 - i, z, "y")
    put(grid, 2, 0, "❅ The Snowflake Census ❅", "y")
    label = f"counted: {sim.count}"
    put(grid, W - 2 - len(label), 0, label, "t")
    return grid


def to_ansi(grid):
    out = []
    for row in grid:
        line, last = "", None
        for ch, style in row:
            if style != last:
                fg, bg = STYLES[style]
                line += f"\x1b[38;5;{fg};48;5;{bg}m"
                last = style
            line += ch
        out.append(line + "\x1b[0m")
    return "\n".join(out)


def still():
    """A finished picture: run until the sheep has counted a good few."""
    sim = Sim(seed=25)
    while sim.count < 23:
        sim.step()
    return sim


def animate(out, delay=0.15, frames=None):
    sim = Sim()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while frames is None or sim.tick < frames:
            try:
                cols, rows = os.get_terminal_size(out.fileno())
            except (OSError, ValueError):
                cols, rows = W, H
            if cols < W or rows < H:
                frame = f"\x1b[2JPlease make me {W}x{H}."
            else:
                frame = to_ansi(render(sim))
            out.write("\x1b[H" + frame)
            out.flush()
            time.sleep(delay)
            sim.step()
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description="A sheep counts snowflakes.")
    parser.add_argument("--once", action="store_true", help="print one picture")
    if parser.parse_args(argv).once:
        print(to_ansi(render(still())))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
