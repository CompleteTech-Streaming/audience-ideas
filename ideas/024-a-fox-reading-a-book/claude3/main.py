#!/usr/bin/env python3
"""A fox reading a book by a frozen waterfall, drawn in half-block pixels.

Every terminal cell holds two pixels (upper half block), so the 60 x 18
screen is a 60 x 36 picture. Run with --once for a single still.
"""
import math
import os
import random
import signal
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2
FPS = 8

PALETTE = {
    "K": (34, 24, 38),     # eyes and nose
    "O": (232, 116, 44),   # fox orange
    "o": (184, 78, 36),    # fox shade
    "W": (250, 244, 232),  # fox white
    "D": (86, 44, 40),     # paws and ear tips
    "R": (176, 38, 60),    # book cover
    "P": (255, 236, 190),  # page
    "L": (170, 136, 110),  # printed lines
    "G": (38, 132, 108),   # scarf
    "g": (24, 94, 82),     # scarf shade
}

# Front view: the fox sits, chin down, with an open book in its paws.
FOX = (
    "..D..........D..",
    "..DD........DD..",
    "..ODo......oDO..",
    "..OWOo....oOWO..",
    "..OWOOOOOOOOWO..",
    "..OOOOOOOOOOOO..",
    ".OOOOOOOOOOOOOO.",
    ".OOOKKOOOOKKOOO.",
    "WWOOOOOOOOOOOOWW",
    ".WWWWWOOOOWWWWW.",
    "..WWWWWKKWWWWW..",
    "....WWWWWWWW....",
    "...GGGGGGGGGG...",
    "...ogGGGGGGggGG.",
    "RPPPPPPRRPPPPPPR",
    "RPLLLLPRRPLLLLPR",
    "DDPPPPPRRPPPPPDD",
    "DDLLLPPRRPPLLLDD",
    "RPPPPPPRRPPPPPPR",
    "RRRRRRRRRRRRRRRR",
    "..oOODD..DDOOo..",
)

TAIL = (
    "......WW.",
    ".....WWWW",
    ".....WWWW",
    ".....OWWO",
    "....OOOOO",
    "...OOOOOo",
    ".OOOOOOo.",
    "OOOOOoo..",
    "OOooo....",
)

FOX_X, FOX_Y = 8, 12


