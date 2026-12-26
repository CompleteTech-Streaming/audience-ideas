"""A husky pulls a sled of presents past pine trees. Ctrl+C to stop."""
import math
import random
import shutil
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2  # each character cell holds two pixels: ▀

COLOURS = {
    "K": (25, 28, 40),     # nose, eye
    "G": (92, 102, 128),   # husky coat
    "D": (58, 66, 92),     # husky shade
    "W": (246, 248, 255),  # husky white
    "B": (80, 190, 255),   # blue eye
    "R": (214, 58, 68),    # harness, ribbon
    "T": (255, 120, 130),  # tongue
    "O": (176, 112, 62),   # sled wood
    "N": (116, 70, 42),    # dark wood
    "E": (50, 160, 100),   # green parcel
    "Y": (255, 207, 90),   # gold
    "P": (138, 104, 220),  # purple parcel
}

HUSKY = [
    ".............D...D..",
    "............DGD.DGD.",
    "............DTGGGTD.",
    "..WWW.......GGGGGGG.",
    ".WW.WW.....GGWWGGWG.",
    ".WG........GGWKBGWWW",
    ".GGG.......GWWWWWWWK",
    "..GGDDDDDDRRGWWWWWW.",
    "...GGGGGGGGRRWWWTT..",
    "...GGGGGGGGGRRWW....",
    "...GWWWWGGWWWRRW....",
    "....WWWWWWWWWWW.....",
]

# Four steps of the run: each pair of rows sits under the body.
LEGS = [
    ["...GG.GG...GG.GG....", "..GG...GG.GG...GG...", ".WW....WWWW....WW..."],
    ["....GGGG....GGGG....", "....GG.GG...GG.GG...", "...WW...WW.WW...WW.."],
    [".....GG......GG.....", ".....GGG.....GGG....", ".....WWW.....WWW...."],
    ["....GGGG....GGGG....", "...GG..GG..GG..GG...", "..WW...WWWWW...WW..."],
]

SLED = [
    "......YY..........",
    ".....Y..Y....R....",
    "...EEEYEEE..RRR...",
    "...EEEYEEEPPPYPPP.",
    "N..YYYYYYYPPPYPPP.",
    "N..EEEYEEEYYYYYYY.",
    "NOOOOOOOOOOOOOOOOO",
    ".NNNNNNNNNNNNNNNN.",
    "...N.........N....",
    "...N.........N...O",
    "OOOOOOOOOOOOOOOOO.",
]

