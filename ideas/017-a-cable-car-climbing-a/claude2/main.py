"""A cable car climbing a mountain at dusk, drawn with half blocks."""
import math
import random
import sys
import time

W, ROWS = 60, 18
H = ROWS * 2                       # each character holds two square pixels
CYCLE = 24.0                       # seconds for one ride up or down
ONCE_AT = CYCLE * 0.64              # a moment with both cabins in clear view
BOTTOM, TOP = (6, 26), (46, 10)     # ends of the cable

SKY = [(24, 22, 66), (72, 44, 112), (164, 72, 128), (240, 118, 100), (255, 186, 108)]
NIGHT = [(8, 10, 34), (22, 24, 64), (52, 40, 98), (112, 58, 112), (190, 96, 104)]
CABIN = [
    "...k...",
    "...k...",
    "rrrrrrr",
    "rywyyyr",
    "rywyyyr",
    "rrrrrrr",
    ".ddddd.",
]
RED = {"k": (20, 16, 32), "r": (226, 54, 70), "d": (130, 28, 52)}
TEAL = {"k": (20, 16, 32), "r": (40, 172, 164), "d": (20, 96, 108)}


def mix(a, b, f):
    return tuple(round(x + (y - x) * f) for x, y in zip(a, b))


def gradient(stops, f):
    f = min(max(f, 0.0), 1.0) * (len(stops) - 1)
    i = min(int(f), len(stops) - 2)
    return mix(stops[i], stops[i + 1], f - i)


def ride(t):
    """How far up the first cabin is, from 0 to 1, resting at each station."""
    u = (t / CYCLE) % 2.0
    leg = u if u <= 1.0 else 2.0 - u
    f = min(max((leg - 0.08) / 0.84, 0.0), 1.0)
    return f * f * (3 - 2 * f)


def cable_y(x):
    """Height of the cable above column x, with a gentle sag."""
    f = (x - BOTTOM[0]) / (TOP[0] - BOTTOM[0])
    return BOTTOM[1] + (TOP[1] - BOTTOM[1]) * f + 2.0 * math.sin(math.pi * min(max(f, 0), 1))


def cabin_positions(t):
    """Grip points of both cabins. They share a rope: one up, one down."""
    spots = []
    for f in (ride(t), 1.0 - ride(t)):
        x = round(BOTTOM[0] + (TOP[0] - BOTTOM[0]) * f)
        spots.append((x, round(cable_y(x))))
    return spots


def ridge(x, peaks):
    """Top edge of a mountain range made of straight slopes."""
    return min(py + abs(x - px) * slope for px, py, slope in peaks)


