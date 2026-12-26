"""A lamplighter fox on a quiet snowy street.

Everything is drawn on a 60x36 pixel canvas; each terminal cell shows two
pixels with the upper half block, so the picture is 60 columns by 18 rows.
"""

import random
import sys
import time

W, H = 60, 36
LAMPS = (17, 31, 45, 56)          # x of each lantern
REACH = 17                        # lantern x minus fox x
START = -18                       # fox begins off screen
END = 62                          # fox leaves off screen
LIGHT = 14                        # frames spent at each lamp
CATCH = 6                         # frame of LIGHT at which the wick catches
REST = 50                         # quiet frames before the next evening
GROUND = 29

FOX = (
    "..........K...K.",
    "..........OK.KO.",
    ".........OOOOOO.",
    ".........OOKOOO.",
    ".........OOOOWWK",
    "..........WWWW..",
    ".WW......RRRR...",
    "WWOO....RRRROO..",
    "WOOOO..OOORWOOK.",
    ".OOOOOOOOOWWW...",
    "..OOOOOOOOWW....",
    "....OO.OO.OO....",
)
LEGS = (("....K..K..K.....",), ("...K....K..K....",))
COLOURS = {
    "O": (232, 122, 44), "K": (40, 24, 28), "W": (250, 240, 228),
    "R": (206, 44, 60),
}


def timeline():
    """One evening as a list of (fox_x, lamps_lit, lighting) frames."""
    frames, x, lit = [], START, 0
    for lamp in LAMPS:
        while x < lamp - REACH:
            x += 1
            frames.append((x, lit, False))
        for i in range(LIGHT):
            if i == CATCH:
                lit += 1
            frames.append((x, lit, True))
    while x < END:
        x += 1
        frames.append((x, lit, False))
    frames += [(x, lit, False)] * REST
    return frames


TIMELINE = timeline()


