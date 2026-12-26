"""A fox reading a book by a frozen waterfall, drawn in half-block pixels."""
import math
import random
import sys
import time

W, ROWS = 60, 18
H = ROWS * 2  # each character cell holds two pixels, one above the other
LOOP = 120  # frames before the story starts again

PALETTE = {
    "o": (232, 112, 40), "d": (176, 70, 30), "w": (250, 244, 232),
    "k": (34, 24, 30), "c": (255, 222, 170), "r": (168, 38, 52),
    "p": (255, 240, 205), "i": (110, 90, 90), "s": (60, 120, 100),
    "g": (40, 90, 76),
}

# The fox faces right, towards the book in its paws.
FOX = [
    ".....k.......k..........",
    ".....ok.....ko..........",
    ".....owo...owo..........",
    ".....oooooooooo.........",
    ".....ooooooooooo........",
    ".....oookkooookkoo......",
    ".....wwooooooowwwwk.....",
    "......wwwwwwwwwww.......",
    ".......sssssss..........",
    "......oosssgoorr.....rr.",
    ".....ooowsgworpprr.rrppr",
    "....oooowwwworpiippripir",
    "....ooooowwwkkpppprpppkk",
    "...dooooowwookkiipripikk",
    "...ddooooowwodrppprppprr",
    "....ddddoooodddrrrrrrr..",
    ".....kkkk..kkkk.........",
]
TAIL = [
    "..ww........",
    ".wwww.......",
    ".wwooo......",
    "..ooooo.....",
    "..oooooo....",
    "...ooooooo..",
    "....dooooooo",
    ".....ddddooo",
    ".......ddddd",
]
FOX_X, FOX_Y = 10, 15
EYES = ((8, 5), (9, 5), (14, 5), (15, 5))
FALL_LEFT, FALL_RIGHT = 37, 54


