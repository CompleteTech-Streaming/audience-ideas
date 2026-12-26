#!/usr/bin/env python3
"""A lantern festival on a frozen lake, drawn in the terminal."""
import math
import random
import shutil
import sys
import time

WIDTH, HEIGHT = 60, 18
SHORE = 10  # first row of ice
ONCE_TIME = 21.0
SKY = [17, 17, 17, 18, 18, 54, 54, 60, 96, 132]
ICE = [67, 31, 31, 25, 25, 24, 23, 23]
# (paper, glow) colours
PAPER = [(214, 229), (208, 223), (202, 216), (196, 217), (220, 230)]


class Canvas:
    def __init__(self):
        self.cells = [[(" ", 255, bg)] * WIDTH
                      for bg in SKY[:SHORE] + ICE[:HEIGHT - SHORE]]

    def put(self, x, y, text, fg, bg=None):
        """Draw text, clipped to the canvas. Spaces are see-through."""
        for i, ch in enumerate(text):
            col = x + i
            if ch != " " and 0 <= col < WIDTH and 0 <= y < HEIGHT:
                old = self.cells[y][col][2]
                self.cells[y][col] = (ch, fg, old if bg is None else bg)

    def lines(self, width=WIDTH, height=HEIGHT):
        out = []
        for row in self.cells[:height]:
            parts, last = [], None
            for ch, fg, bg in row[:width]:
                if (fg, bg) != last:
                    parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                    last = (fg, bg)
                parts.append(ch)
            out.append("".join(parts) + "\x1b[0m")
        return out


# The sky in the --once picture: (column, rows above the ice, size, colour)
FLEET = [
    (8, 7.5, 2, 0), (27, 5.5, 2, 2), (40, 8.5, 2, 3),
    (2, 4.5, 1, 1), (18, 8.5, 1, 3), (20, 3.5, 1, 4), (35, 3.5, 1, 0),
    (55, 5.5, 1, 1), (46, 3.5, 1, 2), (57, 9.5, 1, 4),
    (15, 5.5, 0, 0), (24, 9.5, 0, 1), (33, 7.5, 0, 4), (13, 2.5, 0, 2),
    (43, 4.5, 0, 0), (52, 2.5, 0, 3), (34, 9.5, 0, 2), (4, 9.5, 0, 4),
]
PERIOD = SHORE + 2


def lanterns(t):
    """Where each sky lantern is at time t: (x, y, size, colour number)."""
    found = []
    for i, (lane, start, size, colour) in enumerate(FLEET):
        speed = (0.25, 0.4, 0.55)[size]
        height = (start + speed * (t - ONCE_TIME)) % PERIOD  # rise and repeat
        sway = math.sin((t - ONCE_TIME) * 0.6 + i) * 1.4
        found.append((round(lane + sway), SHORE - 1 - int(height), size, colour))
    return found


def draw_sky(c, t):
    rng = random.Random(3)
    for i in range(34):
        x, y = rng.randrange(WIDTH), rng.randrange(SHORE - 3)
        bright = math.sin(t * 1.7 + i * 2.1) > 0.4
        c.put(x, y, "+" if bright and i % 7 == 0 else "·",
              231 if bright else 103)
    c.put(48, 1, "▄██▄", 230)
    c.put(47, 2, "██████", 230)
    c.put(48, 2, "█▓", 223, 230)
    c.put(48, 3, "▀██▀", 230)


