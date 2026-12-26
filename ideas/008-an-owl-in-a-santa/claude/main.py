"""A snowy owl in a Santa hat, hooting under the northern lights."""

import math
import shutil
import sys
import time

W, H = 60, 18
ONCE_TIME = 2.2  # a moment when the owl is mid-hoot

SKY_TOP, SKY_LOW = (6, 9, 30), (20, 38, 66)
SNOW, SNOW_SHADE = (232, 240, 252), (170, 192, 224)

# Sprite rows and one colour key per character (see PALETTE).
OWL = [
    ("         ▄▄▄▄▄▄▄", "         rrrrrrr"),
    ("       ▄███████▀▀██", "       rrrrrrrrrww"),
    ("     ▐████████▌", "     wwwwwwwwww"),
    ("    ▟█▗▄▖██▗▄▖█▙", "    bbeeebbeeebb"),
    ("    █ (O)  (O) █", "    b eee  eee b"),
    ("    █    ▼▼    █", "    b    yy    b"),
    ("   ▟█▙ ˅ ˅ ˅ ▟█▙", "   sss d d d sss"),
    ("   ███  ˅ ˅  ███", "   sss  d d  sss"),
    ("    ▜█▄˅ ˅ ˅▄█▛", "    sbbd d dbbs"),
    ("      ▀██████▀", "      bbbbbbbb"),
]
PALETTE = {
    "r": (222, 40, 52), "w": (255, 255, 255), "b": (236, 232, 222),
    "s": (188, 180, 172), "d": (134, 116, 104), "e": (255, 205, 60),
    "y": (255, 150, 40),
}
OWL_X, OWL_Y = 17, 4
BRANCH_Y = OWL_Y + len(OWL)


def mix(a, b, k):
    """Blend colour a towards colour b by k, clamped to 0..1."""
    k = max(0.0, min(1.0, k))
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def is_hooting(t):
    return t % 4.0 >= 1.0 and t % 4.0 < 2.6


def is_blinking(t):
    return t % 3.3 > 3.1


def put(canvas, x, y, char, colour):
    """Draw one character, keeping the background; off-screen is ignored."""
    if 0 <= x < W and 0 <= y < H:
        canvas[y][x] = (char, colour, canvas[y][x][2])


def draw_sky(canvas, t):
    for y in range(H):
        base = mix(SKY_TOP, SKY_LOW, y / (H - 1))
        for x in range(W):
            # Two wavy curtains: bright lower hem, fading upwards.
            glow = base
            for hem, speed, colour in ((7.0, 0.7, (40, 235, 150)),
                                       (4.0, -0.5, (150, 80, 235))):
                edge = hem + 2.0 * math.sin(x * 0.13 + t * speed) \
                    + 0.8 * math.sin(x * 0.31 - t * speed * 1.7)
                above = edge - y
                if above > -1:
                    ray = 0.72 + 0.28 * math.sin(x * 0.9 + math.sin(x * 0.37 + t))
                    fade = math.exp(-above / 3.2) if above >= 0 else 1 + above
                    glow = mix(glow, colour, 0.75 * ray * fade)
            canvas[y][x] = (" ", glow, glow)


