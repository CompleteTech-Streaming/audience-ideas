"""Cookies dancing in a bakery window. Ctrl+C to leave; --once for one picture."""
import sys
import time

WIDTH, HEIGHT = 60, 18
FPS, BEAT = 10, 4  # frames per second, frames per dance step
GLASS = (2, 58, 5, 15)  # left, right, top, bottom in cells (right/bottom excluded)

# 256-colour palette
SKY, SNOW, BRICK, MORTAR, WOOD, WOOD_DARK = 17, 255, 131, 95, 137, 94
WALL, WALL_STRIPE, RED, CREAM, GOLD = 52, 88, 160, 230, 220
INK = {"g": 172, "G": 130, "y": 221, "Y": 214, "w": 231, "k": 16,
       "p": 210, "r": 196, "c": 94, "m": 205, "M": 169, "e": 34}

# Each character is one pixel (half a text row); "." shows what is behind.
GINGER_UP = (
    "w..ggggg..w",
    "gg.gkgkg.gg",
    ".g.pgggp.g.",
    ".gggwwwggg.",
    "..gggggggg.",
    "...ggrgg...",
    "...ggggg...",
    "...ggegg...",
    "..ggg.ggg..",
    "..gg...gg..",
    ".ww.....ww.",
)
GINGER_OUT = (
    "...ggggg...",
    "...gkgkg...",
    "...pgggp...",
    "....www....",
    "wggggggggw.",
    "wgggrggggw.",
    "...ggggg...",
    "...ggegg...",
    "..ggg.ggg..",
    "..gg...gg..",
    ".ww.....ww.",
)
STAR = (
    ".....y.....",
    "....yyy....",
    "....ywy....",
    "yyyyyyyyyyy",
    ".yykyyykyy.",
    "..pyyyyyp..",
    "..yywwwyy..",
    "..yyyyyyy..",
    ".yyy...yyy.",
    ".yY.....Yy.",
)
CHIP = (
    "...YYYYY...",
    ".YYcYYYYYY.",
    ".YYYYYYcYY.",
    "YYkYYYYYkYY",
    "YpYYkkkYYpY",
    "YYYYYrYYYYY",
    ".YcYYYYYcY.",
    "...YYYYY...",
    "...G...G...",
    "..GG...GG..",
)
HEART = (
    ".mmm...mmm.",
    "mwwmm.mmmmm",
    "mwmmmmmmmmm",
    "mmkmmmmmkmm",
    "mpmmkkkmmpm",
    ".mmmmmmmmm.",
    "..mmmmmmm..",
    "...mmmmm...",
    ".....m.....",
    "....M.M....",
    "...MM.MM...",
)
COOKIES = (GINGER_UP, STAR, CHIP, HEART)
HOMES = (4, 18, 31, 45)  # left edge of each cookie


def pose(index, frame):
    """Return (sprite, x, y in pixels, lean) for one cookie at one frame."""
    step = frame // BEAT + index  # neighbours dance out of step
    sprite = COOKIES[index]
    if sprite is GINGER_UP and step % 2:
        sprite = GINGER_OUT
    hop = (0, 2, 3, 2)[frame % BEAT] if step % 2 == 0 else 0
    lean = (0, 1, 0, -1)[step % 4]
    feet = 27  # pixel row just above the shelf
    return sprite, HOMES[index], feet - len(sprite) + 1 - hop, lean


def stamp(pixels, sprite, left, top, lean):
    """Paint a sprite; its top half leans sideways and mirrored legs kick."""
    for row, line in enumerate(sprite):
        shift = lean if row < len(sprite) // 2 else 0
        for col, key in enumerate(line):
            if key != ".":
                pixels[top + row][left + col + shift] = INK[key]