def put(pix, x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        pix[y][x] = colour


def rect(pix, x, y, w, h, colour):
    for j in range(y, y + h):
        for i in range(x, x + w):
            put(pix, i, j, colour)


def scene(t):
    """Return H rows of W colours."""
    dark = 0.5 - 0.5 * math.cos(t * math.pi / 45.0)
    stops = [mix(a, b, dark) for a, b in zip(SKY, NIGHT)]
    pix = [[gradient(stops, y / 29)] * W for y in range(H)]

    rng = random.Random(17)
    for n in range(46):
        x, y = rng.randrange(W), rng.randrange(17)
        glow = (0.35 + 0.65 * dark) * (1 - y / 20) * (0.75 + 0.25 * math.sin(t * 2 + n))
        put(pix, x, y, mix(pix[y][x], (255, 250, 225), max(glow, 0)))

    for y in range(1, 8):                                   # crescent moon
        for x in range(6, 14):
            if (x - 9.5) ** 2 + (y - 4) ** 2 <= 9 and (x - 11.3) ** 2 + (y - 3) ** 2 > 7:
                put(pix, x, y, (255, 238, 184))

    far = [(3, 19, 0.6), (20, 16, 0.7), (58, 15, 0.8)]
    near = [(55, 4, 1.0), (44, 14, 0.8), (31, 20, 0.9)]
    for x in range(W):
        top = round(ridge(x, far))
        for y in range(top, H):
            put(pix, x, y, mix((108, 72, 132), (54, 44, 96), (y - top) / 14))
        top = round(ridge(x, near))
        lit = x < 55                                        # sunset side
        for y in range(top, H):
            snow = y - top < 2 + (x * 7 % 5) // 2 + max(12 - top, 0) // 2 and y < 19
            if snow:
                colour = (255, 208, 196) if lit else (150, 152, 204)
            else:
                colour = mix((82, 52, 98) if lit else (48, 36, 78), (30, 30, 60), (y - top) / 18)
            put(pix, x, y, colour)
        hill = round(31 + 1.5 * math.sin(x / 7.0))          # snowy valley
        for y in range(hill, H):
            put(pix, x, y, mix((150, 150, 206), (78, 82, 142), (y - hill) / 5))

    for x, base, size in [(14, 33, 5), (18, 34, 4), (26, 32, 6), (30, 34, 4),
                          (55, 33, 6), (59, 35, 5), (0, 35, 5)]:
        for j in range(size):
            half = (j + 1) // 2
            rect(pix, x - half, base - size + j, 2 * half + 1, 1, (18, 48, 62))

    for x, y in [(36, 31), (43, 32)]:                       # village
        rect(pix, x, y, 5, 3, (64, 38, 60))
        rect(pix, x + 1, y - 1, 3, 1, (236, 232, 250))
        rect(pix, x, y, 5, 1, (236, 232, 250))
        put(pix, x + 1, y + 1, (255, 204, 92))
        put(pix, x + 3, y + 1, (255, 204, 92))

    rect(pix, 25, round(cable_y(25)), 1, 33 - round(cable_y(25)), (24, 20, 40))   # pylon
    rect(pix, 23, round(cable_y(25)), 5, 1, (24, 20, 40))
    for x in range(BOTTOM[0], TOP[0] + 1):
        put(pix, x, round(cable_y(x)), (22, 16, 34))

    for (sx, sy), roof in ((BOTTOM, (1, 27)), (TOP, (43, 11))):   # stations
        x, y = roof
        width = 11 if sx == BOTTOM[0] else 10
        rect(pix, x, y + 1, width, 5, (96, 56, 62))
        rect(pix, x, y, width, 1, (240, 236, 252))
        for i in range(x + 2, x + width - 1, 3):
            rect(pix, i, y + 2, 1, 2, (255, 196, 84))

    for (x, y), paint in zip(cabin_positions(t), (RED, TEAL)):
        for j in range(y, y + 10):                          # lamp light
            for i in range(x - 7, x + 8):
                near_lamp = 1 - math.hypot(i - x, j - y - 4) / 7
                if 0 <= i < W and 0 <= j < H and near_lamp > 0:
                    pix[j][i] = mix(pix[j][i], (255, 190, 90), 0.4 * near_lamp)
        for j, line in enumerate(CABIN):
            for i, key in enumerate(line):
                if key == "y":
                    put(pix, x - 3 + i, y + j, (255, 214, 104))
                elif key == "w":
                    put(pix, x - 3 + i, y + j, (255, 246, 200))
                elif key != ".":
                    put(pix, x - 3 + i, y + j, paint[key])

    for n in range(22):                                     # drifting snow
        x = int(rng.randrange(W) + 2 * math.sin(t * 0.7 + n)) % W
        y = int(rng.randrange(H) + t * (1.5 + n % 3)) % H
        put(pix, x, y, mix(pix[y][x], (255, 255, 255), 0.7))
    return pix


def render(t):
    """Return ROWS lines of text with 24-bit colour codes."""
    pix = scene(t)
    lines = []
    for row in range(ROWS):
        out, last = [], None
        for top, low in zip(pix[2 * row], pix[2 * row + 1]):
            if (top, low) != last:
                out.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (top + low))
                last = (top, low)
            out.append("▀")
        lines.append("".join(out) + "\x1b[0m")
    return lines


def animate(out):
    start = time.monotonic()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            out.write("\x1b[H" + "\n".join(render(time.monotonic() - start)))
            out.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print("\n".join(render(ONCE_AT)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
