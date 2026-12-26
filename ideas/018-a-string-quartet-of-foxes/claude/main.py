"""A string quartet of foxes in winter coats, playing in the snow."""
import random
import shutil
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
ORANGE, WHITE, DARK, WOOD, GOLD = 208, 255, 240, 130, 222
SNOW, DIM, PINK = 231, 67, 217
# name, coat colour, scarf colour, instrument size
PLAYERS = [
    ("violin I", 160, 222, "small"),
    ("violin II", 29, 210, "small"),
    ("viola", 62, 156, "middle"),
    ("cello", 96, 117, "big"),
]
FOX_WIDTH = 15

# Each row is a picture and a paint row of the same length.
# o orange, w white, d dark, c coat, s scarf, p pink
HEAD = [
    ("  /\\     /\\   ", "  oo     oo   "),
    (" /▴ \\___/ ▴\\  ", " op ooooo po  "),
    (" \\  ^   ^  /  ", " o  d   d  o  "),
    ("  >.  ▾  .<   ", "  oww d wwo   "),
    ("   '-.ᴗ.-'    ", "   wwwdwww    "),
]
BODY = [
    ("  ▟▓▓▓▓▓▓▓▙   ", "  sssssssss   "),
    (" ▟███████▓▓█▙  ", " ccccccccsscc  "),
    (" ████ • ██▓▓█  ", " cccccwcccssc  "),
    (" █████•███████ ", " cccccwccccccc "),
    (" ▀▀▀▀▀▀▀▀▀▀▀▀▀ ", " wwwwwwwwwwwww "),
    ("    ▟▙   ▟▙    ", "    dd   dd    "),
]


def blank():
    return [[(" ", None)] * WIDTH for _ in range(HEIGHT)]


def put(grid, x, y, char, colour):
    """Draw one character, ignoring anything off the picture."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (char, colour)


def stamp(grid, x, y, text, colour):
    """Draw text in one colour; spaces are see-through."""
    for i, char in enumerate(text):
        if char != " ":
            put(grid, x + i, y, char, colour)


def draw_fox(grid, x, y, player, frame, index):
    _, coat, scarf, size = player
    colours = {"o": ORANGE, "w": WHITE, "d": DARK, "c": coat,
               "s": scarf, "p": PINK}
    blink = (frame + index * 11) % 37 < 2
    for row, (art, paint) in enumerate(HEAD + BODY):
        if row == 2 and blink:
            art = art.replace("^", "-")
        first = len(art) - len(art.lstrip())
        for i, (char, key) in enumerate(zip(art, paint)):
            if first <= i < len(art.rstrip()):  # hide the snow behind
                put(grid, x + i, y + row, char, colours.get(key, coat))
    # The bow slides left and right; each player is a little out of step.
    stroke = (0, 1, 2, 3, 2, 1)[(frame // 2 + index * 2) % 6]
    if size == "big":
        for row, art in enumerate(("@", "▄█║█▄", "▐█║█▌", "▟██║██▙",
                                   "▜██╨██▛"), start=5):
            stamp(grid, x + 7 - len(art) // 2, y + row, art, WOOD)
        stamp(grid, x + 7, y + 10, "│", DARK)
        bow_y = y + 8
    else:
        body = "◖█◗█▶" if size == "small" else "◖██◗█▶"
        end = x + 7 + len(body)
        stamp(grid, x + 7, y + 5, body, WOOD)
        put(grid, end, y + 5, "●", ORANGE)  # the paw on the neck
        put(grid, end + 1, y + 5, "@", WOOD)
        bow_y = y + 6
    left = x + 1 + stroke
    stamp(grid, left, bow_y, "o" + "─" * 10 + "╼", GOLD)
    stamp(grid, left, bow_y, "●", ORANGE)  # the paw on the bow


def draw_snow(grid, frame):
    flakes = random.Random(18)
    for i in range(55):
        x, y = flakes.randrange(WIDTH), flakes.randrange(HEIGHT - 2)
        speed = flakes.choice((2, 3, 4))
        sway = (frame // 6 + i) % 2
        put(grid, (x + sway) % WIDTH, (y + frame // speed) % (HEIGHT - 2),
            "*" if speed == 2 else "·", SNOW if speed == 2 else DIM)


def draw_notes(grid, frame):
    for i in range(len(PLAYERS)):
        for k in range(2):
            age = (frame // 2 + i * 3 + k * 4) % 8
            x = i * FOX_WIDTH + 2 + k * 8 + (age // 2) % 2
            y = 4 - age // 2
            if y >= 1:
                stamp(grid, x, y, "♪♫"[k], (GOLD, 117, PINK, 156)[(i + k) % 4])


def render(frame):
    """Return the picture for one frame as a grid of (char, colour)."""
    grid = blank()
    draw_snow(grid, frame)
    draw_notes(grid, frame)
    title = " ~ The Fox Winter Quartet ~ "
    for i, char in enumerate(title):  # solid, so no snow between the words
        put(grid, (WIDTH - len(title)) // 2 + i, 0, char, GOLD)
    for index, player in enumerate(PLAYERS):
        x = index * FOX_WIDTH
        draw_fox(grid, x, 5 if index in (1, 2) else 4, player, frame, index)
    for x in range(WIDTH):  # the snowy ground
        put(grid, x, 16, "▁▂▃▂▁▁▂▁"[x % 8], SNOW)
    stamp(grid, 2, 1, "☾", GOLD)
    for index, (name, coat, scarf, _) in enumerate(PLAYERS):
        stamp(grid, index * FOX_WIDTH + (FOX_WIDTH - len(name)) // 2, 17,
              name, scarf)
    return grid


def to_text(grid):
    lines = []
    for row in grid:
        parts, current = [], None
        for char, colour in row:
            if char != " " and colour != current:
                parts.append(f"\x1b[38;5;{colour}m")
                current = colour
            parts.append(char)
        lines.append("".join(parts).rstrip() + RESET)
    return "\n".join(lines)


def animate(out):
    """Play until Ctrl+C, then give the terminal back as it was."""
    frame = 0
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            size = shutil.get_terminal_size((WIDTH, HEIGHT))
            if size.columns < WIDTH or size.lines < HEIGHT:
                screen = "Please make the\nwindow 60 x 18."
            else:
                screen = to_text(render(frame))
            out.write("\x1b[H\x1b[2J" + screen)
            out.flush()
            time.sleep(0.15)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--once" in args:
        print(to_text(render(8)))
    else:
        animate(sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
