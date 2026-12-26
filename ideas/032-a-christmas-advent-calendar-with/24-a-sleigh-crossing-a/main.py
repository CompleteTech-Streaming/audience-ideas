"""Door 24: a sleigh crossing a huge full moon."""

import math
import random
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2  # two pixels per character cell, drawn with half blocks

MOON_X, MOON_Y, MOON_R = 30.0, 16.0, 16.5

INK = (20, 22, 48)
RED = (170, 34, 46)
GOLD = (255, 196, 70)
NOSE = (255, 60, 50)
SNOW = (226, 236, 255)
ROOF = (14, 16, 36)
LAMP = (255, 190, 90)

# Facing right. '#' ink, 'r' red, 'g' gold, 'n' glowing nose.
REINDEER = [
    ".......#..#.",
    ".......#.##.",
    "........##..",
    "........###.",
    "........##n#",
    "#.#######...",
    ".########...",
    ".#######....",
]
LEGS = [  # stretched in a leap, then gathered
    [".##....##...", "##......##..", "#........##."],
    ["..##..##....", "...#..#.....", "..#....#...."],
]
SLEIGH = [
    ".......w.....",
    "......rr.....",
    ".gg...rrr....",
    "gggg..sss....",
    "gggg.wwww....",
    "#ggg.rrrr..g.",
    "##rrrrrrrrrg.",
    "rrrrrrrrrrrr.",
    ".rrrrrrrrrr..",
    "..g.....g....",
    "ggggggggggggg",
]
TEAM_WIDTH = 41
COLOURS = {"#": INK, "r": RED, "g": GOLD, "n": NOSE, "w": SNOW,
           "s": (240, 180, 140)}

CRATERS = [(23, 9, 3.6), (38, 7, 2.2), (40, 22, 4.2), (26, 24, 2.4),
           (19, 18, 1.8), (33, 14, 1.4)]
HOUSES = [(0, 9, 29), (9, 8, 32), (17, 9, 33), (34, 8, 33), (42, 8, 31), (50, 10, 28)]


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pixels[y][x] = colour


def sky(pixels, tick):
    for y in range(HEIGHT):
        base = mix((6, 8, 30), (30, 42, 92), y / (HEIGHT - 1))
        for x in range(WIDTH):
            d = math.hypot(x - MOON_X, y - MOON_Y)
            glow = max(0.0, 1 - (d - MOON_R) / 9) if d > MOON_R else 0
            pixels[y][x] = mix(base, (150, 150, 170), glow * glow * 0.6)
    stars = random.Random(24)
    for i in range(55):
        x, y = stars.randrange(WIDTH), stars.randrange(HEIGHT - 8)
        if math.hypot(x - MOON_X, y - MOON_Y) > MOON_R + 2:
            bright = 0.45 + 0.45 * math.sin(tick * 0.25 + i * 1.7)
            put(pixels, x, y, mix(pixels[y][x], (255, 250, 220), max(bright, 0.15)))


def moon(pixels):
    for y in range(HEIGHT):
        for x in range(WIDTH):
            d = math.hypot(x - MOON_X, y - MOON_Y)
            if d > MOON_R:
                continue
            colour = mix((255, 248, 214), (236, 206, 140), (d / MOON_R) ** 3)
            for cx, cy, r in CRATERS:
                c = math.hypot(x - cx, y - cy)
                if c < r:
                    colour = mix(colour, (196, 172, 128), 0.55 * (1 - (c / r) ** 4))
            pixels[y][x] = colour


def stamp(pixels, sprite, left, top):
    for dy, line in enumerate(sprite):
        for dx, mark in enumerate(line):
            if mark != ".":
                put(pixels, left + dx, top + dy, COLOURS[mark])


def line(pixels, x0, y0, x1, y1, colour):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        put(pixels, round(x0 + (x1 - x0) * i / steps),
            round(y0 + (y1 - y0) * i / steps), colour)


