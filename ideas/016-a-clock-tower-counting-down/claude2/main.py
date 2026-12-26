"""A snowy clock tower counting down to midnight. Ctrl+C to stop."""
import math
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
CX, CY = 29, 8                       # centre of the clock face
FACE = (5, 7, 8, 8, 8, 7, 5)         # half width of each face row

FAST_FROM, FINAL = 600, 10           # seconds left: start, and real-time finale
FAST_TIME, PARTY_TIME = 20.0, 14.0   # real seconds
CYCLE = FAST_TIME + FINAL + PARTY_TIME
ONCE_LEFT = 5 * 60

SKY, STONE, STONE_DARK, ROOF, SNOW, GOLD = 17, 137, 95, 24, 255, 220
CREAM, INK, RED, WOOD, GREEN, GLOW = 230, 235, 124, 94, 29, 214


def timeline(elapsed):
    """Return (seconds left before midnight, seconds since midnight or None)."""
    t = elapsed % CYCLE
    if t < FAST_TIME:
        return FAST_FROM - (FAST_FROM - FINAL) * t / FAST_TIME, None
    t -= FAST_TIME
    if t < FINAL:
        return FINAL - t, None
    return 0, t - FINAL


def clock_text(left):
    """Digital time for a number of seconds before midnight."""
    s = (86400 - math.ceil(left)) % 86400
    return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}"


def caption(left):
    if left <= 0:
        return "BONG!  BONG!  It's midnight!  BONG!  BONG!"
    whole = math.ceil(left)
    if whole <= FINAL:
        return f">>>  {whole}  <<<"
    if whole < 60:
        return f"{whole} seconds to midnight"
    minutes = math.ceil(whole / 60)
    unit = "minute" if minutes == 1 else "minutes"
    return f"{minutes} {unit} to midnight"


def hand_angles(left):
    """Clockwise angles from twelve, in turns: (hour, minute)."""
    s = (86400 - left) % 43200
    return s / 43200, s % 3600 / 3600


def hand_cells(turn, length):
    """Cells covered by a hand; terminal cells are about twice as tall as wide."""
    a = turn * 2 * math.pi
    dx, dy = math.sin(a) * 2, -math.cos(a)
    cells = []
    for i in range(1, 25):
        r = length * i / 24
        cell = (CX + round(dx * r), CY + round(dy * r))
        if cell != (CX, CY) and cell not in cells:
            cells.append(cell)
    return cells


def hand_char(turn, heavy):
    sector = round(turn * 8) % 4
    return ("┃╱━╲" if heavy else "│╱─╲")[sector]