def mix(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def put(px, x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        px[y][x] = colour


def box(px, x, y, w, h, colour):
    for j in range(y, y + h):
        for i in range(x, x + w):
            put(px, i, j, colour)


def backdrop():
    """Sky, moon, houses and snowy ground: the parts that never move."""
    px = [[mix((10, 14, 38), (50, 52, 94), min(y / GROUND, 1))] * W
          for y in range(H)]
    rng = random.Random(29)
    for _ in range(14):
        put(px, rng.randrange(W), rng.randrange(12), (170, 176, 214))
    for y in range(1, 9):                       # crescent moon
        for x in range(2, 10):
            if (x - 5.5) ** 2 + (y - 4.5) ** 2 <= 12 and \
                    (x - 7.5) ** 2 + (y - 3.5) ** 2 > 9:
                put(px, x, y, (246, 236, 186))
    # houses: left, width, eaves height, wall colour
    for left, width, top, wall in (
            (0, 12, 19, (96, 52, 62)), (13, 13, 15, (48, 84, 100)),
            (27, 11, 20, (50, 62, 108)), (39, 12, 13, (78, 66, 112)),
            (52, 8, 18, (58, 92, 78))):
        box(px, left, top, width, GROUND - top, wall)
        rise = min(5, width // 2)
        for step in range(rise):                # snowy gable roof
            inset = round(step * (width / 2 - 1) / (rise - 1)) if step else -1
            box(px, left + inset, top - 1 - step, width - inset * 2, 1,
                (222, 232, 250))
        box(px, left, top, width, 1, tuple(v // 2 for v in wall))  # eaves
        box(px, left + width - 4, top - 5, 2, 3, (70, 44, 52))          # chimney
        box(px, left + width - 4, top - 6, 2, 1, (214, 224, 244))
        for wy in range(top + 2, GROUND - 3, 5):
            for wx in range(left + 2, left + width - 2, 5):
                warm = rng.random() < 0.45
                box(px, wx, wy, 2, 3,
                    (214, 158, 82) if warm else (20, 22, 44))
    for y in range(GROUND, H):
        box(px, 0, y, W, 1, mix((206, 218, 244), (140, 156, 200),
                                (y - GROUND) / (H - GROUND)))
    return px


BACKDROP = backdrop()


def glow(px, cx, cy, strength):
    for y in range(H):
        for x in range(W):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d < 11:
                px[y][x] = mix(px[y][x], (255, 188, 92),
                               strength * (1 - d / 11) ** 1.7)


def draw_lamps(px, lit, t):
    for n, x in enumerate(LAMPS):
        if n < lit:
            flicker = 0.62 + 0.05 * ((t // 3 + n * 2) % 3)
            glow(px, x, 15, flicker)
    for x in LAMPS[:lit]:                       # warm pool on the snow
        for y in range(GROUND + 1, H):
            for i in range(max(x - 7, 0), min(x + 8, W)):
                d = ((i - x) / 7) ** 2 + ((y - 32) / 3) ** 2
                if d < 1:
                    px[y][i] = mix(px[y][i], (255, 208, 130), 0.6 * (1 - d))
    for n, x in enumerate(LAMPS):
        iron = (14, 14, 26)
        box(px, x, 18, 1, 14, iron)             # post
        box(px, x - 1, 31, 3, 1, iron)          # foot
        box(px, x - 2, 12, 5, 1, iron)          # hat
        box(px, x - 1, 11, 3, 1, (224, 232, 250))
        box(px, x - 2, 13, 5, 5, iron)          # lantern frame
        glass = (255, 214, 110) if n < lit else (66, 76, 112)
        box(px, x - 1, 13, 3, 4, glass)
        if n < lit:
            box(px, x, 14, 1, 2, (255, 252, 224))


def draw_fox(px, fox_x, lit_now, lighting, t):
    top = 20
    legs = LEGS[0] if lighting else LEGS[(t // 2) % 2]
    for dy, row in enumerate(FOX + legs):
        for dx, c in enumerate(row):
            if c != ".":
                put(px, fox_x + dx, top + dy, COLOURS[c])
    # the lighting pole: from the paw up to a little flame
    tip_x, tip_y = (REACH - 2, 16) if lighting else (15, 19)
    paw_x, paw_y = 14, 28
    steps = paw_y - tip_y
    for i in range(steps + 1):
        x = fox_x + round(paw_x + (tip_x - paw_x) * i / steps)
        put(px, x, paw_y - i, (150, 96, 56))
    flame = (255, 236, 130) if (t // 2) % 2 else (255, 170, 60)
    put(px, fox_x + tip_x, tip_y - 1, flame)
    if lighting and lit_now:
        for dx, dy in ((-1, -2), (1, -2), (-2, 0)):
            put(px, fox_x + tip_x + dx, tip_y + dy, (255, 240, 180))


def pixels(t):
    """The canvas at frame t."""
    fox_x, lit, lighting = TIMELINE[t % len(TIMELINE)]
    px = [row[:] for row in BACKDROP]
    draw_lamps(px, lit, t)
    for x in range(1, min(fox_x + 3, W), 5):    # paw prints
        put(px, x, 33 + (x // 5) % 2, (112, 128, 174))
    for x in range(fox_x + 2, fox_x + 13):      # fox shadow
        if 0 <= x < W:
            px[32][x] = mix(px[32][x], (50, 60, 110), 0.45)
    draw_fox(px, fox_x, lit > 0, lighting, t)
    rng = random.Random(7)                      # falling snow
    for n in range(32):
        x0, y0 = rng.randrange(W), rng.randrange(H)
        speed = (0.25, 0.4, 0.6)[n % 3]
        y = int(y0 + t * speed) % H
        x = (x0 + (int(t * speed / 3) + n) % 3 - 1) % W
        px[y][x] = mix(px[y][x], (255, 255, 255), 0.4 + 0.25 * (n % 3))
    return px


def render(t):
    """Frame t as 18 lines of 60 coloured half blocks."""
    px = pixels(t)
    lines = []
    for y in range(0, H, 2):
        cells = []
        for top, low in zip(px[y], px[y + 1]):
            cells.append("\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm\u2580"
                         % (top + low))
        lines.append("".join(cells) + "\x1b[0m")
    return lines


def best_frame():
    """The moment the third lamp has just caught."""
    return next(i for i, (_, lit, on) in enumerate(TIMELINE)
                if on and lit == 3) + 2


def animate(out=sys.stdout, sleep=time.sleep, delay=0.1):
    """Run until Ctrl+C, then give the terminal back as it was."""
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        t = 0
        while True:
            out.write("\x1b[H" + "\n".join(render(t)))
            out.flush()
            sleep(delay)
            t += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(best_frame())))
    else:
        animate()


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        sys.exit(0)