def team(pixels, left, top, tick):
    """Sleigh and two reindeer; `left` is the back of the sleigh."""
    def lift(offset):
        return round(math.sin(tick * 0.3 - offset * 0.12))

    sleigh_top = top + lift(0)
    deer = [(left + 15, top + 1 + lift(15)), (left + 29, top - 1 + lift(29))]
    hand = (left + 9, sleigh_top + 5)
    for x, y in deer:
        line(pixels, *hand, x + 2, y + 6, (120, 60, 40))
        hand = (x + 7, y + 6)
    stamp(pixels, SLEIGH, left, sleigh_top)
    for i, (x, y) in enumerate(deer):
        legs = LEGS[(tick // 3 + i) % 2]
        body = REINDEER + legs
        if i == 0:  # only the leader (in front) has the glowing nose
            body = [row.replace("n", "#") for row in body]
        stamp(pixels, body, x, y)
    # golden sparkle trail
    for i in range(1, 14):
        if (i + tick) % 3:
            put(pixels, left - i * 2, sleigh_top + 9 + round(math.sin((i + tick) * 0.9)),
                mix(GOLD, (90, 90, 130), i / 14))


def village(pixels, tick):
    for i, (left, width, top) in enumerate(HOUSES):
        for dx in range(width):
            peak = top + abs(dx - (width - 1) / 2) * 0.6
            first = int(peak)
            for y in range(first, HEIGHT):
                put(pixels, left + dx, y, SNOW if y == first else ROOF)
        if (tick // 17 + i) % 6:
            put(pixels, left + width // 2, HEIGHT - 1, LAMP)
            put(pixels, left + width // 2 + 1, HEIGHT - 1, LAMP)


def snow(pixels, tick):
    flakes = random.Random(7)
    for i in range(28):
        x, y, speed = flakes.randrange(WIDTH), flakes.randrange(HEIGHT), flakes.uniform(0.15, 0.4)
        x = round(x + math.sin(tick * 0.1 + i)) % WIDTH
        y = int(y + tick * speed) % HEIGHT
        if math.hypot(x - MOON_X, y - MOON_Y) > MOON_R:  # keep the moon clear
            put(pixels, x, y, (200, 214, 245))


def sleigh_position(tick):
    """The team enters from the left, leaves on the right, then comes again."""
    span = WIDTH + TEAM_WIDTH + 28
    left = (tick // 2 + 37) % span - 28 if tick is not None else 9
    top = 14 - round(5 * math.sin(math.pi * (left + 20) / WIDTH))
    return left, top


def scene(tick=None):
    """Return the pixel grid; tick None is the finished still picture."""
    left, top = sleigh_position(tick)
    t = 0 if tick is None else tick
    pixels = [[INK] * WIDTH for _ in range(HEIGHT)]
    sky(pixels, t)
    moon(pixels)
    snow(pixels, t)
    village(pixels, t)
    team(pixels, left, top, t)
    return pixels


def render(pixels, caption=" door 24 "):
    """Turn pixels into ROWS strings of exactly WIDTH visible characters."""
    rows = []
    for row in range(ROWS):
        out, last = [], None
        for x in range(WIDTH):
            upper, lower = pixels[row * 2][x], pixels[row * 2 + 1][x]
            char, pair = "▀", (upper, lower)
            start = WIDTH - len(caption)
            if row == 0 and x >= start:
                char, pair = caption[x - start], (GOLD, RED)
            if pair != last:
                out.append("\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm" % (*pair[0], *pair[1]))
                last = pair
            out.append(char)
        rows.append("".join(out) + "\x1b[0m")
    return rows


def animate(out):
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    try:
        tick = 0
        while True:
            out.write("\x1b[H" + "\n".join(render(scene(tick))))
            out.flush()
            tick += 1
            time.sleep(0.08)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print("\n".join(render(scene())))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
