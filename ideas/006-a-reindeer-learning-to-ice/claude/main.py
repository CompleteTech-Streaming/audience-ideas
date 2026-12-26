"""A reindeer learning to ice skate on a pond."""
import math
import shutil
import sys
import time

WIDTH, HEIGHT = 60, 18
FPS = 10

SKY, SNOW, ICE, BANNER = 17, 255, 153, 18
BROWN, DARK, RED, WHITE, GOLD, PINE, TRACK, SCARF = 94, 236, 196, 231, 220, 29, 67, 160

# (name, length in frames, caption)
LESSONS = [
    ("wobble", 50, "Lesson 1: Standing up. Easy... ish."),
    ("push", 40, "Lesson 2: One little push..."),
    ("fall", 40, "Oof! The ice is very slippery."),
    ("glide", 90, "Lesson 3: Glide, glide, glide!"),
    ("spin", 40, "Lesson 4: A twirl!"),
    ("bow", 40, "Ta-da! A real skating reindeer."),
]
CYCLE = sum(length for _, length, _ in LESSONS)

SIDE = [
    "      ╲╿╱ ╲╿╱ ",
    "        ╲ ╱   ",
    "        ▐█•█▄@",
    "      ~~▓▓▀▀  ",
    " ▗▄▄▄▄▄██▌    ",
    " ▝███████▘    ",
    "   ╱╲   ╱╲    ",
    "  ═╧═  ═╧═    ",
]
FRONT = [
    "  ╲╿╱    ╲╿╱  ",
    "     ╲  ╱     ",
    "    ▐█••█▌    ",
    "     ▝@▘      ",
    "    ~▓▓▓▓     ",
    "    ▐████▌    ",
    "     ╱  ╲     ",
    "    ═╧  ╧═    ",
]
BACK = [
    "  ╲╿╱    ╲╿╱  ",
    "     ╲  ╱     ",
    "    ▐████▌    ",
    "     ▝██▘     ",
    "    ▓▓▓▓~     ",
    "    ▐█▀▀█▌    ",
    "     ╱  ╲     ",
    "    ═╧  ╧═    ",
]
SPLAT = [
    "      ╲╿╱ ╲╿╱ ",
    "        ╲ ╱   ",
    "        ▐█×█▄@",
    " ▗▄▄▄▄~~▓▓▀▀  ",
    "═╧═▀█████▀═╧═ ",
]
MIRROR = str.maketrans("╱╲▐▌▗▖▝▘▟▙▄", "╲╱▌▐▖▗▘▝▙▟▄")


def lesson_at(t):
    """Return (name, frames into lesson, lesson length, caption)."""
    t %= CYCLE
    for name, length, caption in LESSONS:
        if t < length:
            return name, t, length, caption
        t -= length
    raise AssertionError("unreachable")


def ease(p):
    return (1 - math.cos(math.pi * p)) / 2