def mix(a, b, t):
    """Blend colour a towards colour b by t, from 0 to 1."""
    t = max(0.0, min(1.0, t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def put(px, x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        px[y][x] = colour


def glow(px, x, y, colour, strength):
    if 0 <= x < W and 0 <= y < H:
        px[y][x] = mix(px[y][x], colour, strength)


def sky(px, frame):
    for y in range(H):
        px[y] = [mix((12, 16, 46), (60, 74, 128), y / 28)] * W
    rng = random.Random(7)
    for n in range(26):
        x, y = rng.randrange(36), rng.randrange(14)
        bright = 0.45 + 0.35 * math.sin(frame / 5 + n)
        glow(px, x, y, (255, 250, 220), bright)
    for y in range(1, 10):
        for x in range(1, 12):
            d = math.hypot(x - 6, y - 5)
            if d <= 3.2 and math.hypot(x - 7.6, y - 4) > 2.6:
                put(px, x, y, (255, 238, 180))
            elif d < 5:
                glow(px, x, y, (200, 200, 230), (5 - d) / 9)


def pine(px, x, top, height, colour):
    for i in range(height):
        half = (i % 4 + i // 3) // 2
        for dx in range(-half, half + 1):
            put(px, x + dx, top + i, colour)
        put(px, x - half, top + i, mix(colour, (200, 220, 245), 0.45))


def fall_edges(y):
    """Left and right side of the ice at height y: it spreads as it drops."""
    spread = round(4 * ((y - 7) / 23) ** 1.5) if y > 7 else 0
    return FALL_LEFT - spread, FALL_RIGHT + spread


def waterfall(px, frame):
    rng = random.Random(3)
    # dark rock that rises on both sides of the fall, capped with snow
    for x in range(30, W):
        if x < FALL_LEFT:
            edge = 4 + round((FALL_LEFT - 1 - x) * 1.7)
        else:
            edge = 4 if x > FALL_RIGHT else 8
        edge += rng.randrange(2)
        for y in range(edge, 31):
            shade = rng.random() * 0.25 + (0.45 if y % 7 == x // 4 % 3 else 0)
            put(px, x, y, mix((40, 38, 62), (100, 96, 128), shade))
        put(px, x, edge, (236, 244, 255))
        put(px, x, edge + 1, (184, 200, 232))
    # the fall itself: still, curving ribs of ice
    tones = [(96, 150, 208), (142, 200, 238), (214, 242, 253), (124, 178, 228)]
    for y in range(7, 31):
        left, right = fall_edges(y)
        for x in range(left, right + 1):
            across = (x - left) / (right - left)
            if y == 7 and (across < 0.1 or across > 0.9):
                continue
            colour = tones[int(across * 13) % 4]
            colour = mix(colour, (62, 100, 168), (y - 9) / 38)
            if (y + x * 5) % 13 == 0:
                colour = mix(colour, (255, 255, 255), 0.4)
            if y < 9:
                colour = (240, 249, 255)
            put(px, x, y, colour)
    # icicles hanging from two ledges
    for x in range(FALL_LEFT, FALL_RIGHT + 1, 2):
        for ledge, longest in ((10, 6), (19, 4)):
            length = 1 + rng.randrange(longest)
            for i in range(length):
                put(px, x, ledge + i, mix((240, 250, 255), (150, 200, 240),
                                          i / length))
        put(px, x, 18, (222, 236, 255))
    # glints that wander over the ice
    for n in range(6):
        step = (frame + n * 11) // 8
        spot = random.Random(step * 31 + n)
        x = spot.randrange(FALL_LEFT, FALL_RIGHT + 1)
        y = spot.randrange(11, 28)
        if (frame + n * 11) % 8 < 4:
            put(px, x, y, (255, 255, 255))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                glow(px, x + dx, y + dy, (255, 255, 255), 0.45)


def ground(px):
    for x in range(W):
        top = round(30 + 1.2 * math.sin(x / 7))
        if x >= FALL_LEFT - 4:
            top = 31
            put(px, x, 30, (178, 222, 246))  # frozen pool
        for y in range(top, H):
            put(px, x, y, mix((236, 243, 255), (150, 170, 214),
                              (y - top) / 7))
    for x in range(FALL_LEFT, W - 3, 5):
        put(px, x, 32, (150, 196, 236))
        put(px, x + 1, 32, (150, 196, 236))


def sprite(px, art, left, top):
    for dy, line in enumerate(art):
        for dx, key in enumerate(line):
            if key != ".":
                put(px, left + dx, top + dy, PALETTE[key])


def fox(px, frame):
    swish = 1 if frame % 40 >= 30 else 0
    sprite(px, TAIL, FOX_X - 7, FOX_Y + 7 - swish)
    sprite(px, FOX, FOX_X, FOX_Y)
    if frame % 30 in (20, 21):  # blink
        for x, y in EYES:
            put(px, FOX_X + x, FOX_Y + y, PALETTE["o"])
            put(px, FOX_X + x, FOX_Y + y + 1, PALETTE["d"])
    turning = frame % LOOP
    if 60 <= turning < 66:  # a page lifts and flips over
        lift = (3, 5, 6, 5, 3, 1)[turning - 60]
        lean = (3, 2, 1, -1, -2, -3)[turning - 60]
        for i in range(lift):
            x = FOX_X + 19 + round(lean * i / 3)
            put(px, x, FOX_Y + 13 - i, (255, 250, 228))
            put(px, x + 1, FOX_Y + 13 - i, (214, 196, 160))


def lantern(px, frame):
    flicker = 0.04 * math.sin(frame * 1.7) + 0.02 * math.sin(frame * 0.6)
    cx, cy = 41, 28
    for y in range(cy - 8, H):
        for x in range(cx - 11, cx + 12):
            d = math.hypot(x - cx, (y - cy) * 1.2)
            if d < 11:
                glow(px, x, y, (255, 176, 80), (1 - d / 11) * (0.5 + flicker))
    sprite(px, [".kkk.", "kcpck", "kcwck", "kcpck", "kkkkk"], cx - 2, cy - 1)
    put(px, cx, cy - 2, PALETTE["k"])


def snow(px, frame):
    rng = random.Random(11)
    for _ in range(45):
        x0, y0 = rng.randrange(W), rng.randrange(H)
        speed, phase = rng.choice((0.25, 0.4, 0.55)), rng.random() * 6
        y = int(y0 + frame * speed) % H
        x = round(x0 + 1.5 * math.sin(frame / 9 + phase)) % W
        glow(px, x, y, (255, 255, 255), 0.35 + speed)


def scene(frame):
    """Return the picture for one frame as H rows of W colours."""
    px = [[(0, 0, 0)] * W for _ in range(H)]
    sky(px, frame)
    pine(px, 3, 17, 15, (22, 46, 66))
    pine(px, 30, 15, 16, (26, 52, 74))
    waterfall(px, frame)
    pine(px, 58, 0, 5, (30, 66, 76))
    ground(px)
    fox(px, frame)
    lantern(px, frame)
    snow(px, frame)
    return px


def render(frame):
    """Turn a frame into 18 lines of coloured upper-half blocks."""
    px = scene(frame)
    lines = []
    for row in range(ROWS):
        out, last = [], None
        for top, bottom in zip(px[2 * row], px[2 * row + 1]):
            if (top, bottom) != last:
                out.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (top + bottom))
                last = (top, bottom)
            out.append("▀")
        lines.append("".join(out) + "\x1b[0m")
    return lines


def animate(out, delay=0.12, sleep=time.sleep):
    """Play until Ctrl+C, then give the terminal back as it was."""
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            # no newline after the last row, so 18 rows never scroll
            out.write("\x1b[H" + "\n".join(render(frame)))
            out.flush()
            frame += 1
            sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(8)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        pass
