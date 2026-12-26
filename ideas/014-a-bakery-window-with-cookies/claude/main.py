"""A bakery window with cookies that dance. Ctrl+C to leave; --once for a picture."""
import shutil
import sys
import time

WIDTH, HEIGHT = 60, 18
FPS = 6


def rgb(r, g, b):
    return (r, g, b)


NIGHT, SNOW = rgb(18, 24, 52), rgb(235, 242, 255)
GLOW, GLOW_LOW = rgb(92, 48, 30), rgb(112, 62, 34)
WOOD, WOOD_DARK = rgb(160, 98, 52), rgb(104, 60, 34)
RED, CREAM = rgb(196, 48, 56), rgb(250, 232, 196)
GOLD, GREEN = rgb(255, 208, 84), rgb(104, 208, 124)
PINK, BLUE = rgb(255, 140, 178), rgb(130, 196, 255)
GINGER, BISCUIT, SUGAR = rgb(230, 148, 72), rgb(244, 196, 112), rgb(255, 236, 150)

# Each cookie has the same four moves: left arm up, hop, right arm up, hop.
# All sprites are 9 columns by 5 rows.
COOKIES = [
    ("Ginger", GINGER, [
        ["   ___   ", " \\(^o^)  ", "  ( : )\\ ", "   / \\   ", "  _/  |  "],
        ["   ___   ", "  (^-^)  ", " --(:)-- ", "   / \\   ", "  d   b  "],
        ["   ___   ", "  (^o^)/ ", " /( : )  ", "   / \\   ", "  |  \\_  "],
        ["   ___   ", " \\(^-^)/ ", "   (:)   ", "   / \\   ", "  d   b  "],
    ]),
    ("Choco", BISCUIT, [
        ["  .---.  ", "\\( o o ) ", " ( .v. )\\", "  '---'  ", "  _/  |  "],
        ["  .---.  ", " ( ^ ^ ) ", "-( .o. )-", "  '---'  ", "  d   b  "],
        ["  .---.  ", " ( o o )/", "/( .v. ) ", "  '---'  ", "  |  \\_  "],
        ["  .---.  ", "\\( ^ ^ )/", " ( .o. ) ", "  '---'  ", "  d   b  "],
    ]),
    ("Star", SUGAR, [
        ["    A    ", "\\__/ \\__ ", " '.^o^.'\\", "  /.^.\\  ", "  _/  |  "],
        ["    A    ", " __/ \\__ ", " '.^-^.' ", "  /.^.\\  ", "  d   b  "],
        ["    A    ", " __/ \\__/", "/'.^o^.' ", "  /.^.\\  ", "  |  \\_  "],
        ["    A    ", "\\__/ \\__/", " '.^-^.' ", "  /.^.\\  ", "  d   b  "],
    ]),
    ("Minty", GREEN, [
        ["   _^_   ", " \\/o o\\  ", "  \\_u_/\\ ", "  /___\\  ", "  _/  |  "],
        ["   _^_   ", "  /^ ^\\  ", " -\\_o_/- ", "  /___\\  ", "  d   b  "],
        ["   _^_   ", "  /o o\\/ ", " /\\_u_/  ", "  /___\\  ", "  |  \\_  "],
        ["   _^_   ", " \\/^ ^\\/ ", "  \\_o_/  ", "  /___\\  ", "  d   b  "],
    ]),
]
SPOTS = (6, 19, 32, 45)  # left column of each dancer
FLOOR = 11  # lowest row of a standing dancer


class Canvas:
    def __init__(self):
        self.cells = [[(" ", SNOW, NIGHT) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, fg=SNOW, bg=None, clear=True):
        """Write text, clipped to the canvas. With clear=False, spaces are see-through."""
        for i, ch in enumerate(text):
            col = x + i
            if 0 <= col < WIDTH and 0 <= y < HEIGHT and (clear or ch != " "):
                self.cells[y][col] = (ch, fg, bg or self.cells[y][col][2])

    def plain(self):
        return ["".join(cell[0] for cell in row) for row in self.cells]

    def ansi(self, columns=WIDTH, rows=HEIGHT):
        lines = []
        for row in self.cells[:max(rows, 0)]:
            out, last = [], None
            for ch, fg, bg in row[:max(columns, 0)]:
                if (fg, bg) != last:
                    out.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))
                    last = (fg, bg)
                out.append(ch)
            lines.append("".join(out) + "\x1b[0m")
        return "\n".join(lines)