def pose(t):
    """Return (sprite rows, left column, top row) for frame t."""
    name, i, length, _ = lesson_at(t)
    p = i / length
    art, x, y, left = SIDE, 6, 8, False
    if name == "wobble":
        x = 6 + round(math.sin(i * 0.9))
    elif name == "push":
        x = 6 + round(24 * p * p)
    elif name == "fall":
        x = 30 + round(5 * ease(min(1, p * 2)))
        if p < 0.65:
            art, y = SPLAT, 11
    elif name == "glide":
        # across to the right, back to the left, then to the middle
        if p < 0.3:
            x = 35 + round(9 * ease(p / 0.3))
        elif p < 0.75:
            x, left = 44 - round(40 * ease((p - 0.3) / 0.45)), True
        else:
            x = 4 + round(19 * ease((p - 0.75) / 0.25))
    elif name == "spin":
        x = 23
        turn = (i // 3) % 4
        art, left = [SIDE, FRONT, SIDE, BACK][turn], turn == 2
    else:
        art, x = FRONT, 23
    if left:
        art = [row[::-1].translate(MIRROR) for row in art]
    return art, x, y, left


class Canvas:
    def __init__(self):
        self.cells = [[(" ", WHITE, SKY)] * WIDTH for _ in range(HEIGHT)]

    def put(self, x, y, text, fg, bg=None):
        """Draw text, clipped to the canvas. bg=None keeps what is behind."""
        if not 0 <= y < HEIGHT:
            return
        for n, ch in enumerate(text):
            if 0 <= x + n < WIDTH:
                behind = self.cells[y][x + n][2]
                self.cells[y][x + n] = (ch, fg, behind if bg is None else bg)

    def text(self):
        return "\n".join("".join(c[0] for c in row) for row in self.cells)

    def rows(self):
        """Each row as a string with ANSI colour codes."""
        out = []
        for row in self.cells:
            parts, last = [], None
            for ch, fg, bg in row:
                if (fg, bg) != last:
                    parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                    last = (fg, bg)
                parts.append(ch)
            out.append("".join(parts) + "\x1b[0m")
        return out


def scenery(c, t):
    for n, (x, y) in enumerate([(3, 1), (11, 2), (19, 1), (27, 3), (34, 1),
                                (41, 2), (57, 1), (46, 4), (15, 4)]):
        c.put(x, y, "+" if (t // 6 + n) % 7 == 0 else "·", GOLD if n % 3 == 0 else WHITE)
    c.put(50, 1, "▄██▄", 230)
    c.put(50, 2, "▀██▀", 230)
    # snowy hills behind the pond
    for x in range(WIDTH):
        top = 5 + round(math.sin(x / 7) * 0.8)
        c.put(x, top, "▄", SNOW)
        for y in range(top + 1, HEIGHT - 1):
            c.put(x, y, " ", SNOW, SNOW)
    for x, y in [(2, 2), (8, 3), (53, 3), (45, 3)]:
        for n, row in enumerate(["▲", "▟█▙", "▟███▙"]):
            c.put(x + 2 - len(row) // 2, y + n, row, PINE)
        c.put(x + 2, y + 3, "┃", BROWN)
    # the frozen pond
    for y in range(7, HEIGHT - 1):
        half = round(30 * math.sqrt(max(0, 1 - ((y - 11.5) / 5.6) ** 2)))
        c.put(30 - half, y, " " * (2 * half), WHITE, ICE)
    for x, y in [(8, 9), (47, 10), (15, 14), (39, 15), (52, 12), (25, 8)]:
        c.put(x, y, "╱ ╱", WHITE)


def tracks(c, t):
    """Skate marks left behind during the last few seconds of this lesson."""
    name, i, _, _ = lesson_at(t)
    if name not in ("push", "glide", "spin"):
        return
    for back in range(min(i, 45), 0, -1):
        _, x, _, _ = pose(t - back)
        c.put(x + 3, 15 + back // 12 % 2, "~" if back < 15 else "·", TRACK)


def reindeer(c, art, x, y):
    colours = {"@": RED, "▓": RED, "~": RED, "═": DARK, "╧": DARK, "╿": 130}
    for n, row in enumerate(art):
        start = len(row) - len(row.lstrip())
        for col in range(start, len(row.rstrip())):
            ch = row[col]
            if ch in "•×":  # an eye on the brown face
                c.put(x + col, y + n, ch, WHITE, BROWN)
            else:
                c.put(x + col, y + n, "●" if ch == "@" else ch, colours.get(ch, BROWN))


def extras(c, t):
    name, i, length, _ = lesson_at(t)
    _, x, y, _ = pose(t)
    if name == "wobble":
        side = x + 15 if i // 4 % 2 else x - 2
        c.put(side, y + 4, "((" if side < x else "))", TRACK)
    elif name == "fall" and i < length * 0.65:
        for k in range(3):
            angle = i * 0.5 + k * 2.1
            c.put(x + 9 + round(4 * math.cos(angle)), y - 2 + round(math.sin(angle)), "*", 166)
    elif name in ("spin", "bow"):
        for k in range(10):
            angle = k * 0.628 + i * 0.15
            c.put(x + 6 + round(14 * math.cos(angle)), y + 2 + round(4 * math.sin(angle)),
                  "✦" if (k + i // 3) % 2 else "·", [RED, 166, 26, 90][k % 4])


def snowfall(c, t):
    for k in range(22):
        x = (k * 37 + round(math.sin((t + k * 9) / 12))) % WIDTH
        y = (k * 11 + (t + k) // 4) % (HEIGHT - 1)
        if c.cells[y][x][0] == " " and c.cells[y][x][2] == SKY:
            c.put(x, y, "*" if k % 4 == 0 else "·", WHITE)


def banners(c, caption):
    c.put(0, HEIGHT - 1, caption.center(WIDTH), GOLD, BANNER)
    title = " THE REINDEER'S FIRST SKATE "
    c.put((WIDTH - len(title)) // 2, 0, title, WHITE, RED)


def frame(t):
    c = Canvas()
    scenery(c, t)
    tracks(c, t)
    art, x, y, _ = pose(t)
    reindeer(c, art, x, y)
    extras(c, t)
    snowfall(c, t)
    banners(c, lesson_at(t)[3])
    return c


def still():
    """The finished picture: a proud glide after skating a figure eight."""
    c = Canvas()
    scenery(c, 0)
    for k in range(160):
        a = k * math.tau / 160
        c.put(30 + round(23 * math.sin(a)), 14 + round(1.6 * math.sin(2 * a)), "·", TRACK)
    reindeer(c, SIDE, 23, 7)
    for x, y, ch, colour in [(17, 9, "✦", RED), (41, 8, "✦", 90), (14, 12, "·", 26),
                             (45, 11, "✦", 166), (20, 7, "·", 90), (40, 13, "·", RED)]:
        c.put(x, y, ch, colour)
    snowfall(c, 0)
    banners(c, "Ta-da! A real skating reindeer.")
    return c


def animate(out):
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    try:
        t, size = 0, None
        while True:
            now = shutil.get_terminal_size()
            if now != size:
                size = now
                out.write("\x1b[0m\x1b[2J")
            if size.columns < WIDTH or size.lines < HEIGHT:
                out.write(f"\x1b[HNeed {WIDTH}x{HEIGHT}"[:size.columns + 3])
            else:
                out.write("".join(f"\x1b[{n};1H{row}"
                                  for n, row in enumerate(frame(t).rows(), 1)))
            out.flush()
            time.sleep(1 / FPS)
            t += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print("\n".join(still().rows()))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
