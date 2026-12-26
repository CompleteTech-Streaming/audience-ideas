"""A gingerbread house being decorated piece by piece."""
import shutil
import signal
import sys
import time

WIDTH, HEIGHT = 60, 17
MID = 30
RESET = "\033[0m"

# 256-colour palette
SKY, SNOWBG, DOUGH, ROOF, DOORBG, GLASS = 17, 255, 130, 94, 52, 220
WHITE, RED, GREEN, PINK, YELLOW, CYAN, PURPLE = 231, 196, 34, 212, 226, 87, 141
DKGREEN, TRUNK, COOKIE, GREY, SHADE = 28, 94, 173, 250, 137


def put(cells, x, y, text, fg, bg=None):
    """Add text to a piece; bg=None keeps whatever is underneath."""
    for i, ch in enumerate(text):
        cells.append((x + i, y, ch, fg, bg))


def walls():
    c = []
    for y in range(9, 15):
        put(c, 19, y, " " * 22, SHADE, DOUGH)
    return c


def roof():
    c = []
    for i, y in enumerate(range(2, 9)):
        half = 2 * i + 2
        put(c, MID - half, y, "◢" if i < 6 else "▟", ROOF)
        put(c, MID - half + 1, y, " " * (2 * half - 2), SHADE, ROOF)
        put(c, MID + half - 1, y, "◣" if i < 6 else "▙", ROOF)
    return c


def chimney():
    c = []
    put(c, 34, 2, "▄▄▄▄", WHITE)
    for y in (3, 4):
        put(c, 34, y, "▤▤▤▤", SHADE, 124)
    put(c, 36, 1, "°", GREY)
    put(c, 38, 0, "o O", GREY)
    return c


def icing():
    c = []
    for i, y in enumerate(range(2, 9)):
        half = 2 * i + 2
        put(c, MID - half, y, "▞▘", WHITE)
        put(c, MID + half - 2, y, "▝▚", WHITE)
    put(c, 29, 2, "▀▀", WHITE, ROOF)
    # leave the chimney in front of the roof edge
    c = [cell for cell in c if not (34 <= cell[0] <= 37 and cell[1] <= 4)]
    put(c, 17, 9, "▜▛▀▜▛▀▜▛▀▜▛▀▜▛▀▜▛▀▜▛▀▜▛▀▜▛", WHITE)
    return c


def shingles():
    c = []
    for y, x, n in ((4, 27, 3), (6, 23, 5)):
        for k in range(n):
            put(c, x + 3 * k, y, "◡◡", WHITE)
    return c


def door():
    c = []
    put(c, 27, 11, "▗▄▄▄▄▖", DOORBG, DOUGH)
    for y in (12, 13, 14):
        put(c, 27, y, "      ", WHITE, DOORBG)
    put(c, 31, 13, "●", YELLOW)
    return c


def windows():
    c = []
    for x in (21, 35):
        put(c, x, 10, "▄▄▄▄", WHITE, DOUGH)
        put(c, x, 11, " ┼┼ ", DOORBG, GLASS)
        put(c, x, 12, " ┼┼ ", DOORBG, GLASS)
        put(c, x, 13, "▀▀▀▀", WHITE, DOUGH)
    put(c, 29, 5, "╭╮", WHITE)
    put(c, 29, 6, "╰╯", WHITE)
    return c


def canes():
    c = []
    for x, hook in ((17, "╭╮"), (41, "╭╮")):
        put(c, x, 10, hook, RED)
        for y in range(11, 15):
            left = x == 17
            put(c, x if left else x + 1, y, "█", RED if y % 2 else WHITE)
    return c


def gumdrops():
    c = []
    colours = (RED, GREEN, YELLOW, PINK, CYAN, PURPLE)
    for k, x in enumerate(range(19, 42, 3)):
        put(c, x, 8, "●", colours[k % 6])
    return c


def peppermints():
    c = []
    for x, y in ((26, 5), (33, 5), (21, 7), (29, 7), (37, 7)):
        put(c, x, y, "@", RED, WHITE)
    return c


def wreath():
    c = []
    put(c, 29, 12, "@@", GREEN, DOORBG)
    put(c, 28, 12, "❨", GREEN)
    put(c, 31, 12, "❩", GREEN)
    put(c, 29, 13, "⋈", RED)
    return c


def path():
    c = []
    put(c, 26, 15, "░▒░▒░▒░▒", 174, SNOWBG)
    for x, fg in ((19, RED), (23, GREEN), (36, GREEN), (40, RED)):
        put(c, x, 14, "▲", fg)
    return c


def friend():
    c = []
    put(c, 49, 11, " ▄▄ ", COOKIE)
    put(c, 49, 12, "(°°)", DOORBG, COOKIE)
    put(c, 47, 13, "━━", COOKIE)
    put(c, 49, 13, " ●● ", RED, COOKIE)
    put(c, 53, 13, "━━", COOKIE)
    put(c, 49, 14, "▛  ▜", COOKIE)
    return c