SLED_X, SLED_Y = 4, 22
HUSKY_X, HUSKY_Y = 35, 18
OUTLINE = (20, 22, 40)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def put(img, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        img[y][x] = colour


def stamp(img, sprite, left, top, outline=True):
    """Draw a sprite with a dark outline, so it stands out from the trees."""
    solid = {(left + dx, top + dy) for dy, row in enumerate(sprite)
             for dx, key in enumerate(row) if key != "."}
    for x, y in solid if outline else ():
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if (nx, ny) not in solid:
                put(img, nx, ny, OUTLINE)
    for dy, row in enumerate(sprite):
        for dx, key in enumerate(row):
            if key != ".":
                put(img, left + dx, top + dy, COLOURS[key])


def sky(img):
    for y in range(HEIGHT):
        base = mix((10, 14, 44), (70, 82, 138), min(1, y / 24))
        img[y] = [base] * WIDTH


def aurora(img, frame):
    for x in range(WIDTH):
        middle = 6 + 2.5 * math.sin(x / 9 + frame / 30) + math.sin(x / 4)
        for y in range(14):
            glow = max(0, 1 - abs(y - middle) / 3.5)
            if glow:
                tint = mix((60, 230, 160), (150, 110, 230), x / WIDTH)
                put(img, x, y, mix(img[y][x], tint, glow * 0.4))


def moon_and_stars(img, frame):
    rng = random.Random(7)
    for i in range(34):
        x, y = rng.randrange(WIDTH), rng.randrange(17)
        bright = (255, 255, 230) if (frame // 5 + i) % 7 else (150, 160, 200)
        put(img, x, y, bright)
    for y in range(12):
        for x in range(42, 58):
            d = math.hypot(x - 50, y - 5)
            if d <= 3.6:
                crater = (x, y) in {(49, 4), (51, 6), (52, 6), (48, 7)}
                put(img, x, y, (222, 214, 180) if crater else (255, 244, 204))
            elif d <= 6:
                put(img, x, y, mix(img[y][x], (255, 244, 204), (6 - d) / 8))


def hills(img, frame):
    for x in range(WIDTH):
        wx = x + frame // 6
        top = round(22 + 2.5 * math.sin(wx / 11) + 1.5 * math.sin(wx / 5))
        for y in range(top, HEIGHT):
            put(img, x, y, mix((150, 165, 210), (120, 136, 190), (y - top) / 8))


def pine(img, cx, base, height, green, snow):
    """A tiered pine with its trunk ending on row `base`."""
    top = base - height
    for i in range(height - 1):
        half = (i % 4 + 1) // 2 + i // 4 + (i > 0)
        for dx in range(-half, half + 1):
            colour = mix(green, (0, 0, 0), 0.25) if dx > 0 else green
            if i == 0 or (i % 4 == 3 and dx <= 1 - half) or (i == 1 and dx <= 0):
                colour = snow
            put(img, cx + dx, top + i, colour)
    put(img, cx, base - 1, (90, 58, 46))
    put(img, cx, base, (90, 58, 46))


def forest(img, frame, spacing, speed, base, sizes, green, snow, seed):
    offset = int(frame * speed)
    for slot in range(offset // spacing - 1, (offset + WIDTH) // spacing + 2):
        rng = random.Random(seed * 1000 + slot)
        cx = slot * spacing - offset + rng.randrange(spacing // 2)
        pine(img, cx, base + rng.randrange(2), rng.choice(sizes), green, snow)


def ground(img, frame):
    for y in range(29, HEIGHT):
        colour = mix((236, 242, 255), (176, 192, 232), (y - 29) / 7)
        img[y] = [colour] * WIDTH
    for x in range(WIDTH):
        wx = x + frame * 2
        if wx % 17 < 4:
            put(img, x, 34, (160, 176, 220))
        if wx % 23 < 2:
            put(img, x, 35, (140, 156, 204))
    # sled track behind the runners
    for x in range(SLED_X):
        put(img, x, SLED_Y + len(SLED) - 1, (150, 168, 216))


def team(img, frame):
    bounce = 1 if frame % 4 == 2 else 0
    stamp(img, SLED, SLED_X, SLED_Y, outline=False)
    husky_top = HUSKY_Y - bounce
    # tow line from the front of the sled to the harness
    start, end = (SLED_X + 18, SLED_Y + 6), (HUSKY_X + 11, husky_top + 8)
    steps = end[0] - start[0]
    for i in range(steps + 1):
        y = round(start[1] + (end[1] - start[1]) * i / steps)
        put(img, start[0] + i, y, (255, 96, 92))
    stamp(img, HUSKY + LEGS[frame % 4], HUSKY_X, husky_top)
    # snow kicked up by the paws and runners
    rng = random.Random(frame)
    for left, spread in ((HUSKY_X - 2, 6), (SLED_X - 4, 4)):
        for _ in range(5):
            put(img, left + rng.randrange(spread), 30 + rng.randrange(3), (255, 255, 255))


def snowfall(img, frame):
    rng = random.Random(3)
    for i in range(34):
        x0, y0 = rng.randrange(WIDTH), rng.randrange(HEIGHT)
        fall = 0.35 + (i % 3) * 0.15
        x = int(x0 - frame * (0.3 + (i % 3) * 0.2)) % WIDTH
        y = int(y0 + frame * fall) % HEIGHT
        put(img, x, y, mix(img[y][x], (255, 255, 255), 0.45 + (i % 3) * 0.2))


def scene(frame):
    """Return the picture for one frame as HEIGHT rows of WIDTH colours."""
    img = [[(0, 0, 0)] * WIDTH for _ in range(HEIGHT)]
    sky(img)
    aurora(img, frame)
    moon_and_stars(img, frame)
    hills(img, frame)
    forest(img, frame, 7, 0.25, 26, (7, 8, 9), (52, 88, 118), (168, 186, 224), 1)
    ground(img, frame)
    forest(img, frame, 23, 1, 29, (15, 18, 21), (26, 104, 82), (232, 240, 255), 2)
    team(img, frame)
    snowfall(img, frame)
    return img


def render(img):
    """Turn pixels into ANSI text, sending a colour code only when it changes."""
    lines = []
    for y in range(0, HEIGHT, 2):
        parts, last = [], None
        for top, bottom in zip(img[y], img[y + 1]):
            if (top, bottom) != last:
                parts.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (top + bottom))
                last = (top, bottom)
            parts.append("▀")
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out=sys.stdout, sleep=time.sleep):
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    try:
        frame = 0
        while True:
            size = shutil.get_terminal_size((WIDTH, ROWS))
            if size.columns < WIDTH or size.lines < ROWS:
                out.write("\x1b[H\x1b[2JMake the window 60x18")
            else:
                out.write("\x1b[H" + render(scene(frame)))
            out.flush()
            sleep(0.1)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(render(scene(12)))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