def draw_outside(c, tick):
    # Snow drifts down the night sky and past the walls.
    for i in range(34):
        x = (i * 23 + (tick // 4 + i) % 3) % WIDTH
        y = (i * 7 + tick // (2 + i % 2)) % 16
        c.put(x, y, "*" if i % 5 == 0 else ".", SNOW)


def draw_shop(c, tick):
    c.put(13, 0, "╭" + "─" * 31 + "╮", GOLD, WOOD_DARK)
    c.put(13, 1, "│" + " " * 31 + "│", CREAM, WOOD_DARK)
    c.put(15, 1, "★ THE DANCING COOKIE BAKERY ★", CREAM)
    for x in (15, 43):
        c.put(x, 1, "★", GOLD)
    # Striped awning with a scalloped edge.
    for x in range(2, 58):
        stripe = RED if (x - 2) // 4 % 2 == 0 else CREAM
        c.put(x, 2, " ", bg=stripe)
        c.put(x, 3, "▝▀▀▘"[(x - 2) % 4], stripe, NIGHT)
    # Window: frame, warm light inside.
    for y in range(5, 14):
        c.put(3, y, "┃", CREAM, WOOD)
        c.put(4, y, " " * 52, bg=GLOW if y < 10 else GLOW_LOW)
        c.put(56, y, "┃", CREAM, WOOD)
    c.put(3, 4, "┏" + "━" * 52 + "┓", CREAM, WOOD)
    c.put(3, 14, "┗" + "━" * 52 + "┛", CREAM, WOOD)
    # Fairy lights take turns twinkling.
    for n, x in enumerate(range(5, 55, 4)):
        colour = (RED, GOLD, GREEN, BLUE)[n % 4]
        c.put(x, 5, "●" if (n + tick // 2) % 3 else "○", colour)
        c.put(x + 1, 5, "‿‿‿" if x < 52 else "", WOOD)
    # Cake stand shelf and a tray of treats.
    c.put(4, 12, "▔" * 52, CREAM, WOOD_DARK)
    c.put(4, 13, " " * 52, bg=WOOD_DARK)
    treats = ("(::)", "(@@)", "<**>", "{%%}", "(&&)", "<++>", "(oo)")
    for n, treat in enumerate(treats):
        c.put(7 + n * 7, 13, treat, (BISCUIT, PINK, SUGAR)[n % 3])
    # Sill and the snowy pavement.
    c.put(2, 15, "▀" * 56, WOOD, NIGHT)
    for x in range(WIDTH):
        c.put(x, 16, "▁" if x % 7 in (2, 3) else "▂", SNOW)
    c.put(0, 17, " " * WIDTH, bg=SNOW)


def pose(number, tick):
    """Return (move, hop) for a dancer. Neighbours are one beat apart."""
    move = (tick // 2 + number) % 4
    return move, move % 2


def draw_dancers(c, tick):
    for number, ((name, colour, moves), x) in enumerate(zip(COOKIES, SPOTS)):
        move, hop = pose(number, tick)
        top = FLOOR - 4 - hop
        for row, line in enumerate(moves[move]):
            c.put(x, top + row, line, colour, clear=False)
        if hop:  # a little shadow shows the cookie is in the air
            c.put(x + 2, FLOOR, "·····", WOOD)
        c.put(x, 12, name.center(9).rstrip(), colour, clear=False)
    # Music notes float up between the dancers.
    for i, x in enumerate((5, 17, 30, 43, 54)):
        rise = (tick // 2 + i * 2) % 4
        c.put(x, 9 - rise, "♪♫"[i % 2], (PINK, GOLD, BLUE)[i % 3])


def render(tick=0):
    c = Canvas()
    draw_outside(c, tick)
    draw_shop(c, tick)
    draw_dancers(c, tick)
    c.put(8, 17, "Fresh cookies, fresh moves!  Ctrl+C to leave", WOOD_DARK)
    return c


def animate(out=sys.stdout):
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        tick = 0
        while True:
            size = shutil.get_terminal_size((WIDTH, HEIGHT))
            frame = render(tick).ansi(size.columns, size.lines)
            out.write("\x1b[H" + frame.replace("\n", "\x1b[K\n") + "\x1b[J")
            out.flush()
            time.sleep(1 / FPS)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    if "--once" in (sys.argv[1:] if argv is None else argv):
        print(render(6).ansi())
    else:
        animate()


if __name__ == "__main__":
    main()
