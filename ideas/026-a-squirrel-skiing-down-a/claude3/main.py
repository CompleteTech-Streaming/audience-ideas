"""A squirrel skiing down a snowy rooftop, drawn with half-block pixels."""
import sys
import time

WIDTH, HEIGHT = 60, 36          # pixels; two pixel rows make one text row
ROOF_END = 43                   # last column of the roof
SLOPE = 0.36
GROUND = 32
SLIDE, JUMP, REST = 48, 18, 18  # frames in each part of a run
CYCLE = SLIDE + JUMP + REST
START_X, LAND_X = 8, 51
ONCE_FRAME = 33

# 256-colour palette
COLOURS = {
    "F": 172, "D": 130, "L": 223, "K": 16, "R": 196, "r": 124,
    "S": 220, "W": 255, "w": 153,
}

# Facing right: big fluffy tail on the left, scarf, pole and ears.
SQUIRREL = (
    "..LLL.........",
    ".LFFFF...D..D.",
    "LFFDDF...FFFF.",
    "LFD......FFKFL",
    "LFD......FFFFK",
    "LFFD..rRRRRR..",
    ".LFFD.RFFFLr..",
    "..LFFFFFFLLSS.",
    "...DDFFFFLL.S.",
    ".....DD..DD..S",
)


def roof_y(x):
    """Height (pixel row) of the snow surface at column x."""
    return 14 + round(x * SLOPE)


def position(frame):
    """Where the squirrel is: (centre x, ski row, tilt, part of the run)."""
    f = frame % CYCLE
    if f < SLIDE:
        p = f / SLIDE
        x = START_X + (ROOF_END - START_X) * (0.35 * p + 0.65 * p * p)
        return x, roof_y(x) - 1, SLOPE, "slide"
    if f < SLIDE + JUMP:
        p = (f - SLIDE) / JUMP
        x = ROOF_END + (LAND_X - ROOF_END) * p
        start, end = roof_y(ROOF_END) - 1, GROUND - 1
        y = start + (end - start) * p - 11 * 4 * p * (1 - p)
        return x, round(y), SLOPE * (1 - p) - 0.25 * 4 * p * (1 - p), "jump"
    return LAND_X, GROUND - 1, 0.0, "rest"


