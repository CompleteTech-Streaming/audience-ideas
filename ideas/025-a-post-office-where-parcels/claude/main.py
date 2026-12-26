"""A tiny post office: parcels ride the belt, get stamped and drop into bins."""
import sys
import time

WIDTH, HEIGHT = 60, 18
SPACING = 12            # ticks (and columns) between two parcels
PARCEL_W = 6
PRESS_X = 14            # column where the stamp comes down
BELT_Y = 10
FALL = 6                # ticks from the belt to the bottom of a bin
BINS = (("SNOWHILL", 23), ("PINEFORD", 35), ("BELL BAY", 47))
ORDER = (0, 2, 1, 2, 0, 1)   # which bin each parcel is for, repeating
PAPER = (26, 124, 29)   # blue, red, green: one colour per town
ONCE_TICK = 173   # a thump and two parcels falling at once

WALL, WOOD, DIM, CREAM, GOLD, WHITE = 180, 137, 243, 230, 220, 255
RED, GREEN, METAL, NIGHT = 196, 34, 250, 17


def destination(i):
    return ORDER[i % len(ORDER)]


def centre(i, t):
    """Column of the middle of parcel number i at tick t, if still riding."""
    return t - i * SPACING - PARCEL_W // 2


def fall_age(i, t):
    """Ticks since parcel i reached its bin; negative while it is riding."""
    return centre(i, t) - BINS[destination(i)][1]


