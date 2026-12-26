"""A hedgehog on a snowboard, riding down a moonlit slope under falling snow."""
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
FPS = 12
PICTURE_TIME = 4.0              # the moment shown by --once
SCROLL_SPEED = 14.0             # world columns per second
HEDGEHOG_COL = 22               # left edge of the hedgehog on screen
PINE_SPACING = 19

HIDE, SHOW = "\x1b[?25l", "\x1b[?25h"
ALT_ON, ALT_OFF = "\x1b[?1049h", "\x1b[?1049l"
HOME = "\x1b[H"
RESET = "\x1b[0m"

SKY_TOP, SKY_BOTTOM = (10, 14, 44), (34, 46, 92)
STAR = (220, 226, 255)
MOUNTAIN = (58, 66, 116)
SNOW_TOP, SNOW_DEEP = (240, 246, 255), (190, 206, 236)
SPARKLE = (255, 255, 255)
PINE_LEAF, PINE_TRUNK = (38, 118, 78), (110, 72, 40)
SPINE, BELLY, PAW = (196, 132, 74), (240, 196, 136), (150, 92, 50)
SCARF = (232, 64, 72)
EYE, NOSE = (20, 16, 26), (255, 124, 152)
BOARD = (230, 56, 60)
FLAKE = (235, 240, 255)
TITLE = (255, 226, 130)

# Sprite characters: ^ spines, # belly, s scarf, • eye, n nose, w paw, ▬ board, space = see-through.
SPRITE_WIDTH = 16
SPRITE_FRAMES = (
    (
        "   ^^^^^^^^^^   ",
        " ^^^^^^^^^^^^^^ ",
        " ^^#########•n  ",
        "  ^^^^^^^^^sss  ",
        "   ww     ww    ",
        " ▬▬▬▬▬▬▬▬▬▬▬▬▬▬ ",
    ),
    (
        "   ^^^^^^^^^^   ",
        " ^^^^^^^^^^^^^^ ",
        " ^^#########•n  ",
        "  ^^^^^^^^^sss  ",
        "    ww   ww     ",
        " ▬▬▬▬▬▬▬▬▬▬▬▬▬▬ ",
    ),
)
SPRITE_KEYS = {
    "^": ("^", SPINE), "#": ("█", BELLY), "s": ("▀", SCARF), "•": ("•", EYE),
    "n": ("●", NOSE), "w": ("▀", PAW), "▬": ("▬", BOARD),
}
SPRITE_TOP_TO_BOARD = 5         # the board is the last sprite row


def noise(*values):
    """A repeatable pseudo-random number from 0 up to 1."""
    seed = 2166136261
    for value in values:
        seed = ((seed ^ int(value)) * 16777619) & 0xFFFFFFFF
        seed ^= seed >> 15
        seed = (seed * 2246822519) & 0xFFFFFFFF
        seed ^= seed >> 13
    return seed / 2 ** 32


def mix(a, b, f):
    return tuple(round(x + (y - x) * f) for x, y in zip(a, b))


def surface(wx):
    """Screen row where the snow starts, for world column wx."""
    return 12 + round(1.6 * math.sin(wx * 0.13) + 0.7 * math.sin(wx * 0.31 + 1.0))


def mountain_top(wx):
    """Screen row of the far mountain peaks, for a slower-moving world column."""
    return 5 + round(2.0 * math.sin(wx * 0.05) + 1.2 * math.sin(wx * 0.13 + 2.0))