def put(pix, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pix[y][x] = colour


def rect(pix, x0, y0, x1, y1, colour):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(pix, x, y, colour)


def background(frame):
    sky = (17, 17, 17, 18, 18, 19, 25)
    pix = [[sky[y * len(sky) // HEIGHT]] * WIDTH for y in range(HEIGHT)]

    for i, (x, y) in enumerate(((3, 3), (14, 6), (22, 2), (31, 8), (38, 3),
                                (57, 13), (27, 13), (45, 11), (9, 1))):
        put(pix, x, y, 231 if (frame // 6 + i) % 4 else 103)

    for y in range(1, 11):                      # crescent moon
        for x in range(45, 56):
            if (x - 50) ** 2 + (y - 5) ** 2 <= 20:
                if (x - 47.5) ** 2 + (y - 4) ** 2 > 14:
                    put(pix, x, y, 229)

    # chimney and its drifting smoke
    top = roof_y(9) - 8
    rect(pix, 7, top, 11, roof_y(9) + 2, 95)
    for x, y in ((7, top + 3), (10, top + 3), (8, top + 6), (11, top + 6)):
        put(pix, x, y, 138)
    rect(pix, 6, top - 1, 12, top, 255)
    for i in range(4):
        age = (frame // 3 + i * 3) % 12
        x, y = 8 + age, top - 2 - age // 2
        rect(pix, x, y, x + 1 + age // 6, y, 60 if age > 6 else 103)

    # house: wall, snowy roof, icicles
    for x in range(ROOF_END + 1):
        y = roof_y(x)
        rect(pix, x, y + 5, x, HEIGHT - 1, 94 if x % 6 else 58)
        rect(pix, x, y, x, y + 1, 255)
        put(pix, x, y + 2, 153)
        rect(pix, x, y + 3, x, y + 4, 124 if (x // 3) % 2 else 160)
        if x % 7 == 3:
            rect(pix, x, y + 5, x, y + 5 + x % 2, 159)
    for x0, y0 in ((5, 26), (17, 29)):          # lit windows
        rect(pix, x0 - 1, y0 - 1, x0 + 6, y0 + 6, 52)
        rect(pix, x0, y0, x0 + 5, y0 + 5, 221)
        rect(pix, x0 + 3, y0, x0 + 3, y0 + 5, 52)
        rect(pix, x0, y0 + 2, x0 + 5, y0 + 2, 52)

    # pine tree and snow on the ground
    for row in range(14):
        half = row % 5 + row // 5
        rect(pix, 56 - half, 18 + row, 56 + half, 18 + row, 22 if row % 5 else 29)
    put(pix, 56, 17, 220)
    for x in range(ROOF_END + 1, WIDTH):
        lift = 1 if 47 <= x <= 55 else 0
        lift += 1 if 49 <= x <= 53 else 0
        rect(pix, x, GROUND - lift, x, HEIGHT - 1, 254)
        put(pix, x, GROUND - lift, 255)
        put(pix, x, HEIGHT - 1, 153)
    return pix


def draw_squirrel(pix, x, ski_y, tilt):
    cx, half = round(x), len(SQUIRREL[0]) // 2
    for dx in range(-half, half):
        lean = round(dx * tilt)
        for row, line in enumerate(SQUIRREL):
            key = line[dx + half]
            if key != ".":
                put(pix, cx + dx, ski_y - len(SQUIRREL) + row + lean, COLOURS[key])
    for dx in range(-half, half + 1):           # the ski
        put(pix, cx + dx, ski_y + round(dx * tilt), 46)
    put(pix, cx + half + 1, ski_y + round(half * tilt) - 1, 46)


def scene(frame):
    """The whole picture for one frame as rows of colour numbers."""
    pix = background(frame)
    x, ski_y, tilt, part = position(frame)

    if part == "slide" and frame % CYCLE > 6:   # snow spray behind the ski
        for i in range(26):
            back = (i * 5 + frame * 2) % 13
            sx = round(x) - 8 - back
            put(pix, sx, roof_y(sx) - 1 - (i * 7 + frame) % (2 + back // 2),
                255 if i % 3 else 153)

    draw_squirrel(pix, x, ski_y, tilt)

    if part == "rest":                          # a soft landing: poof!
        age = frame % CYCLE - SLIDE - JUMP
        if age < 10:
            for dx, dy in ((-9, -1), (-7, -4), (-5, -1), (7, -2), (8, -5), (5, 0)):
                put(pix, LAND_X + dx + (age // 3) * (1 if dx > 0 else -1),
                    GROUND - 1 + dy + age // 4, 255)

    for i in range(28):                         # falling snow
        sx = (i * 37 + (frame // 5 + i) % 3) % WIDTH
        sy = (i * 23 + frame // (2 + i % 2)) % HEIGHT
        if pix[sy][sx] in (17, 18, 19, 25):
            pix[sy][sx] = 252 if i % 3 else 146
    return pix


def render(frame):
    """18 text lines of 60 characters, coloured with ANSI codes."""
    pix = scene(frame)
    lines = []
    for y in range(0, HEIGHT, 2):
        out, last = [], None
        for pair in zip(pix[y], pix[y + 1]):
            if pair != last:
                out.append("\x1b[38;5;%d;48;5;%dm" % pair)
                last = pair
            out.append("▀")
        lines.append("".join(out) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            out.write("\x1b[H" + render(frame))
            out.flush()
            frame += 1
            time.sleep(0.07)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(render(ONCE_FRAME))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