def draw_stars(canvas, t):
    for i in range(34):
        x, y = (i * 23 + 7) % W, (i * 7 + i // 5) % 11
        twinkle = 0.5 + 0.5 * math.sin(t * 2 + i * 1.9)
        put(canvas, x, y, "+" if i % 9 == 0 else "·",
            mix((110, 130, 170), (255, 255, 235), twinkle))


def draw_moon(canvas):
    for y, art in enumerate((" ▄█▀", "██", " ▀█▄")):
        for dx, char in enumerate(art):
            if char != " ":
                put(canvas, 49 + dx, 1 + y, char, (255, 240, 180))


def draw_land(canvas):
    for x in range(W):
        top = round(14.2 + 1.3 * math.sin(x * 0.11 + 2))
        for y in range(top, H):
            colour = mix((120, 148, 190), (58, 80, 124), (y - top) / 3)
            canvas[y][x] = (" ", colour, colour)
        put(canvas, x, top - 1, "▄", (120, 148, 190))
    for cx, height in ((3, 7), (9, 5), (50, 6), (56, 8)):
        for row in range(height):
            y = 16 - height + row
            half = (row + 1) // 2
            for dx in range(-half, half + 1):
                snowy = abs(dx) == half and row % 2
                put(canvas, cx + dx, y, "▲" if dx % 2 == 0 else "█",
                    SNOW_SHADE if snowy else (22, 84, 70))
        put(canvas, cx, 16, "█", (96, 62, 44))


def draw_branch(canvas):
    for x in range(10, 47):
        put(canvas, x, BRANCH_Y, "▀", (128, 84, 54))
    for x in (11, 12, 13, 33, 34, 42, 43, 44):
        put(canvas, x, BRANCH_Y - 1, "▂", SNOW)
    for x, char in ((8, "─"), (9, "━"), (47, "━"), (48, "╾")):
        put(canvas, x, BRANCH_Y, char, (128, 84, 54))
    for x in (22, 23, 27, 28):
        put(canvas, x, BRANCH_Y, "█", (255, 160, 50))


def draw_owl(canvas, t):
    for row, (art, keys) in enumerate(OWL):
        if is_blinking(t) and not is_hooting(t):
            art = art.replace("(O)", "───").replace("▗▄▖", "███")
            if row == 3:
                keys = keys.replace("e", "b")
        if row == 5 and is_hooting(t):
            art = art.replace("▼▼", "◀▶")
        inside = art.find("█"), art.rfind("█")
        for col, (char, key) in enumerate(zip(art, keys.ljust(len(art)))):
            x, y = OWL_X + col, OWL_Y + row
            if char != " ":
                put(canvas, x, y, char, PALETTE.get(key, PALETTE["b"]))
            # Fill the face and belly so the sky does not show through.
            if 3 <= row <= 8 and inside[0] < col < inside[1]:
                fg = PALETTE.get(key, PALETTE["d"])
                canvas[y][x] = (char, fg, (236, 232, 222))
                if key == "e" and row == 4:
                    canvas[y][x] = (char, (40, 25, 5), PALETTE["e"])


def draw_hoots(canvas, t):
    """Each HOO drifts up and to the right, fading as it goes."""
    cycle = t % 4.0
    for i, word in enumerate(("hoo", "HOO", "HOOO!")):
        age = cycle - 1.0 - i * 0.45
        if 0 <= age < 1.8:
            x = 35 + i * 4 + int(age * 2)
            y = 9 - i * 2 - int(age * 1.5)
            colour = mix((255, 244, 190), (150, 170, 210), age / 1.8)
            for dx, char in enumerate(word):
                put(canvas, x + dx, y, char, colour)


def draw_snowfall(canvas, t):
    for i in range(26):
        y = int(i * 5.3 + t * (1.2 + i % 3 * 0.5)) % H
        x = int(i * 17 + 3 + 1.5 * math.sin(t + i)) % W
        if canvas[y][x][0] == " ":
            put(canvas, x, y, "*" if i % 6 == 0 else ".", SNOW)


def draw_title(canvas):
    text = "~ a very merry hoot ~"
    for i, char in enumerate(text):
        put(canvas, (W - len(text)) // 2 + i, H - 1, char, (255, 255, 255))


def frame(t):
    """Return the picture at time t as H rows of (char, fg, bg) cells."""
    canvas = [[(" ", SNOW, SKY_TOP)] * W for _ in range(H)]
    draw_sky(canvas, t)
    draw_stars(canvas, t)
    draw_moon(canvas)
    draw_land(canvas)
    draw_branch(canvas)
    draw_owl(canvas, t)
    draw_hoots(canvas, t)
    draw_snowfall(canvas, t)
    draw_title(canvas)
    return canvas


def render(canvas, width=W, height=H):
    """Turn cells into ANSI text, cropped to the given terminal size."""
    lines = []
    for row in canvas[:max(0, height)]:
        parts, last = [], None
        for char, fg, bg in row[:max(0, width)]:
            if (fg, bg) != last:
                parts.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))
                last = (fg, bg)
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    start = time.monotonic()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            size = shutil.get_terminal_size((W, H))
            picture = render(frame(time.monotonic() - start),
                             size.columns, size.lines)
            out.write("\x1b[H" + picture)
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
        print(render(frame(ONCE_TIME)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