def mix(a, b, t):
    """Blend colour a towards colour b by t (clamped to 0..1)."""
    t = max(0.0, min(1.0, t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def put(px, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        px[y][x] = colour


def sprite(px, art, left, top):
    for dy, line in enumerate(art):
        for dx, key in enumerate(line):
            if key != ".":
                put(px, left + dx, top + dy, PALETTE[key])


def sky(px, t):
    for y in range(HEIGHT):
        colour = mix((12, 16, 46), (56, 66, 118), y / 26)
        px[y] = [colour] * WIDTH
    rng = random.Random(7)
    for i in range(26):
        x, y = rng.randrange(0, 34), rng.randrange(0, 15)
        glow = 0.45 + 0.4 * math.sin(t * 2 + i * 1.7)
        put(px, x, y, mix(px[y][x], (255, 250, 220), glow))
    # Crescent moon with a soft halo.
    for y in range(0, 13):
        for x in range(0, 14):
            d = math.hypot(x - 6, y - 5)
            if d <= 3.3 and math.hypot(x - 7.8, y - 4) > 2.9:
                px[y][x] = (255, 240, 184)
            elif d < 7:
                px[y][x] = mix(px[y][x], (150, 150, 180), (7 - d) / 14)


def cliffs(px):
    rng = random.Random(11)
    for x in range(30, WIDTH):
        edge = x - 30
        top = max(2, 15 - edge * 2) + rng.randrange(0, 2)
        for y in range(top, 29):
            shade = rng.choice(((44, 46, 74), (52, 54, 84), (38, 40, 66)))
            if (y + x // 5 * 3) % 7 == 0:
                shade = (70, 74, 108)
            put(px, x, y, shade)
        put(px, x, top, (226, 236, 255))
        if rng.random() < 0.6:
            put(px, x, top + 1, (170, 188, 228))


def waterfall(px, t):
    """The frozen fall: fixed streaks of ice, icicles and travelling glints."""
    rng = random.Random(3)
    left, right = 37, 53
    for x in range(left, right + 1):
        tone = rng.choice(((112, 168, 216), (146, 200, 236),
                           (188, 228, 248), (92, 142, 200)))
        lip = 3 + (1 if x in (left, right) else 0)
        foot = 28 - rng.randrange(0, 2)
        for y in range(lip, foot):
            # The sides bulge, pinch in and spread out again at the foot.
            spread = round(1.4 * math.sin(y / 3.2)) + max(0, y - 23)
            if not left + 2 - spread <= x <= right - 2 + spread:
                continue
            colour = tone
            if y in (12, 13) or y in (20, 21):  # ledges where it froze
                colour = mix(tone, (236, 248, 255), 0.55 if y % 2 == 0 else 0.2)
            if (x * 5 + y) % 13 == 0:
                colour = (232, 248, 255)
            put(px, x, y, colour)
        put(px, x, lip, (244, 250, 255))
        put(px, x, lip - 1, (244, 250, 255) if x % 5 else (188, 228, 248))
        for i in range(1, (2, 4, 1, 3, 1)[x % 5]):  # fringe under the lip
            put(px, x, lip + i, mix((244, 250, 255), tone, i / 5))
    for x, start, length in ((38, 14, 4), (41, 14, 2), (44, 14, 5), (48, 14, 3),
                             (51, 14, 4), (39, 22, 3), (46, 22, 4),
                             (50, 22, 2), (33, 16, 4), (56, 8, 5), (58, 8, 3)):
        for i in range(length):
            colour = mix((240, 252, 255), (130, 184, 232), i / length)
            put(px, x, start + i, colour)
        if start < 22 and left <= x <= right:
            put(px, x + 1, start, (66, 110, 170))
    for i in range(5):
        x = left + 1 + (i * 7) % (right - left - 1)
        y = 4 + int(t * 5 + i * 9) % 34
        if y < 27:
            put(px, x, y, (255, 255, 255))
            put(px, x, y - 1, (214, 242, 255))


def ground(px, t):
    for x in range(WIDTH):
        # Frozen pool under the fall.
        for y in range(27, HEIGHT):
            d = math.hypot((x - 45) / 17, (y - 30) / 4)
            if d < 1:
                colour = mix((168, 214, 240), (84, 128, 188), (y - 27) / 7)
                if y in (29, 32) and (x + y) % 9 < 4:
                    colour = (214, 240, 255)
                put(px, x, y, colour)
                continue
            bank = 29 + round(1.3 * math.sin(x / 6)) if x < 30 else 31
            if y >= bank:
                colour = mix((236, 242, 255), (150, 168, 214), (y - bank) / 9)
                put(px, x, y, colour)
    glint = int(t * 6) % 40
    if glint < 24:
        put(px, 33 + glint, 30, (255, 255, 255))


def pine(px, x, base, height):
    for i in range(height):
        half = (i % 4 + i // 3) // 2
        y = base - height + i
        for dx in range(-half, half + 1):
            put(px, x + dx, y, (24, 70, 76))
        put(px, x - half, y, (196, 214, 240))
    put(px, x, base, (70, 46, 48))


def fox(px, t):
    wag = 1 if (t % 4) > 3.4 else 0
    sprite(px, TAIL, FOX_X + 14, FOX_Y + 12 - wag)
    sprite(px, FOX, FOX_X, FOX_Y)
    for dx in (5, 11):  # light in the eyes
        put(px, FOX_X + dx - (dx == 11), FOX_Y + 7, (255, 255, 255))
    if (t % 5) > 4.7:  # blink
        for dx in (4, 5, 10, 11):
            put(px, FOX_X + dx, FOX_Y + 7, PALETTE["o"])
    turning = t % 7
    if turning > 6:  # a page lifts and crosses the spine
        x = FOX_X + 13 - int((turning - 6) * 11)
        for y in range(FOX_Y + 13, FOX_Y + 18):
            put(px, x, y, (255, 252, 236))


def snow(px, t):
    rng = random.Random(5)
    for i in range(34):
        x0, y0 = rng.randrange(WIDTH), rng.randrange(HEIGHT)
        speed = 1.5 + rng.random() * 2.5
        x = int(x0 + 1.5 * math.sin(t + i)) % WIDTH
        y = int(y0 + t * speed) % HEIGHT
        # Keep the fox's face and book clear.
        if not (FOX_X <= x < FOX_X + 16 and FOX_Y <= y < FOX_Y + 21):
            px[y][x] = mix(px[y][x], (255, 255, 255), 0.45 + rng.random() * 0.5)


def frame(t):
    """Return the picture at time t as HEIGHT rows of WIDTH RGB tuples."""
    px = [[(0, 0, 0)] * WIDTH for _ in range(HEIGHT)]
    sky(px, t)
    cliffs(px)
    waterfall(px, t)
    ground(px, t)
    pine(px, 2, 30, 13)
    pine(px, 57, 33, 11)
    for x in range(FOX_X - 1, FOX_X + 22):  # the fox's shadow
        put(px, x, FOX_Y + 21, (150, 166, 210))
    fox(px, t)
    snow(px, t)
    return px


def render(px, columns=WIDTH, rows=ROWS):
    """Turn pixels into at most `rows` lines of ANSI half blocks."""
    lines = []
    for r in range(max(0, min(rows, ROWS))):
        out, last = [], None
        for x in range(max(0, min(columns, WIDTH))):
            pair = (px[2 * r][x], px[2 * r + 1][x])
            if pair != last:
                out.append("\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm"
                           % (pair[0] + pair[1]))
                last = pair
            out.append("\u2580")
        lines.append("".join(out) + "\x1b[0m")
    return lines


def terminal_size():
    try:
        return os.get_terminal_size(sys.stdout.fileno())
    except (OSError, ValueError):
        return os.terminal_size((WIDTH, ROWS))


def stop(signum, stack):
    raise KeyboardInterrupt


def animate():
    signal.signal(signal.SIGTERM, stop)
    start = time.monotonic()
    try:
        # Alternate screen, hidden cursor, no line wrapping.
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        size = None
        while True:
            now = terminal_size()
            if now != size:
                size = now
                sys.stdout.write("\x1b[0m\x1b[2J")
            px = frame(time.monotonic() - start)
            sys.stdout.write("\x1b[H" + "\r\n".join(
                render(px, size.columns, size.lines)))
            sys.stdout.flush()
            time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    sys.stdout.reconfigure(encoding="utf-8")
    if "--once" in argv:
        print("\n".join(render(frame(1.0))))
    else:
        animate()


if __name__ == "__main__":
    main()
