"""A drummer rabbit leading a parade of toys through a snowy night."""
import sys
import time

WIDTH, HEIGHT = 60, 18
GROUND = 15  # the row the street starts on; everyone's feet rest just above it
TOWN = 5  # top row of the far-off rooftops
ONCE_TICK = 6  # a drum beat with the rabbit's feet on the ground

# 256-colour codes, picked by one letter in each sprite's colour mask.
INK = {
    "w": 255, "p": 218, "k": 117, "r": 203, "y": 221, "g": 114,
    "b": 75, "o": 215, "n": 137, "s": 250, "d": 240, "v": 141,
}


def sprite(*pairs):
    """Turn (art, mask) pairs into a tuple of rows."""
    return tuple(pairs)


RABBIT = sprite(
    (r"  () ()     ", "  ww ww     "),
    (r"  \\ //     ", "  pp pp     "),
    (r" ( o.o )    ", " w kpk w    "),
    (r"  _> <_     ", "  wwwww     "),
    (r" /|###|\    ", " wwrrrww    "),
    (r"  |###|     ", "  rrrrr     "),
)

ROBOT = sprite(
    ("   o   ", "   r   "),
    (" [o o] ", " sksks "),
    (" _|=|_ ", " bbybb "),
    ("||:::||", "sbyyybs"),
    (" |___| ", " bbbbb "),
)

DUCK = sprite(
    ("    __  ", "    yy  "),
    ("  <(o )~", "  oyky s"),
    ("\\__) )  ", "yyyy y  "),
    (" \\___/  ", " yyyyy  "),
)

TRAIN = sprite(
    ("  _      ___", "  s      rrr"),
    (" |_|_____|[]|", " sgsggggg yyr"),
    (" |_________|>", " gggggggggrro"),
)

SOLDIER = sprite(
    ("  _  ", "  r  "),
    (" |#| ", " ddd "),
    (" (\") ", " ppp "),
    ("/[+]\\", "rryrr"),
    (" [_] ", " bbb "),
)


def with_colors(rows):
    """Pad every art row and its mask to one common width."""
    wide = max(len(art) for art, _ in rows)
    return tuple((art.ljust(wide), mask.ljust(wide)[:wide]) for art, mask in rows)


# Left to right: the toys follow, the rabbit leads (everyone marches right).
# Each entry is (name, column, rows, feet for step one, feet for step two, colour).
PARADE = (
    ("soldier", 1, with_colors(SOLDIER), " / | ", " | \\ ", "d"),
    ("train", 8, with_colors(TRAIN), "  (+) (+)", "  (x) (x)", "s"),
    ("duck", 23, with_colors(DUCK), "  ^  ^  ", "   ^  ^ ", "o"),
    ("robot", 33, with_colors(ROBOT), " _/ |_ ", " _| \\_ ", "s"),
    ("rabbit", 42, with_colors(RABBIT), "  (_) \\_)", "  (_/ (_)", "w"),
)


def put(canvas, x, y, text, color, mask=None):
    """Draw text, skipping spaces and anything off the canvas."""
    for i, char in enumerate(text):
        if char != " " and 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
            code = mask[i] if mask and mask[i] != " " else color
            canvas[y][x + i] = (char, code)


