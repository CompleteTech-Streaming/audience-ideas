"""A drummer rabbit leads a parade of toys down a snowy night street."""

import os
import signal
import sys
import time

WIDTH, HEIGHT = 60, 18
FLOOR = 15  # the row that feet and wheels stand on
FPS = 8

SKY = (17, 17, 17, 18, 18, 18, 19, 19, 54, 54, 60, 60, 60, 60, 60, 60)
SNOW, SNOW_SHADE = 255, 153

# Colour letters used by the sprite masks (256-colour numbers).
INK = {
    "w": 231, "p": 218, "k": 16, "r": 196, "g": 40, "y": 220, "b": 39,
    "o": 208, "n": 137, "s": 250, "d": 244, "f": 223, "m": 201,
}


def sprite(*pairs):
    """Turn (picture, colours) row pairs into a list of rows."""
    return list(pairs)


RABBIT = [
    sprite(
        ("  () ()        ", "  ww ww        "),
        ("  ││ ││    o   ", "  wp pw    y   "),
        (" ( •ᴥ• )  ╱    ", " w wkpkw w n   "),
        ("  ╲▓▓▓╲_╱      ", "  wrrrwwn      "),
        ("  (▓▓▓▓╔═══╗   ", "  wrrrryyyyy   "),
        ("   ▓▓▓ ║╳╳╳║   ", "   bbb rwwwr   "),
        ("  ▄▀ ▀▄╚═══╝   ", "  ww wwyyyyy   "),
    ),
    sprite(
        ("  () ()        ", "  ww ww        "),
        ("  ││ ││        ", "  wp pw        "),
        (" ( ^ᴥ^ )       ", " w wkpkw w     "),
        ("  ╲▓▓▓╲__      ", "  wrrrwww      "),
        ("  (▓▓▓▓╔═╲═╗   ", "  wrrrryyyny   "),
        ("   ▓▓▓ ║╳╳o║   ", "   bbb rwwyr   "),
        ("    ▌▐ ╚═══╝   ", "    ww yyyyy   "),
    ),
]

SOLDIER = [
    sprite(
        ("  ▄█▄  ", "  kyk  "),
        ("  ███ │", "  kkk s"),
        ("  •◡• │", "  kfk s"),
        (" ╱▓╳▓╲│", " rryrrs"),
        ("  ▓▓▓  ", "  rrr  "),
        ("  ╱ ╲  ", "  b b  "),
        (" ▀   ▀ ", " d   d "),
    ),
    sprite(
        ("  ▄█▄  ", "  kyk  "),
        ("  ███ │", "  kkk s"),
        ("  •◡• │", "  kfk s"),
        (" ╱▓╳▓╲│", " rryrrs"),
        ("  ▓▓▓  ", "  rrr  "),
        ("   ║   ", "   b   "),
        ("   █▄  ", "   dd  "),
    ),
]

ROBOT = [
    sprite(
        ("    ●    ", "    r    "),
        ("  ┌─┴─┐  ", "  sssss  "),
        ("  │◉ ◉│  ", "  sb bs  "),
        ("  └─┬─┘  ", "  sssss  "),
        ("8═╡▒▒▒╞═o", "yyddgdddy"),
        ("  ╘╤═╤╛  ", "  sssss  "),
        ("  ▟▘ ▝▙  ", "  dd dd  "),
    ),
    sprite(
        ("    ○    ", "    y    "),
        ("  ┌─┴─┐  ", "  sssss  "),
        ("  │◉ ◉│  ", "  sb bs  "),
        ("  └─┬─┘  ", "  sssss  "),
        ("∞═╡▒▒▒╞═o", "yydgddddy"),
        ("  ╘╤═╤╛  ", "  sssss  "),
        ("   ▐▖▐▖  ", "   dd dd "),
    ),
]

DUCK = [
    sprite(
        ("    __  ", "    yy  "),
        ("   (• )>", "   ykyyo"),
        ("\\__/ )  ", "yyyy y  "),
        (" \\___/  ", " yyyyy  "),
        (" (+)(+) ", " bbbbbb "),
    ),
    sprite(
        ("    __  ", "    yy  "),
        ("   (• )=", "   ykyyo"),
        ("\\__/ )  ", "yyyy y  "),
        (" \\___/  ", " yyyyy  "),
        (" (×)(×) ", " bbbbbb "),
    ),
]

TRAIN = [
    sprite(
        ("         ▄▄ ", "         kk "),
        (" ┌──┐ ┌─┐║║ ", " gggg rrrdd "),
        (" │▪▪│ │□└┴┴╮", " gyyg ryrrrr"),
        (" ╘══╛━╘════╡", " ggggdrrrrry"),
        ("  o o   O o ", "  s s   s s "),
    ),
    sprite(
        ("         ▄▄ ", "         kk "),
        (" ┌──┐ ┌─┐║║ ", " gggg rrrdd "),
        (" │▪▪│ │□└┴┴╮", " gyyg ryrrrr"),
        (" ╘══╛━╘════╡", " ggggdrrrrry"),
        ("  * *   * * ", "  s s   s s "),
    ),
]

# Back of the parade first; the rabbit is in front, on the right.
PARADE = [(TRAIN, 0), (DUCK, 13), (ROBOT, 22), (SOLDIER, 33), (RABBIT, 43)]


def blank():
    """A canvas of [character, foreground, background] cells."""
    canvas = []
    for y in range(HEIGHT):
        bg = SKY[y] if y < len(SKY) else SNOW
        canvas.append([[" ", 231, bg] for _ in range(WIDTH)])
    return canvas


