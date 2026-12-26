"""A street musician plays an accordion while snow falls on a quiet town at night."""
import math
import sys
import time

WIDTH, HEIGHT = 60, 36          # pixels; each text row shows two of them
ROWS = HEIGHT // 2              # 18 text rows
GROUND = 28                     # pixel row where the street starts
FPS = 12
ONCE_TIME = 2.4                 # the moment --once draws: bellows open, notes rising
RESET = "\x1b[0m"
HIDE_CURSOR, SHOW_CURSOR = "\x1b[?25l", "\x1b[?25h"
CLEAR, HOME = "\x1b[2J", "\x1b[H"

SKY_TOP, SKY_LOW = (8, 12, 36), (44, 52, 92)
STAR = (250, 250, 240)
MOON = (250, 246, 222)
BUILDINGS = ((20, 22, 46), (30, 26, 56), (16, 32, 50))
WINDOW_ON = (255, 204, 112)
GLOW = (255, 186, 90)
STREET, STREET_LOW = (38, 38, 52), (22, 22, 34)
SNOW, SNOW_SHADE = (236, 241, 250), (176, 188, 214)
LAMP_POLE, LAMP = (54, 54, 70), (255, 230, 160)
NOTE_COLOUR = (255, 226, 130)

# Buildings as (left, width, top); each stands on the street.
BUILDING_LIST = (
    (0, 9, 20), (8, 7, 14), (14, 11, 22), (24, 6, 16),
    (29, 9, 21), (38, 8, 13), (45, 8, 19), (53, 7, 17),
)
MOON_X, MOON_Y, MOON_R = 49, 7, 3
LAMP_X = 6
HAT_X, HAT_Y = 36, GROUND + 3
MUSICIAN_X, MUSICIAN_Y = 21, 18

# Sprites: each character is a pixel, "." is see-through.
BODY = (
    "....hhhh...",
    "...hhhhhh..",
    "..bbbbbbbb.",
    "....ffff...",
    "....fefe...",
    "....ffff...",
    ".....ss....",
    "...sssssss.",
    "..ddcccdd..",
    ".ddccccccdd",
    ".dccccccccd",
    ".dccccccccd",
    "..dcccccd..",
    "...pp.pp...",
    "...pp.pp...",
    "..oo...oo..",
)
BODY_PALETTE = {
    "h": (58, 40, 44), "b": (40, 28, 34), "f": (236, 190, 150),
    "e": (30, 22, 30), "s": (206, 58, 62), "c": (70, 96, 84),
    "d": (46, 66, 60), "p": (44, 44, 70), "o": (18, 14, 16),
}
ACCORDION_OPEN = (
    "aaaaaaaaaaa",
    "awkwkwkwkwa",
    "aAAAAAAAAAa",
    "aAAAAAAAAAa",
    "awkwkwkwkwa",
    "aaaaaaaaaaa",
)
ACCORDION_CLOSED = (
    "aaaaaaaaaaa",
    "awkwkwkwkwa",
    "aaaaaaaaaaa",
    "aAAAAAAAAAa",
    "aaaaaaaaaaa",
)
ACCORDION_PALETTE = {
    "a": (196, 42, 58), "A": (236, 206, 130), "w": (224, 228, 236), "k": (26, 18, 24),
}
HAT = (
    ".y.y.y.y.",
    "kkkkkkkkk",
    "kkkkkkkkk",
    ".kkkkkkk.",
)
HAT_PALETTE = {"y": (255, 206, 72), "k": (30, 22, 34)}
NOTE = (
    "..nn",
    "..nn",
    "..n.",
    "..n.",
    ".nn.",
    ".nn.",
)


def noise(*values):
    """A repeatable pseudo-random number from 0 up to 1."""
    seed = 2166136261
    for value in values:
        seed = ((seed ^ int(value)) * 16777619) & 0xFFFFFFFF
        seed ^= seed >> 15
        seed = (seed * 2246822519) & 0xFFFFFFFF
        seed ^= seed >> 13
    return seed / 2 ** 32


def mix(a, b, k):
    """Colour a blended k of the way towards colour b."""
    k = max(0.0, min(1.0, k))
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def new_canvas():
    return [[mix(SKY_TOP, SKY_LOW, y / (HEIGHT - 1))] * WIDTH for y in range(HEIGHT)]


def put(canvas, x, y, colour, alpha=1.0):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = mix(canvas[y][x], colour, alpha) if alpha < 1 else colour


def fill_rect(canvas, x, y, w, h, colour):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            put(canvas, xx, yy, colour)


def sprite(canvas, x, y, rows, palette):
    for dy, row in enumerate(rows):
        for dx, char in enumerate(row):
            if char != ".":
                put(canvas, x + dx, y + dy, palette[char])


def snowflakes(t):
    """(column, row, big) for every snowflake at time t."""
    flakes = []
    for i in range(90):
        x0 = noise(i, 21) * WIDTH
        y0 = noise(i, 22) * HEIGHT
        speed = 2.5 + 4 * noise(i, 23)
        x = x0 + 1.6 * math.sin(t * 0.9 + i * 0.7)
        y = (y0 + speed * t) % HEIGHT
        flakes.append((math.floor(x) % WIDTH, int(y), noise(i, 25) > 0.7))
    return flakes


def bellows_open(t):
    return int(t * 2.5) % 2 == 0


