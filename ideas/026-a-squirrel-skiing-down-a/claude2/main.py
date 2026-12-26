"""A squirrel skiing down a snowy rooftop. Ctrl+C to stop; --once for one picture."""
import sys
import time

W, H = 60, 18
CYCLE = 84                      # frames in one run down the roof
CHIMNEY_X, CHIMNEY_W = 31, 5
CHIMNEY_TOP = 9
JUMP = (10, 44)                 # the sprite's left edge takes off and lands here
JUMP_HEIGHT = 4
POSTER = 39                     # frame shown by --once: high over the chimney

SKY = (17, 17, 18, 18, 18, 19, 19, 54, 54, 55, 55, 60, 60, 61, 61, 61, 61, 61)
SNOW, SNOW_SHADE, ROOF, BEAM = 255, 153, 88, 52

# Each sprite row is paired with a row of colour keys.
SPRITE = (
    (" .@@.          ", " TTTT          "),
    ("@@@@@@    /\\/\\ ", "TTTTTT    FFFF "),
    ("@@' '@   ( o  >", "TTTTTT   FFFEFN"),
    (" @@. ~~=SSSS_/ ", " TTT SSSSSSSFF "),
    ("  '@@(  ,,)\\   ", "  TTTF  BBFF   "),
    ("     _/ _/     ", "     FF FF     "),
)
COLOURS = {"T": 172, "F": 215, "E": 16, "N": 217, "S": 196, "B": 230}
SPRITE_W = len(SPRITE[0][0])


def roof_y(x):
    """Row of the snow surface at column x."""
    return 9 + min(max(x, 0), W - 1) * 6 // (W - 1)


def squirrel_pos(t):
    """Left edge of the sprite, height above the roof, and whether it is airborne."""
    x = t % CYCLE - 12 if t % CYCLE < 72 else 60
    lift = 0
    start, end = JUMP
    if start < x < end:
        p = (x - start) / (end - start)
        lift = round(JUMP_HEIGHT * (1 - (2 * p - 1) ** 4))  # flat-topped arc
    return x, lift, lift > 0


def feet_row(t):
    """Row of the squirrel's feet; in the air it rides level with the skis."""
    x, lift, _ = squirrel_pos(t)
    ref = x + 2 if lift else x + 7
    return max(len(SPRITE) - 1, roof_y(ref) - 2 - lift)


def ski_cells(t):
    """Ski cells: tilted with the roof on the snow, level in the air."""
    x, _, airborne = squirrel_pos(t)
    return [(c, feet_row(t) + 1 if airborne else roof_y(c) - 1)
            for c in range(x + 2, x + 14)]


def sprite_cells(t):
    x = squirrel_pos(t)[0]
    top = feet_row(t) - len(SPRITE) + 1
    for dy, (art, keys) in enumerate(SPRITE):
        for dx, (ch, key) in enumerate(zip(art, keys)):
            if key != " ":
                yield x + dx, top + dy, ch, COLOURS[key]


