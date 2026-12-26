"""Snowflake Post: parcels ride a conveyor belt, get stamped and drop into sacks."""
import sys
import time

WIDTH, HEIGHT = 60, 18
SPACING = 12                    # ticks (and columns) between two parcels
FALL = 6                        # ticks from the trapdoor to inside the sack
STAMP_X = 13
CHUTES = (23, 37, 51)           # one trapdoor column per kind
KINDS = (("★", 220, "STARS"), ("♥", 203, "HEARTS"), ("▲", 78, "TREES"))
PATTERN = (0, 2, 1, 1, 0, 2, 0, 1, 2)
ONCE_TICK = 135             # one parcel under the stamp, one falling

WOOD, STEEL, DIM, SNOW, GOLD, CARD, SKY = 137, 250, 242, 255, 222, 180, 67


def kind_of(i):
    return PATTERN[i % len(PATTERN)]


def drop_tick(i):
    """The tick at which parcel i is right over its own trapdoor."""
    return i * SPACING + CHUTES[kind_of(i)] + 2


def parcels(t):
    """Every parcel in sight at tick t, as (number, centre column, ticks fallen)."""
    seen = []
    first = max(0, (t - max(CHUTES) - FALL - 2) // SPACING)
    for i in range(first, t // SPACING + 1):
        fallen = max(0, t - drop_tick(i))
        if fallen < FALL:
            seen.append((i, min(t - i * SPACING - 2, CHUTES[kind_of(i)]), fallen))
    return seen


def sorted_count(t, kind):
    """How many parcels of one kind have landed in their sack by tick t."""
    landed = t - CHUTES[kind] - 2 - FALL
    if landed < 0:
        return 0
    full, rest = divmod(landed // SPACING + 1, len(PATTERN))
    return full * PATTERN.count(kind) + PATTERN[:rest].count(kind)


def put(grid, x, y, text, colour):
    """Write text into the grid; anything outside the walls is clipped."""
    for dx, ch in enumerate(text):
        if 0 < x + dx < WIDTH - 1 and 0 < y < HEIGHT - 1:
            grid[y][x + dx] = (ch, colour)


def draw_room(grid, t):
    for x in (2, 49):
        put(grid, x, 1, "╭───┬───╮", WOOD)
        put(grid, x, 2, "│   │   │", WOOD)
        put(grid, x, 3, "│   │   │", WOOD)
        put(grid, x, 4, "╰───┴───╯", WOOD)
        for n, column in enumerate((1, 3, 5, 7)):
            row = (t // 3 + n * 3 + x // 7) % 4
            if row < 2:
                put(grid, x + column, 2 + row, "*" if n % 2 else "·", SNOW)
    for n, x in enumerate(range(21, 55, 3)):          # a string of lights
        put(grid, x - 1, 5, "╌╌", DIM)
        lit = (203, 220, 78, SKY)[(n + t // 5) % 4]
        put(grid, x + 1, 5, "●", lit)
    put(grid, 20, 1, "╔══════════════════╗", GOLD)
    put(grid, 20, 2, "║  SNOWFLAKE POST  ║", GOLD)
    put(grid, 20, 3, "╚══════════════════╝", GOLD)
    total = sum(sorted_count(t, k) for k in range(3))
    put(grid, 20, 4, f"parcels sorted: {total}".center(20), STEEL)


def draw_stamper(grid, t):
    down = any(abs(x - STAMP_X) <= 1 and not fallen for _, x, fallen in parcels(t))
    head = 6 if down else 5
    put(grid, STAMP_X - 1, 1, "═╦═", DIM)
    for y in range(2, head):
        put(grid, STAMP_X, y, "║", STEEL)
    put(grid, STAMP_X - 2, head, "▟███▙", 167)
    if down:
        put(grid, STAMP_X - 6, head, "tok!", SNOW)


def draw_belt(grid, t, moving):
    put(grid, 1, 10, "━" * 58, STEEL)
    for x in range(1, WIDTH - 1):
        if (x - t) % 4 == 0:
            put(grid, x, 10, "┿", DIM)
    spin = "◐◓◑◒"[t % 4]
    for x in range(3, WIDTH - 2, 6):
        put(grid, x - 1, 11, f"({spin})", DIM)
    for i, x, fallen in moving:
        if t >= drop_tick(i):          # the trapdoor swings open
            put(grid, x - 4, 10, "╲       ╱", STEEL)
            put(grid, x - 3, 11, " " * 7, DIM)


def draw_parcel(grid, i, x, fallen):
    stamped = x >= STAMP_X
    symbol, colour, _ = KINDS[kind_of(i)]
    ribbon = colour if stamped else STEEL
    y = 7 + fallen
    put(grid, x - 3, y, "┌──┬──┐", CARD)
    put(grid, x - 3, y + 1, "│     │", CARD)
    put(grid, x - 3, y + 2, "└──┴──┘", CARD)
    put(grid, x, y + 1, symbol if stamped else "?", ribbon)
    put(grid, x, y, "┬", ribbon)
    put(grid, x, y + 2, "┴", ribbon)


def draw_sacks(grid, t):
    for kind, (x, (symbol, colour, name)) in enumerate(zip(CHUTES, KINDS)):
        put(grid, x - 5, 12, "╲         ╱", colour)
        put(grid, x - 5, 13, " ╲▁▁▁▁▁▁▁╱ ", colour)
        put(grid, x - 5, 14, f" │{symbol + ' ' + str(sorted_count(t, kind)):^7}│ ", colour)
        put(grid, x - 5, 15, " ╰───────╯ ", colour)
        put(grid, x - 4, 16, f"{name:^9}", colour)


def draw_clerk(grid, t):
    """A penguin in a red cap keeps an eye on the stamper."""
    eyes = "-" if t % 40 < 3 else "o"
    put(grid, 8, 12, "▄█▄", 167)
    put(grid, 7, 13, f"({eyes}v{eyes})", SNOW)
    put(grid, 6, 14, "/(   )\\", STEEL)
    put(grid, 8, 15, "^ ^", 214)
    put(grid, 3, 16, "on duty: Pip", DIM)


def frame(t):
    """The whole picture at tick t: HEIGHT rows of WIDTH (character, colour) cells."""
    grid = [[(" ", 0)] * WIDTH for _ in range(HEIGHT)]
    moving = parcels(t)
    draw_room(grid, t)
    draw_stamper(grid, t)
    draw_belt(grid, t, moving)
    for parcel in moving:
        draw_parcel(grid, *parcel)
    draw_sacks(grid, t)              # after the parcels, so they fall inside
    for y in (7, 8, 9):              # parcels slide out from behind the hatch
        grid[y][1] = ("▌", WOOD)
    draw_clerk(grid, t)
    edge = "─" * (WIDTH - 2)
    grid[0] = [(c, WOOD) for c in f"╭{edge}╮"]
    grid[-1] = [(c, WOOD) for c in f"╰{edge}╯"]
    for row in grid[1:-1]:
        row[0] = row[-1] = ("│", WOOD)
    return grid


def render(grid):
    lines = []
    for row in grid:
        out, last = [], None
        for ch, colour in row:
            if ch != " " and colour != last:
                out.append(f"\x1b[38;5;{colour}m")
                last = colour
            out.append(ch)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate():
    t = 0
    try:
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            sys.stdout.write("\x1b[H" + render(frame(t)))
            sys.stdout.flush()
            time.sleep(0.1)
            t += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


def main(argv):
    if "--once" in argv:
        print(render(frame(ONCE_TICK)))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