def draw_stars(canvas, t):
    for i in range(45):
        x = int(noise(i, 1) * WIDTH)
        y = int(noise(i, 2) * GROUND * 0.8)
        twinkle = 0.5 + 0.5 * math.sin(t * (1.5 + noise(i, 3) * 2) + noise(i, 4) * 6.3)
        put(canvas, x, y, STAR, 0.35 + 0.5 * twinkle)


def draw_moon(canvas):
    for y in range(MOON_Y - MOON_R - 3, MOON_Y + MOON_R + 4):
        for x in range(MOON_X - MOON_R - 3, MOON_X + MOON_R + 4):
            d = math.hypot(x - MOON_X, y - MOON_Y)
            if d <= MOON_R:
                put(canvas, x, y, MOON)
            elif d <= MOON_R + 2.5:
                put(canvas, x, y, MOON, 0.15)


def draw_buildings(canvas):
    for index, (left, width, top) in enumerate(BUILDING_LIST):
        fill_rect(canvas, left, top, width, GROUND - top, BUILDINGS[index % 3])
        for wx in range(left + 2, left + width - 2, 3):
            for wy in range(top + 3, GROUND - 3, 4):
                if noise(left, wx, wy) > 0.45:
                    fill_rect(canvas, wx, wy, 2, 2, WINDOW_ON)


def draw_lamp_glow(canvas):
    for y in range(0, GROUND):
        for x in range(WIDTH):
            d = math.hypot(x - LAMP_X, y - 10)
            if d < 11:
                put(canvas, x, y, GLOW, 0.3 * (1 - d / 11) ** 2)


def draw_street(canvas):
    for y in range(GROUND, HEIGHT):
        colour = mix(STREET, STREET_LOW, (y - GROUND) / (HEIGHT - GROUND))
        fill_rect(canvas, 0, y, WIDTH, 1, colour)
    for x in range(WIDTH):
        if noise(x, 7) > 0.2:
            put(canvas, x, GROUND, SNOW)
        if noise(x, 8) > 0.5:
            put(canvas, x, GROUND + 1, SNOW_SHADE)


def draw_light_pool(canvas):
    """Warm light spilling onto the street where the musician plays."""
    cx, cy = MUSICIAN_X + 5, GROUND + 6
    for y in range(GROUND, HEIGHT):
        for x in range(WIDTH):
            d = math.hypot((x - cx) / 2.2, (y - cy) / 1.0)
            if d < 9:
                put(canvas, x, y, GLOW, 0.2 * (1 - d / 9))


def draw_lamp(canvas):
    fill_rect(canvas, LAMP_X, 12, 1, GROUND - 12, LAMP_POLE)
    fill_rect(canvas, LAMP_X - 1, 9, 3, 2, LAMP)


def draw_hat(canvas):
    sprite(canvas, HAT_X, HAT_Y, HAT, HAT_PALETTE)


def draw_snow(canvas, t):
    for x, y, big in snowflakes(t):
        if big:
            fill_rect(canvas, x, y, 2, 2, SNOW)
        else:
            put(canvas, x, y, SNOW_SHADE)


def draw_musician(canvas, t):
    sprite(canvas, MUSICIAN_X, MUSICIAN_Y, BODY, BODY_PALETTE)
    if bellows_open(t):
        sprite(canvas, MUSICIAN_X, MUSICIAN_Y + 7, ACCORDION_OPEN, ACCORDION_PALETTE)
    else:
        sprite(canvas, MUSICIAN_X, MUSICIAN_Y + 8, ACCORDION_CLOSED, ACCORDION_PALETTE)


def draw_notes(canvas, t):
    for k in range(3):
        phase = (t * 0.55 + k / 3) % 1
        x0 = MUSICIAN_X + 10 + round(3 * math.sin(phase * 5 + k))
        y0 = MUSICIAN_Y + 5 - round(phase * 17)
        alpha = min(1.0, (1 - phase) * 1.4)
        for dy, row in enumerate(NOTE):
            for dx, char in enumerate(row):
                if char == "n":
                    put(canvas, x0 + dx, y0 + dy, NOTE_COLOUR, alpha)


def draw_frame(t):
    canvas = new_canvas()
    draw_stars(canvas, t)
    draw_moon(canvas)
    draw_buildings(canvas)
    draw_lamp_glow(canvas)
    draw_street(canvas)
    draw_light_pool(canvas)
    draw_lamp(canvas)
    draw_hat(canvas)
    draw_snow(canvas, t)
    draw_musician(canvas, t)
    draw_notes(canvas, t)
    return canvas


def frame_text(t):
    """The picture at time t as ANSI text: 18 lines of 60 half-block characters."""
    canvas = draw_frame(t)
    lines = []
    for row in range(ROWS):
        top, bottom = canvas[2 * row], canvas[2 * row + 1]
        cells = [
            f"\x1b[38;2;{a[0]};{a[1]};{a[2]};48;2;{b[0]};{b[1]};{b[2]}m\u2580"
            for a, b in zip(top, bottom)
        ]
        lines.append("".join(cells) + RESET)
    return "\n".join(lines)


def animate(out=None):
    out = out or sys.stdout
    out.write(HIDE_CURSOR + CLEAR)
    start = time.monotonic()
    try:
        while True:
            out.write(HOME + frame_text(time.monotonic() - start) + "\n")
            out.flush()
            time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if "--once" in args:
        print(frame_text(ONCE_TIME))
        return 0
    animate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