def render(t):
    """Return H rows of W cells, each cell being (character, foreground, background)."""
    grid = [[(" ", 255, SKY[y]) for _ in range(W)] for y in range(H)]

    def put(x, y, ch, fg, bg=None):
        if 0 <= x < W and 0 <= y < H:
            grid[y][x] = (ch, fg, grid[y][x][2] if bg is None else bg)

    def text(x, y, s, fg, bg=None):
        for i, ch in enumerate(s):
            put(x + i, y, ch, fg, bg)

    # Stars, moon and falling snow.
    for i, (x, y) in enumerate(((4, 1), (13, 3), (22, 0), (29, 2), (38, 1),
                                (44, 4), (57, 5), (9, 6), (35, 5))):
        put(x, y, "+" if (t // 6 + i) % 5 == 0 else "·", 229)
    for dy, row in enumerate((" ▄██▄ ", "██████", " ▀██▀ ")):
        for dx, ch in enumerate(row):
            if ch != " ":
                put(50 + dx, 1 + dy, ch, 230)
    for i in range(34):
        x = (i * 23 + (t // 5 + i) % 3) % W
        y = (i * 7 + t // (2 + i % 3)) % H
        put(x, y, "*" if i % 6 == 0 else "·", 195 if i % 2 else 252)

    # The house: snow on the eaves, shingles, a wooden wall and warm windows.
    for x in range(W):
        top = roof_y(x)
        put(x, top, "█", SNOW)
        put(x, top + 1, "▀", SNOW_SHADE, ROOF)
        for y in range(top + 2, H):
            put(x, y, "◡" if (x + 2 * y) % 4 == 0 else " ", 131, ROOF if y < top + 3 else 94)
            if y >= top + 3:
                put(x, y, "─" if (x + y * 5) % 11 else "┴", 58, 94)
        if x % 7 in (2, 5) and top + 2 < H:
            put(x, top + 2, "▼", 195)  # icicles
    for wx, wy in ((4, 14), (16, 15), (29, 16), (44, 17)):
        for row in range(min(3, H - wy)):
            text(wx, wy + row, ("┌─┬─┐", "│ │ │", "└─┴─┘")[row], 130, 221)

    # Chimney with a snowy cap and drifting smoke.
    for y in range(CHIMNEY_TOP, roof_y(CHIMNEY_X + CHIMNEY_W - 1) + 1):
        for dx in range(CHIMNEY_W):
            put(CHIMNEY_X + dx, y, "┴" if (dx + 2 * y) % 3 == 0 else "─", 217, 124)
    text(CHIMNEY_X - 1, CHIMNEY_TOP - 1, "▄" * (CHIMNEY_W + 2), SNOW)
    for i in range(4):
        age = (t // 3 + i * 2) % 8
        put(CHIMNEY_X + 2 - age, CHIMNEY_TOP - 2 - age // 2, "░" if age > 3 else "▒", 146)

    # Tracks and spray behind the skis, then the skis and the squirrel.
    x, lift, airborne = squirrel_pos(t)
    if not airborne:
        for i in range(1, 7):
            cx = x + 2 - i
            put(cx, roof_y(cx) - 1 - (i + t) % (1 + i // 2), "∙" if i < 4 else "·", SNOW)
    else:
        for i in range(1, 5):  # whoosh lines
            put(x - i * 2 + 1, roof_y(x + 7) - 3 - lift + i % 2 * 2, "─", 153)
    for cx, cy in ski_cells(t):
        put(cx, cy, "▀", 45)
    tip_x, tip_y = ski_cells(t)[-1]
    put(tip_x + 1, tip_y, "╯", 45)
    for cx, cy, ch, fg in sprite_cells(t):
        put(cx, cy, ch, fg)

    # A snowdrift at the end of the roof swallows the squirrel.
    for i, height in enumerate((1, 1, 2, 2, 3, 3, 3, 2)):
        for y in range(roof_y(52 + i) - height, roof_y(52 + i)):
            put(52 + i, y, "█", SNOW)

    if airborne and abs(x - 30) < 9:
        text(8, 3, " WHEEEE! ", 18, 226)
    if t % CYCLE >= 66:  # poof into the drift
        spread = min((t % CYCLE - 66) // 2, 6)
        for dx, dy in ((-2, -1), (-1, -2), (0, -3), (1, -2), (2, -1)):
            put(54 + dx * (1 + spread // 2), 12 + dy * (1 + spread // 3), "*", SNOW)
        text(46, 8, " POOF! ", 18, SNOW)
    return grid


def to_ansi(grid):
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


def animate(out=sys.stdout, delay=0.08):
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        t = 0
        while True:
            out.write("\x1b[H" + to_ansi(render(t)))
            out.flush()
            time.sleep(delay)
            t += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(to_ansi(render(POSTER)))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