class Canvas:
    def __init__(self):
        self.cells = [[(" ", 255, SKY) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, fg, bg=None):
        for i, ch in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                self.cells[y][x + i] = (ch, fg, self.cells[y][x + i][2] if bg is None else bg)

    def plain(self):
        return "\n".join("".join(c[0] for c in row) for row in self.cells)

    def ansi_rows(self):
        rows = []
        for row in self.cells:
            out, last = [], None
            for ch, fg, bg in row:
                if (fg, bg) != last:
                    out.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                    last = (fg, bg)
                out.append(ch)
            rows.append("".join(out) + "\x1b[0m")
        return rows


def draw_sky(c):
    for x, y in ((3, 3), (12, 1), (17, 5), (21, 1), (38, 2), (45, 4), (57, 1), (52, 6), (8, 6)):
        c.put(x, y, "·", 189)
    c.put(5, 0, "▄██▄", 229)
    c.put(4, 1, "███▀", 229)
    c.put(5, 2, "▀██▄▄", 229)


def draw_tree(c, x, top):
    for i, row in enumerate(("▲", "▟█▙", "▟███▙", "▟█████▙")):
        c.put(x - i, top + i, row, GREEN)
    c.put(x, top, "▲", SNOW)
    c.put(x, top + 4, "█", WOOD)


def draw_house(c, x, wall):
    c.put(x + 2, 11, "▁▁▁▁▁", SNOW)
    c.put(x + 1, 12, "◢█████◣", SNOW)
    c.put(x, 13, "◢███████◣", SNOW)
    for y in (14, 15):
        c.put(x + 1, y, "       ", INK, wall)
    for wx in (x + 2, x + 6):
        c.put(wx, 14, "▦", INK, GLOW)
    c.put(x + 4, 15, "▋", WOOD, wall)


def draw_tower(c, left, frame):
    c.put(CX, 0, "★", GOLD)
    for y, half in ((1, 2), (2, 5), (3, 8)):
        c.put(CX - half, y, "◢", SNOW)
        c.put(CX - half + 1, y, "█" * (2 * half - 1), ROOF)
        c.put(CX + half, y, "◣", SNOW)
    c.put(CX - 12, 4, "▄" * 25, SNOW)

    for y in range(5, 16):
        c.put(CX - 11, y, " " * 23, STONE_DARK, STONE)
        c.put(CX - 11, y, "▌", STONE_DARK)
        c.put(CX + 11, y, "▐", STONE_DARK)

    for i, half in enumerate(FACE):
        y = 5 + i
        c.put(CX - half - 1, y, "▐", CREAM)
        c.put(CX - half, y, " " * (2 * half + 1), INK, CREAM)
        c.put(CX + half + 1, y, "▌", CREAM)
    for x, y, mark in ((CX - 1, 5, "12"), (CX + 7, CY, "3"), (CX, 11, "6"), (CX - 7, CY, "9"),
                       (CX - 5, 6, "·"), (CX + 5, 6, "·"), (CX - 5, 10, "·"), (CX + 5, 10, "·")):
        c.put(x, y, mark, INK)

    hour, minute = hand_angles(left)
    for turn, length, heavy, colour in ((minute, 2.6, False, RED), (hour, 1.6, True, INK)):
        for x, y in hand_cells(turn, length):
            c.put(x, y, hand_char(turn, heavy), colour)
    c.put(CX, CY, "●", GOLD)

    c.put(CX - 12, 12, "▀" * 25, SNOW, STONE)
    for x in (CX - 8, CX + 7):
        c.put(x, 13, "▗▖", GLOW)
        c.put(x, 14, "▐▌", GLOW)
    c.put(CX - 2, 13, "▗███▖", WOOD)
    for y in (14, 15):
        c.put(CX - 2, y, "  │  ", INK, WOOD)
    swing = (-1, 0, 1, 0)[frame // 2 % 4] if left <= 0 else 0
    for x in (CX - 9, CX + 9):
        c.put(x + swing, 15, "♠" if left <= 0 else " ", GOLD)


def draw_fireworks(c, since):
    bursts = ((12, 4, 213), (47, 3, 87), (9, 8, 220), (50, 8, 120), (44, 1, 209))
    for i, (x, y, colour) in enumerate(bursts):
        age = (since * 1.4 + i * 0.37) % 1.8
        radius = 1 + age * 2.2
        for k in range(10):
            a = k * math.pi / 5
            px, py = x + round(math.cos(a) * radius * 1.8), y + round(math.sin(a) * radius * 0.8)
            if 0 <= px < WIDTH and 0 <= py < 11 and c.cells[py][px][0] in " ·":
                if c.cells[py][px][2] == SKY:
                    c.put(px, py, "*" if age < 1.1 else "·", colour)


def draw_snow(c, frame):
    rng = random.Random(2412)
    for _ in range(70):
        x, y = rng.randrange(WIDTH), rng.randrange(16)
        speed, phase = rng.choice((0.12, 0.2, 0.3)), rng.random() * 6
        px = round(x + math.sin(frame * 0.08 + phase) * 1.5) % WIDTH
        py = int(y + frame * speed) % 16
        ch, _fg, bg = c.cells[py][px]
        if ch == " " and bg == SKY:
            c.put(px, py, "*" if speed > 0.25 else "•" if speed > 0.15 else "·", SNOW)


def scene(left, frame=0, since=None):
    c = Canvas()
    draw_sky(c)
    draw_tree(c, 14, 11)
    draw_tree(c, 44, 11)
    draw_house(c, 1, 131)
    draw_house(c, 47, 66)
    draw_tower(c, left, frame)
    if since is not None:
        draw_fireworks(c, since)
    draw_snow(c, frame)
    c.put(0, 16, "▆▆▇▇▆▅▅▆▇▇▇▆▆▅▆▆▇" + "▇" * 24 + "▇▆▅▅▆▇▇▆▆▅▆▇▇▇▆▆▅▆", SNOW)
    text = f"{caption(left)}   {clock_text(left)}" if left > 0 else caption(left)
    c.put(0, 17, text.center(WIDTH), INK, SNOW)
    return c


def run(out):
    start, frame = time.monotonic(), 0
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            left, since = timeline(time.monotonic() - start)
            rows = scene(left, frame, since).ansi_rows()
            out.write("".join(f"\x1b[{i + 1};1H{row}" for i, row in enumerate(rows)))
            out.flush()
            frame += 1
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(scene(ONCE_LEFT).ansi_rows()))
    else:
        run(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