class Canvas:
    """A WIDTH x HEIGHT grid of cells; each cell has a character, a text colour and a background."""

    def __init__(self):
        self.cells = [[[" ", None, None] for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def inside(self, x, y):
        return 0 <= x < WIDTH and 0 <= y < HEIGHT

    def paint(self, x, y, bg):
        if self.inside(x, y):
            self.cells[y][x][2] = bg

    def put(self, x, y, char, fg=None):
        """Set the character and text colour; the background stays as it was."""
        if self.inside(x, y):
            self.cells[y][x][0] = char
            self.cells[y][x][1] = fg


def sgr(fg, bg):
    fg_part = "38;2;%d;%d;%d" % fg if fg else "39"
    bg_part = "48;2;%d;%d;%d" % bg if bg else "49"
    return "\x1b[%s;%sm" % (fg_part, bg_part)


def to_text(canvas):
    """The picture as coloured text: HEIGHT lines of WIDTH cells, no trailing newline."""
    lines = []
    for row in canvas.cells:
        parts, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                parts.append(sgr(fg, bg))
                last = (fg, bg)
            parts.append(char)
        parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def draw_sky(c):
    for y in range(HEIGHT):
        for x in range(WIDTH):
            c.paint(x, y, mix(SKY_TOP, SKY_BOTTOM, y / (HEIGHT - 1)))


def draw_stars(c, t):
    for i in range(16):
        x, y = int(noise(i, 3) * WIDTH), int(noise(i, 4) * 6)
        twinkle = noise(i, int(t * 3)) > 0.2
        c.put(x, y, "✦" if i % 4 == 0 and twinkle else "·", STAR)


def draw_mountains(c, scroll):
    for x in range(WIDTH):
        top = mountain_top(x + scroll * 0.35)
        for y in range(max(0, top), HEIGHT):
            c.paint(x, y, MOUNTAIN)


def draw_snow(c, scroll):
    for x in range(WIDTH):
        top = surface(x + scroll)
        for y in range(max(0, top), HEIGHT):
            c.paint(x, y, SNOW_TOP if y == top else SNOW_DEEP)
            if y > top and noise(x + int(scroll), y) > 0.97:
                c.put(x, y, "·", SPARKLE)


def draw_pine(c, x, base, height):
    """A pine standing on the snow: a trunk at the base, leaves going up."""
    c.put(x, base - 1, "█", PINE_TRUNK)
    for k in range(height):
        y = base - 2 - k
        half = (height - k) // 2
        for dx in range(-half, half + 1):
            c.put(x + dx, y, "▲", PINE_LEAF)


def draw_pines(c, scroll):
    first = math.floor((scroll - 4) / PINE_SPACING)
    last = math.floor((scroll + WIDTH + 4) / PINE_SPACING)
    for i in range(first, last + 1):
        wx = i * PINE_SPACING + int(noise(i, 7) * 9)
        x = round(wx - scroll)
        height = 3 + int(noise(i, 8) * 3)
        draw_pine(c, x, surface(wx), height)


def draw_sprite(c, x, top, frame):
    for r, row in enumerate(frame):
        for dx, key in enumerate(row):
            if key in SPRITE_KEYS:
                char, colour = SPRITE_KEYS[key]
                c.put(x + dx, top + r, char, colour)


def draw_spray(c, x, board_row, t):
    """Snow kicked up behind the board."""
    for k in range(6):
        phase = (t * 5 + k * 0.37) % 1.0
        sx = x - 1 - int(phase * 7)
        sy = board_row - int(phase * 3)
        c.put(sx, sy, "·" if phase < 0.6 else "*", SPARKLE)


def draw_flakes(c, t):
    for i in range(26):
        speed = 2 + noise(i, 11) * 3
        y = int((noise(i, 12) * HEIGHT + t * speed) % HEIGHT)
        x = int((noise(i, 13) * WIDTH + math.sin(t * 0.8 + i) * 2) % WIDTH)
        c.put(x, y, "*" if noise(i, 14) < 0.5 else "·", FLAKE)


def draw_title(c):
    for dx, char in enumerate("Hedgehog Downhill"):
        c.put(2 + dx, 0, char, TITLE)


def render(t):
    """The whole picture at time t, in seconds."""
    c = Canvas()
    scroll = t * SCROLL_SPEED
    draw_sky(c)
    draw_stars(c, t)
    draw_mountains(c, scroll)
    draw_snow(c, scroll)
    draw_pines(c, scroll)

    frame = SPRITE_FRAMES[int(t * 6) % 2]
    centre_world = HEDGEHOG_COL + SPRITE_WIDTH // 2 + scroll
    top = surface(centre_world) - 1 - SPRITE_TOP_TO_BOARD
    if math.sin(t * 3) > 0.92:          # a quick hop now and then
        top -= 1
    board_row = top + SPRITE_TOP_TO_BOARD
    draw_flakes(c, t)
    draw_spray(c, HEDGEHOG_COL, board_row, t)
    draw_sprite(c, HEDGEHOG_COL, top, frame)
    draw_title(c)
    return c


def animate():
    start = time.monotonic()
    out = sys.stdout
    out.write(ALT_ON + HIDE)
    try:
        while True:
            t = time.monotonic() - start
            out.write(HOME + to_text(render(t)))
            out.flush()
            time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW + ALT_OFF)
        out.flush()
    return 0


def main(argv):
    if "--once" in argv:
        sys.stdout.write(to_text(render(PICTURE_TIME)) + "\n")
        return 0
    return animate()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