def scenery(frame):
    """Background pixels: WIDTH across, two for every text row."""
    pixels = [[SKY] * WIDTH for _ in range(HEIGHT * 2)]

    def box(x0, x1, y0, y1, colour):
        for y in range(y0, y1):
            pixels[y][x0:x1] = [colour] * (x1 - x0)

    for y in range(6, 34):  # bricks
        for x in range(WIDTH):
            seam = y % 3 == 2 or (x + (y // 3 % 2) * 4) % 8 == 0
            pixels[y][x] = MORTAR if seam else BRICK
    left, right, top, bottom = GLASS
    box(left - 1, right + 1, top * 2 - 1, bottom * 2 + 1, WOOD_DARK)
    for x in range(left, right):  # wallpaper
        for y in range(top * 2, bottom * 2):
            pixels[y][x] = WALL_STRIPE if x % 6 < 2 else WALL
    box(left, right, 28, 30, WOOD)  # shelf
    box(0, WIDTH, 31, 32, SNOW)  # snowy sill
    box(0, WIDTH, 34, 36, SNOW)  # pavement
    for x in range(1, WIDTH - 1):  # striped awning with round scallops
        stripe, at = divmod(x - 1, 4)
        for y in range(2, 9 if at in (1, 2) else 7):
            pixels[y][x] = CREAM if stripe % 2 else RED
    for x in range(left, right):  # a sagging wire of twinkling lights
        sag = (0, 0, 0, 1, 1, 1, 0, 0)[(x - left) % 8]
        pixels[10 + sag][x] = WOOD
        if (x - left) % 8 == 4:
            lit = ((x - left) // 8 + frame // 3) % 3
            pixels[12][x] = pixels[13][x] = (GOLD, 46, 51)[lit]
    return pixels


def scene(frame):
    """A HEIGHT x WIDTH grid of (character, foreground, background) cells."""
    pixels = scenery(frame)
    for index, home in enumerate(HOMES):
        sprite, x, y, lean = pose(index, frame)
        grounded = y + len(sprite) == 28
        for col in range(home + (1 if grounded else 3), home + (10 if grounded else 8)):
            pixels[28][col] = WOOD_DARK
        stamp(pixels, sprite, x, y, lean)
    cells = []
    for row in range(HEIGHT):
        line = []
        for up, down in zip(pixels[row * 2], pixels[row * 2 + 1]):
            line.append((" ", up, up) if up == down else ("▀", up, down))
        cells.append(line)

    def write(x, y, text, colour, back=None):
        for i, char in enumerate(text):
            behind = back if back is not None else cells[y][x + i][2]
            cells[y][x + i] = (char, colour, behind)

    for i in range(14):  # falling snow, only in the open sky
        x = (i * 13 + 3 + frame // 6 % 2) % WIDTH
        y = (i * 2 + frame // 3) % 3
        if cells[y][x][0] == " " and cells[y][x][2] == SKY:
            write(x, y, "*" if i % 3 == 0 else "·", SNOW)
    sign = "  ✦  THE COOKIE BAKERY  ✦  "
    write((WIDTH - len(sign)) // 2, 0, sign, GOLD, WOOD_DARK)
    for i, x in enumerate((16, 30, 43)):  # music notes drifting upward
        phase = (frame // BEAT + i) % 3
        write(x + phase % 2, 9 - phase, "♪♫♪"[i], (GOLD, 123, 218)[i])
    for x, name in zip(HOMES, ("ginger", "star", "choc chip", "sweetheart")):
        label = f" {name} "
        write(x + (11 - len(label)) // 2, 14, label, WOOD_DARK, CREAM)
    note = " fresh cookies · dancing all day "
    write((WIDTH - len(note)) // 2, 16, note, CREAM, WOOD_DARK)
    return cells


def render(frame):
    """The scene as HEIGHT lines of ANSI text."""
    lines = []
    for row in scene(frame):
        out, last = [], None
        for char, fore, back in row:
            if (fore, back) != last:
                out.append(f"\x1b[38;5;{fore};48;5;{back}m")
                last = fore, back
            out.append(char)
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            out.write("\x1b[H" + render(frame))  # no final newline: no scroll
            out.flush()
            time.sleep(1 / FPS)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(render(1))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