def trees():
    c = []
    for x in (3, 9):
        top = 9 if x == 3 else 11
        for i, y in enumerate(range(top, 14)):
            half = i % 3 + 1 + i // 3
            put(c, x + 3 - half, y, "▟" + "█" * (2 * half - 2) + "▙",
                DKGREEN)
        put(c, x + 2, 14, "██", TRUNK)
    put(c, 5, 8, "★", YELLOW)
    for x, y, fg in ((5, 10, RED), (6, 12, YELLOW), (3, 13, CYAN),
                     (12, 12, PINK), (10, 13, RED)):
        put(c, x, y, "●", fg, DKGREEN)
    return c


def star():
    c = []
    put(c, 29, 0, "\\/", YELLOW)
    put(c, 28, 1, "─★★─", YELLOW)
    return c


PIECES = (
    ("gingerbread walls", walls), ("a chocolate roof", roof),
    ("the chimney", chimney), ("snowy white icing", icing),
    ("sugar shingles", shingles), ("a cosy door", door),
    ("glowing windows", windows), ("candy canes", canes),
    ("gumdrops", gumdrops), ("peppermints", peppermints),
    ("a holly wreath", wreath), ("a candy path", path),
    ("a gingerbread friend", friend), ("little trees", trees),
    ("the star on top", star),
)


def background(tick):
    grid = [[(" ", WHITE, SKY) for _ in range(WIDTH)] for _ in range(HEIGHT)]
    for n in range(34):
        x = (n * 17 + n * n * 3) % WIDTH
        y = (n * 5 + tick // 3 * (n % 2 + 1)) % 15
        grid[y][x] = ("·" if n % 3 else "*", GREY if n % 3 else WHITE, SKY)
    for x, y, part in ((50, 2, "▗██▖"), (49, 3, "▐██"), (50, 4, "▝██▘")):
        for i, ch in enumerate(part):
            grid[y][x + i] = (ch, 230, SKY)
    for x in range(WIDTH):
        grid[15][x] = (" ", GREY, SNOWBG)
        grid[16][x] = (" ", WHITE, SKY)
    for x in range(1, WIDTH, 7):
        grid[15][x] = ("˳", GREY, SNOWBG)
    return grid


def draw(grid, cells):
    for x, y, ch, fg, bg in cells:
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            grid[y][x] = (ch, fg, grid[y][x][2] if bg is None else bg)


def render(done, part=0.0, tick=0):
    """Scene with `done` whole pieces plus a fraction `part` of the next."""
    done = max(0, min(done, len(PIECES)))
    grid = background(tick)
    for _, make in PIECES[:done]:
        draw(grid, make())
    finished = done == len(PIECES)
    if finished:
        caption = "✦ Merry Christmas! Sweet house, all done. ✦"
    else:
        name, make = PIECES[done]
        cells = make()
        shown = int(len(cells) * max(0.0, min(part, 1.0)))
        draw(grid, cells[:shown])
        if 0 < shown < len(cells):
            x, y = cells[shown][:2]
            draw(grid, [(x, y, "✚", YELLOW, None)])
        caption = f"Adding {name}…  {done + 1}/{len(PIECES)}"
    if finished and tick % 4 >= 2:  # twinkle
        swap = {RED: GREEN, GREEN: RED, YELLOW: CYAN, CYAN: YELLOW,
                PINK: PURPLE, PURPLE: PINK}
        for x, y, ch, fg, _ in gumdrops():
            grid[y][x] = (ch, swap[fg], grid[y][x][2])
    start = (WIDTH - len(caption)) // 2
    draw(grid, [(start + i, 16, ch, YELLOW, None)
                for i, ch in enumerate(caption)])
    return grid


def to_lines(grid, width=WIDTH):
    lines = []
    for row in grid:
        out, last = [], None
        for ch, fg, bg in row[:width]:
            if (fg, bg) != last:
                out.append(f"\033[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            out.append(ch)
        lines.append("".join(out) + RESET)
    return lines


def frames():
    """Endless (done, part, tick) sequence: build, admire, start again."""
    tick = 0
    while True:
        for done in range(len(PIECES)):
            for step in range(1, 13):
                yield done, step / 12, tick
                tick += 1
        for _ in range(80):
            yield len(PIECES), 0.0, tick
            tick += 1


def stop(signum, frame):
    raise KeyboardInterrupt


def animate(out=sys.stdout, delay=0.09):
    signal.signal(signal.SIGTERM, stop)
    try:
        out.write("\033[?1049h\033[?25l\033[?7l\033[2J")
        for frame in frames():
            size = shutil.get_terminal_size((WIDTH, HEIGHT))
            lines = to_lines(render(*frame), size.columns)[:size.lines]
            out.write("".join(f"\033[{n};1H{line}"
                              for n, line in enumerate(lines, 1)))
            out.flush()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\033[?7h\033[?25h\033[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print("\n".join(to_lines(render(len(PIECES)))))
    else:
        animate()


if __name__ == "__main__":
    main()