def draw_sky(canvas, tick):
    for i in range(22):
        x, y = (i * 37 + 5) % WIDTH, 2 + (i * 5) % 6
        put(canvas, x, y, "+" if (tick // 3 + i) % 7 == 0 else "·", "d")
    put(canvas, 4, 2, "▄██▄", "y")
    put(canvas, 3, 3, "███", "y")
    put(canvas, 4, 4, "▀██▀", "y")


def draw_town(canvas, tick):
    """Rooftops that slide slowly left, so the parade seems to travel."""
    houses = (
        ("  /\\   ", " /  \\  ", " |[]|  ", "_|__|__"),
        (" _____ ", " |. .| ", " |[ ]| ", "_|___|_"),
        ("   *   ", "  /_\\  ", "  /_\\  ", "___|___"),
    )
    shift = tick // 4
    for x in range(-(shift % 10), WIDTH, 10):
        index = (x + shift) // 10
        for row, line in enumerate(houses[index % len(houses)]):
            for i, char in enumerate(line):
                lit = char in "[]*."
                put(canvas, x + i, TOWN + row, char, "y" if lit else "d")


def draw_bunting(canvas, tick):
    put(canvas, 0, 0, "─" * WIDTH, "d")
    for i, x in enumerate(range(2, WIDTH, 5)):
        put(canvas, x, 0, "┬", "d")
        put(canvas, x, 1, "▼", "rygbv"[(i + tick // 4) % 5])


def draw_snow(canvas, tick):
    for i in range(26):
        y = 2 + (i * 7 + tick // 2) % (GROUND - 2)
        x = (i * 23 + (tick // 6 + i) % 3) % WIDTH
        if canvas[y][x][0] == " ":
            canvas[y][x] = ("*" if i % 4 == 0 else "·", "w")


def draw_parade(canvas, tick):
    beat = tick // 3
    for place, (name, x, rows, step_one, step_two, foot_color) in enumerate(PARADE):
        # A hop travels back along the line, one marcher per beat.
        hop = 1 if (beat + place) % 4 == 0 else 0
        top = GROUND - 1 - len(rows) - hop
        # Clear a gap around each marcher so the houses don't show through.
        for dy, (art, _) in enumerate(rows):
            left = len(art) - len(art.lstrip())
            for col in range(x + left, x + len(art.rstrip())):
                if 0 <= col < WIDTH:
                    canvas[top + dy][col] = (" ", "d")
        for dy, (art, mask) in enumerate(rows):
            put(canvas, x, top + dy, art, "w", mask)
        put(canvas, x, top + len(rows), step_one if beat % 2 else step_two, foot_color)


def draw_drum(canvas, tick):
    """The rabbit's drum, its two sticks and the music floating off it."""
    beat = tick // 3
    hop = 1 if (beat + len(PARADE) - 1) % 4 == 0 else 0
    y = GROUND - 4 - hop
    left_down = beat % 2 == 0
    put(canvas, 51, y - 1, "o" if left_down else "  o", "w")
    put(canvas, 51, y, " \\" if left_down else " |", "n")
    if not left_down:
        put(canvas, 54, y - 2, "o", "w")
        put(canvas, 53, y - 1, "/", "n")
    put(canvas, 51, y + 1, "(=====)", "y")
    put(canvas, 51, y + 2, "|\\/\\/\\|", "r")
    put(canvas, 51, y + 3, "(=====)", "y")
    for i in range(3):
        rise = (tick // 2 + i * 2) % 6
        put(canvas, 52 + i * 3 - rise % 2, 8 - rise, "♪♫♪"[i], "kpg"[i])
    if left_down:
        put(canvas, 55, y - 2, "BOOM", "y")


def draw_street(canvas, tick):
    put(canvas, 0, GROUND, "▔" * WIDTH, "w")
    for x in range(WIDTH):
        if (x + tick) % 6 == 0:
            put(canvas, x, GROUND + 1, "▂▂", "d")
    title = "~ rat-a-tat-tat! follow the drummer ~"
    put(canvas, (WIDTH - len(title)) // 2, HEIGHT - 1, title, "p")


def frame(tick):
    """Build one picture as HEIGHT rows of (character, colour letter) cells."""
    canvas = [[(" ", "d")] * WIDTH for _ in range(HEIGHT)]
    draw_sky(canvas, tick)
    draw_bunting(canvas, tick)
    draw_town(canvas, tick)
    draw_snow(canvas, tick)
    draw_parade(canvas, tick)
    draw_drum(canvas, tick)
    draw_street(canvas, tick)
    return canvas


def render(canvas):
    lines = []
    for row in canvas:
        parts, current = [], None
        for char, color in row:
            if char != " " and color != current:
                parts.append(f"\x1b[38;5;{INK[color]}m")
                current = color
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    tick = 0
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            out.write("\x1b[H" + render(frame(tick)))
            out.flush()
            tick += 1
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    try:
        if "--once" in argv:
            print(render(frame(ONCE_TICK)))
        else:
            animate(sys.stdout)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