def put(canvas, x, y, ch, fg, bg=None):
    """Draw one character, ignoring anything off the canvas."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x][0] = ch
        canvas[y][x][1] = fg
        if bg is not None:
            canvas[y][x][2] = bg


def text(canvas, x, y, words, fg, bg=None):
    for i, ch in enumerate(words):
        put(canvas, x + i, y, ch, fg, bg)


def draw_sky(canvas, t):
    for i in range(34):
        x, y = (i * 37 + 5) % WIDTH, (i * 11 + 1) % 7
        twinkle = (t // 3 + i) % 7 == 0
        put(canvas, x, y, "✦" if twinkle else "·", 229 if twinkle else 146)
    for dy, row in enumerate((" ▄██▄", "███▀ ", "███▄ ", " ▀██▀")):
        for dx, ch in enumerate(row):
            if ch != " ":
                put(canvas, 51 + dx, 1 + dy, ch, 230)


def draw_houses(canvas, t):
    """Distant roofs and windows that drift by more slowly than the ground."""
    heights = (7, 9, 6, 8, 7, 9, 6, 8)
    for x in range(WIDTH):
        world = x + t // 4
        block, col = divmod(world, 9)
        if col == 8:
            continue
        tall = heights[block % len(heights)]
        top = FLOOR + 1 - tall - 2
        for y in range(top, FLOOR + 1):
            put(canvas, x, y, " ", 231, 236)
        put(canvas, x, top, "▂", SNOW, SKY[top])
        for y in range(top + 1, 10, 2):  # windows stay above the parade
            if col in (2, 5):
                lit = (block * 3 + y + col) % 4 != 0
                put(canvas, x, y, "▪", 221 if lit else 240)


def draw_lights(canvas, t):
    """A string of fairy lights sagging across the top."""
    colours = (196, 220, 46, 45, 201)
    for x in range(WIDTH):
        sag = 1 if 3 <= x % 12 <= 8 else 0
        if x % 3 == 1:
            put(canvas, x, sag, "●", colours[(x // 3 + t // 3) % len(colours)])
        else:
            put(canvas, x, sag, "─", 65)


def draw_ground(canvas, t):
    for x in range(WIDTH):
        world = x + t
        put(canvas, x, 16, "▁" if world % 7 < 3 else " ", SNOW_SHADE, SNOW)
        put(canvas, x, 17, "∙" if world % 5 == 0 else " ", 110, SNOW)


def draw_sprite(canvas, rows, left, bottom):
    top = bottom - len(rows) + 1
    for dy, (picture, colours) in enumerate(rows):
        first = len(picture) - len(picture.lstrip())
        last = len(picture.rstrip())
        for dx in range(first, last):
            ch = picture[dx]
            colour = colours[dx] if dx < len(colours) else " "
            put(canvas, left + dx, top + dy, ch, INK.get(colour, 231))


def draw_parade(canvas, t):
    for index, (frames, left) in enumerate(PARADE):
        step = (t // 2 + index) % 2
        if frames is RABBIT:
            step = (t // 2) % 2
        draw_sprite(canvas, frames[step], left, FLOOR)


def draw_music(canvas, t):
    """Notes float up from the drum; a puff of steam leaves the train."""
    for i in range(3):
        age = (t + i * 5) % 15
        x = 54 + (i + age // 3) % 4
        y = 10 - age // 3
        put(canvas, x, y, "♪♫"[i % 2], (220, 213, 87)[i])
    for i in range(3):
        age = (t // 2 + i * 2) % 6
        put(canvas, 10 - age, 10 - (age + 1) // 2, "@Oo°··"[age], 252)


def draw_snow(canvas, t):
    for i in range(22):
        x = (i * 23 + 7 - t // 3 - (t // 4 + i) % 2) % WIDTH
        y = (i * 7 + t // 2) % (FLOOR + 1)
        if canvas[y][x][0] == " ":
            put(canvas, x, y, "*" if i % 5 == 0 else "·", 255)


def render(t):
    """Return the canvas for animation step t."""
    canvas = blank()
    draw_sky(canvas, t)
    draw_houses(canvas, t)
    draw_lights(canvas, t)
    draw_ground(canvas, t)
    draw_snow(canvas, t)
    draw_parade(canvas, t)
    draw_music(canvas, t)
    beat = ("rat", "rat-a", "rat-a-tat", "BOOM!")[(t // 4) % 4]
    text(canvas, 44, 16, beat.center(11).rstrip(), 124)
    text(canvas, 2, 17, "~ the Toy Parade ~", 25)
    return canvas


def to_ansi(canvas):
    """Turn a canvas into one coloured string per row."""
    lines = []
    for row in canvas:
        parts, last = [], None
        for ch, fg, bg in row:
            if (fg, bg) != last:
                parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            parts.append(ch)
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def too_small():
    """True only when we can tell the terminal cannot hold the picture."""
    try:
        size = os.get_terminal_size(sys.stdout.fileno())
    except (OSError, ValueError):
        return False
    return size.columns < WIDTH or size.lines < HEIGHT


def animate(out):
    """March until Ctrl+C, then put the terminal back as it was."""
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    try:
        t = 0
        while True:
            if too_small():
                out.write(f"\x1b[0m\x1b[2J\x1b[HNeed {WIDTH}x{HEIGHT}. Ctrl+C quits.")
            else:
                rows = to_ansi(render(t))
                out.write("".join(f"\x1b[{y + 1};1H{row}" for y, row in enumerate(rows)))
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
    sys.stdout.reconfigure(encoding="utf-8")
    if "--once" in argv:
        print("\n".join(to_ansi(render(8))))
        return 0
    signal.signal(signal.SIGINT, signal.default_int_handler)
    animate(sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