def delivered(t):
    """How many parcels have landed in each bin by tick t."""
    counts = []
    for b, (_, x) in enumerate(BINS):
        # the newest parcel number that could have landed in this bin
        last = (t - PARCEL_W // 2 - x - FALL) // SPACING
        full, rest = divmod(max(0, last + 1), len(ORDER))
        counts.append(full * ORDER.count(b) + ORDER[:rest].count(b))
    return counts


def new_canvas():
    return [[(" ", None, None)] * WIDTH for _ in range(HEIGHT)]


def put(c, x, y, text, fg=None, bg=None):
    """Write text, clipped to the canvas. bg=None keeps what is behind."""
    if not 0 <= y < HEIGHT:
        return
    for k, ch in enumerate(text):
        if 0 <= x + k < WIDTH:
            c[y][x + k] = (ch, fg, c[y][x + k][2] if bg is None else bg)


def parcel(c, x, y, colour, stamped):
    put(c, x, y, "  ┃   ", GOLD, colour)
    put(c, x, y + 1, "━━╋━━━", GOLD, colour)
    put(c, x, y + 2, "  ┃   ", GOLD, colour)
    if stamped:
        put(c, x + 4, y, "✓ ", RED, CREAM)


def room(c, t):
    put(c, 0, 0, "▄" * WIDTH, 88)
    put(c, 15, 0, " ✉  THE LITTLE POST OFFICE  ✉ ", CREAM, 88)

    # window with a snowy night
    put(c, 27, 2, "╭──────┬──────╮", WOOD)
    for row in range(3, 6):
        put(c, 27, row, "│", WOOD)
        put(c, 28, row, " " * 13, None, NIGHT)
        put(c, 34, row, "│", WOOD, NIGHT)
        put(c, 41, row, "│", WOOD)
    put(c, 27, 6, "╰──────┴──────╯", WOOD)
    for k, col in enumerate((0, 2, 4, 7, 9, 11, 12)):
        row = (t // 3 + k * 2) % 3
        put(c, 28 + col, 3 + row, "·" if k % 2 else "*", WHITE)

    # clock: one minute hand step every few seconds
    hand = "◴◷◶◵"[(t // 24) % 4]
    put(c, 48, 2, "╭───╮", GOLD)
    put(c, 48, 3, f"│ {hand} │", GOLD)
    put(c, 48, 4, "╰───╯", GOLD)

    # garland
    for x in range(20, 60):
        if x % 4 == 0:
            put(c, x, 1, "●", (RED, GOLD, 39)[(x // 4 + t // 5) % 3])
        else:
            put(c, x, 1, "~", GREEN)


def press(c, t):
    near = (t - PARCEL_W // 2 - PRESS_X + 1) % SPACING
    down = near < 3 and t >= PRESS_X + 2
    head = 5 if down else 3
    for row in range(1, head):
        put(c, PRESS_X - 1, row, "║║", METAL)
    put(c, PRESS_X - 3, head, "▗████▖", METAL)
    put(c, PRESS_X - 3, head + 1, " ▀▀▀▀ ", RED)
    put(c, 2, 3, "┌───────┐", WOOD)
    put(c, 2, 4, "│ STAMP │", CREAM)
    put(c, 2, 5, "└───────┘", WOOD)
    if down and near:
        put(c, PRESS_X + 4, 5, "thump!", GOLD)


def belt(c, t):
    put(c, 0, BELT_Y, "".join("━" if (x - t) % 4 else "┿" for x in range(52)),
        METAL, 238)
    spin = "|/─\\"[t % 4]
    for x in range(1, 52, 7):
        put(c, x, BELT_Y + 1, f"({spin})", DIM)
    put(c, 52, BELT_Y, "▌", DIM)


def bins(c, t):
    for (name, x), colour, count in zip(BINS, PAPER, delivered(t)):
        for row in range(13, 16):
            put(c, x - 5, row, "┃", WOOD)
            put(c, x + 4, row, "┃", WOOD)
        put(c, x - 5, 16, "┗" + "━" * 8 + "┛", WOOD)
        put(c, x - 5, 17, f" {name} ", CREAM, colour)
        put(c, x + 5, 16, str(count % 100), GOLD)


def tree(c, t):
    for row, leaves in enumerate(("▲", "▲▲▲", "▲▲▲▲▲", "▲▲▲▲▲▲▲")):
        x = 55 - len(leaves) // 2
        put(c, x, 12 + row, leaves, GREEN)
        for k in range(1, len(leaves) - 1, 2):
            put(c, x + k, 12 + row, "●", (RED, GOLD, 39)[(row + k + t // 4) % 3])
    put(c, 55, 11, "★", GOLD)
    put(c, 54, 16, "▐█▌", WOOD)


def cat(c, t):
    """The post office cat, who supervises and sometimes blinks."""
    eyes = "- -" if t % 40 < 3 else "o o"
    put(c, 4, 12, " /\\_/\\", 215)
    put(c, 4, 13, f"( {eyes} )", 215)
    put(c, 4, 14, " > ^ <", 215)
    put(c, 4, 15, " /   \\" + ("_/" if t // 6 % 2 else "__"), 215)
    put(c, 4, 16, "(_| |_)", 215)
    put(c, 1, 17, "chief inspector", DIM)


def parcels(c, t):
    newest = (t - 1) // SPACING
    resting = {}
    # only the last dozen can be on screen; older ones are buried in the bins
    for i in range(max(0, newest - 11), newest + 1):
        b, age = destination(i), fall_age(i, t)
        x = BINS[b][1]
        if age < 0:
            mid = centre(i, t)
            parcel(c, mid - PARCEL_W // 2, BELT_Y - 3, PAPER[b],
                   mid >= PRESS_X)
        elif age < FALL:
            if age < 5:   # the trap door is open
                put(c, x - 3, BELT_Y, " " * PARCEL_W, None, 0)
                put(c, x - 3, BELT_Y + 1, " " * PARCEL_W)
            parcel(c, x - 3, min(13, BELT_Y - 2 + age), PAPER[b], True)
        else:
            resting[b] = i
    for b in resting:
        falling = any(destination(i) == b and 0 <= fall_age(i, t) < FALL
                      for i in range(max(0, newest - 11), newest + 1))
        if not falling:
            parcel(c, BINS[b][1] - 3, 13, PAPER[b], True)


def scene(t):
    c = new_canvas()
    room(c, t)
    belt(c, t)
    bins(c, t)
    tree(c, t)
    cat(c, t)
    parcels(c, t)
    press(c, t)
    return c


def render(t):
    """The picture at tick t as HEIGHT lines of coloured text."""
    lines = []
    for row in scene(t):
        out, last = [], None
        for ch, fg, bg in row:
            if (fg, bg) != last:
                out.append("\x1b[0m")
                if fg is not None:
                    out.append(f"\x1b[38;5;{fg}m")
                if bg is not None:
                    out.append(f"\x1b[48;5;{bg}m")
                last = (fg, bg)
            out.append(ch)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate():
    out = sys.stdout
    try:
        # alternate screen, hidden cursor, no line wrapping
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        t = 0
        while True:
            out.write("\x1b[H" + render(t))
            out.flush()
            time.sleep(0.12)
            t += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(render(ONCE_TICK))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