def draw_shore(c, t):
    for x in range(WIDTH):
        hill = 1.6 + math.sin(x / 7) + 0.6 * math.sin(x / 3.1 + 2)
        if hill > 2:
            c.put(x, SHORE - 2, "▄", 60)
        c.put(x, SHORE - 1, "█", 60)
    for x in (1, 4, 6, 17, 37, 40, 53, 56, 58):
        c.put(x, SHORE - 2, "▲", 23)
        c.put(x - 1, SHORE - 1, "▟█▙", 23, 60)
    for x in (10, 44):  # cabins with flickering windows
        glow = 220 if math.sin(t * 3 + x) > -0.6 else 214
        c.put(x, SHORE - 2, "▗▄▄▄▖", 255)
        c.put(x, SHORE - 1, "█▪█▪█", glow, 94)
    for x in range(19, 37):  # string of bunting lamps
        sag = "˙" if x % 3 else "●"
        c.put(x, SHORE - 1, sag, PAPER[x // 3 % len(PAPER)][0], 60)


def draw_lantern(c, x, y, size, colour):
    paper, glow = PAPER[colour]
    if size == 2:
        # a warm halo: tint the sky around the big lanterns
        for row in range(y - 1, y + 2):
            for col in range(x - 1, x + 6):
                corner = row != y and col in (x - 1, x + 5)
                if 0 <= row < SHORE and 0 <= col < WIDTH and not corner:
                    c.cells[row][col] = (" ", 255, 95)
        c.put(x, y - 1, "▗███▖", paper)
        c.put(x, y, "█", paper)
        c.put(x + 1, y, "▒✦▒", glow, paper)
        c.put(x + 4, y, "█", paper)
        c.put(x, y + 1, "▝▀▀▀▘", paper)
        c.put(x + 2, y + 2, "▀", 226)
    elif size == 1:
        c.put(x, y, "▟█▙", paper)
        c.put(x, y + 1, "▝▀▘", paper)
        c.put(x + 1, y, "▪", glow, paper)
    else:
        c.put(x, y, "•", paper)


def draw_reflections(c, flying, t):
    for x, y, size, colour in flying:
        row = SHORE + int((SHORE - 1 - y) * 0.7)
        marks = (("·",), ("≈≈≈", " ~ "), ("≈≈≈≈≈", " ≈≈≈ ", "  ~  "))[size]
        for down, mark in enumerate(marks):
            wobble = round(math.sin(t * 2 + (row + down) * 1.9))
            if row + down < HEIGHT - 1:
                c.put(x + wobble, row + down, mark, PAPER[colour][0])
    for x in (10, 44):  # cabin windows on the ice
        c.put(x + 1, SHORE, "¦ ¦", 222)


def draw_ice(c, t):
    for x, y in ((3, 12), (15, 15), (29, 11), (41, 16), (52, 13), (22, 13)):
        c.put(x, y, "─ ─", 110)
    # skaters glide to and fro: (row, start, speed, coat colour)
    for row, start, speed, coat in ((11, 8, 2.0, 203), (13, 40, -2.8, 120),
                                    (15, 24, 1.5, 213)):
        span = WIDTH - 8
        pos = (start + speed * t) % (2 * span)
        x = 4 + int(pos if pos < span else 2 * span - pos)
        right = (pos < span) == (speed > 0)
        stride = int(t * 3 + start) % 2
        c.put(x - 3 if right else x + 4, row + 1, "··", 153)
        c.put(x + 1, row - 1, "●", 223)
        c.put(x, row, "/█>" if right else "<█\\", coat)
        c.put(x, row + 1, ("┘ └" if stride else " ╜╲ "[:3]), 253)
    for x in (2, 55):  # standing lanterns at the edges
        flame = 226 if math.sin(t * 5 + x) > 0 else 214
        c.put(x, 14, "▗▄▖", 160)
        c.put(x, 15, "▐ ▌", 160)
        c.put(x + 1, 15, "♦", flame, 223)
        c.put(x + 1, 16, "┃", 137)


def render(t):
    c = Canvas()
    flying = lanterns(t)
    draw_sky(c, t)
    for lantern in sorted(flying, key=lambda item: item[2]):
        draw_lantern(c, *lantern)
    draw_shore(c, t)  # drawn after, so new lanterns rise from behind it
    draw_reflections(c, flying, t)
    draw_ice(c, t)
    title = " ✦ Lantern Festival on the Frozen Lake ✦ "
    left = (WIDTH - len(title)) // 2
    for i, ch in enumerate(title):
        c.cells[HEIGHT - 1][left + i] = (ch, 230, 23)
    return c


def animate(out=sys.stdout, sleep=time.sleep):
    start = time.monotonic()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            size = shutil.get_terminal_size((WIDTH, HEIGHT))
            frame = render(ONCE_TIME + time.monotonic() - start)
            # no newline after the last row, so the screen never scrolls
            out.write("\x1b[H" + "\n".join(
                frame.lines(size.columns, size.lines)) + "\x1b[J")
            out.flush()
            sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(ONCE_TIME).lines()))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
