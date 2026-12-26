"""A hedgehog rides a red sled down a moonlit, snowy hill."""

import math
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2        # each text row stacks two pixels using the ▀ block
HOME_TICK = 40           # the frame that --once prints
FRAME_SECONDS = 1 / 12
SPRITE_X = 12            # left edge of the hedgehog and sled
HOG_CX = 22              # the column the sled rests on

HOME, RESET = "\x1b[H", "\x1b[0m"

# Colour numbers from the 256-colour palette.
SKY = (17, 17, 17, 18, 18, 18, 18, 19, 19, 19, 19, 25, 25, 25, 26, 26,
       61, 61, 61, 67, 67, 67)
MOON = (49, 6)
STARS = ((3, 2), (11, 6), (19, 1), (27, 4), (35, 0), (41, 9), (55, 3),
         (8, 12), (31, 11), (53, 13), (44, 2), (24, 7), (58, 10), (16, 15))
TREES = ((0, 7), (17, 9), (34, 6), (51, 10), (68, 8))   # (world x, height)
TREE_LOOP = 85

INK = {
    "q": 94,    # dark brown spikes
    "p": 130,   # brown body
    "f": 223,   # cream face
    "k": 232,   # eye and nose
    "n": 210,   # pink nose
    "R": 160,   # red sled
    "r": 88,    # dark red sled
    "S": 250,   # steel runners
    "w": 255,   # snow on the sled
}

# One pixel per character, "." is see-through.
SPRITE = (
    "...q..q..q..q.......",
    "..qpq.qpq.qpq.......",
    ".qpqpqpqpqpqpqq.....",
    ".qppqpppqpppqpfkf...",
    "qppppppppppppkffffn.",
    "qpppppppppppffffffff",
    ".ppppppppppppfffff..",
    "..pppppppppppp......",
    "wRRRRRRRRRRRRRRRRRRw",
    ".rrrrrrrrrrrrrrrrrr.",
    "SSSSSSSSSSSSSSSSSSSS",
)


def near_y(x, tick):
    """Height of the snowy slope above column x. It bumps as it runs."""
    return int(round(13 + 0.28 * x + 1.3 * math.sin(0.4 * (x + tick))))


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pixels[y][x] = colour


def stamp(pixels, sprite, left, top):
    """Paint a sprite, skipping dots and anything off the canvas."""
    for dy, line in enumerate(sprite):
        for dx, key in enumerate(line):
            if key != ".":
                put(pixels, left + dx, top + dy, INK[key])


def pine(pixels, x, base, height):
    """A small pine, its snow on the top bough and the left edges."""
    for i in range(height):
        top_row = base - height + i
        half = (i + 1) // 2
        for dx in range(-half, half + 1):
            if i == 0:
                colour = 255
            elif dx == -half:
                colour = 255
            else:
                colour = 22 if i % 3 else 28
            put(pixels, x + dx, top_row, colour)


def scene(tick=0):
    """Return the picture at one moment as rows of colour numbers."""
    pixels = [[SKY[y * len(SKY) // HEIGHT]] * WIDTH for y in range(HEIGHT)]

    # Stars twinkle, then a moon with a few craters.
    for i, (x, y) in enumerate(STARS):
        put(pixels, x, y, 231 if (tick + i) % 5 else 153)
    mx, my = MOON
    for y in range(my - 4, my + 5):
        for x in range(mx - 4, mx + 5):
            if (x - mx) ** 2 + (y - my) ** 2 <= 16:
                put(pixels, x, y, 230)
    for x, y in ((mx - 2, my - 1), (mx + 1, my + 2), (mx - 1, my + 2)):
        put(pixels, x, y, 187)

    # Far, dark hills with a little snow on top.
    for x in range(WIDTH):
        far = int(round(19 + 2.5 * math.sin(0.17 * x + 0.6)
                        + 1.5 * math.sin(0.41 * x)))
        for y in range(far, HEIGHT):
            pixels[y][x] = 60
        put(pixels, x, far, 189)

    # The near snowy slope.
    for x in range(WIDTH):
        top = near_y(x, tick)
        for y in range(top, HEIGHT):
            if y == top:
                pixels[y][x] = 231
            elif y < top + 3:
                pixels[y][x] = 255
            else:
                pixels[y][x] = 189
            if y > top + 2 and (x * 31 + y * 17 + tick // 3) % 97 == 0:
                pixels[y][x] = 231

    # Pines glide past on the slope, nearest ones drawn last.
    for world_x, height in TREES:
        x = (world_x - tick) % TREE_LOOP - 12
        pine(pixels, x, near_y(x, tick), height)

    # The hedgehog sits on the sled, which rests on the slope.
    hog_top = near_y(HOG_CX, tick) - len(SPRITE)
    stamp(pixels, SPRITE, SPRITE_X, hog_top)

    # Snow puffs kicked up behind the runners.
    for k in range(4):
        x = SPRITE_X - 2 - (tick + 3 * k) % 9
        put(pixels, x, near_y(x, tick) - 1 - k % 2, 255)
    return pixels


def render(pixels):
    """Turn pixels into rows of half blocks, one text row per two pixels."""
    lines = []
    for row in range(ROWS):
        top, bottom = pixels[row * 2], pixels[row * 2 + 1]
        parts, fg, bg = [], None, None
        for x in range(WIDTH):
            if top[x] != fg:
                fg = top[x]
                parts.append(f"\x1b[38;5;{fg}m")
            if bottom[x] != bg:
                bg = bottom[x]
                parts.append(f"\x1b[48;5;{bg}m")
            parts.append("▀")
        parts.append(RESET)
        lines.append("".join(parts))
    return lines


def animate(out=sys.stdout, sleep=time.sleep, frames=None):
    """Run until Ctrl+C, then put the terminal back as it was."""
    out.write("\x1b[?1049h\x1b[?25l\x1b[?7l")
    try:
        tick = 0
        while frames is None or tick < frames:
            out.write(HOME + "\n".join(render(scene(tick))))
            out.flush()
            sleep(FRAME_SECONDS)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--once" in argv:
        sys.stdout.write("\n".join(render(scene(HOME_TICK))) + "\n")
        sys.stdout.flush()
    else:
        animate(sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
