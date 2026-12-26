"""A paper lantern floating over a lake, drawn with half-block pixels."""

import math
import sys
import time

WIDTH, HEIGHT = 60, 36          # pixels: two per character row
HORIZON = 23                    # first row of water
MOON = (49, 6)
STARS = [(3, 2), (9, 7), (14, 3), (19, 11), (24, 1), (37, 2), (41, 10),
         (44, 1), (55, 13), (57, 3), (6, 13), (12, 16), (46, 15), (33, 6)]

# Lantern shape: half-width of each row, from the top cap to the bottom rim.
SHAPE = [2, 4, 5, 6, 6, 6, 6, 5, 4, 3]


def mix(a, b, amount):
    """Blend colour a towards colour b; amount is clamped to 0..1."""
    amount = max(0.0, min(1.0, amount))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def lantern_position(t):
    """Centre column and top row of the lantern at time t (seconds)."""
    x = 26 + round(5 * math.sin(t * 0.23))
    y = 6 + round(2 * math.sin(t * 0.9))
    return x, y


def flicker(t):
    return 0.5 + 0.3 * math.sin(t * 7.1) + 0.2 * math.sin(t * 12.7)


def sky(t):
    """Everything above the water, as rows of RGB pixels."""
    rows = [[mix((8, 10, 36), (44, 50, 98), y / HORIZON)] * WIDTH
            for y in range(HORIZON)]

    for i, (x, y) in enumerate(STARS):
        glint = 0.6 + 0.4 * math.sin(t * 2 + i * 1.7)
        rows[y][x] = mix(rows[y][x], (255, 250, 220), glint)

    mx, my = MOON
    for y in range(HORIZON):
        for x in range(WIDTH):
            moon = math.hypot(x - mx, y - my)
            bitten = math.hypot(x - mx + 2, y - my + 1)
            if moon <= 3.4 and bitten > 2.8:
                rows[y][x] = (250, 240, 196)
            # far snowy hills
            ridge = 18 + 2.2 * math.sin(x * 0.13 + 1) + math.sin(x * 0.31)
            if y >= ridge:
                rows[y][x] = (150, 165, 200) if y < ridge + 1 else (66, 76, 122)

    # pine trees on both shores, tiered, with moonlit snow on the right
    for tx, height in ((3, 12), (10, 7), (50, 8), (56, 13)):
        for step in range(height):
            y = HORIZON - height + step
            half = step // 3 + step % 3
            for x in range(max(0, tx - half), min(WIDTH, tx + half + 1)):
                snowy = step == 0 or (half > 1 and x - tx >= half - 1 and step % 3 == 2)
                rows[y][x] = (170, 190, 215) if snowy else (12, 40, 44)

    draw_lantern(rows, t)
    return rows


def draw_lantern(rows, t):
    cx, top = lantern_position(t)
    glow = flicker(t)

    # soft halo around the paper
    for y in range(len(rows)):
        for x in range(WIDTH):
            d = math.hypot(x - cx, (y - (top + 5)) * 1.15)
            if d < 15:
                strength = (1 - d / 15) ** 2 * (0.65 + 0.12 * glow)
                rows[y][x] = mix(rows[y][x], (255, 150, 60), strength)

    for i, half in enumerate(SHAPE):
        for dx in range(-half, half + 1):
            edge = abs(dx) / (half + 0.5)
            heat = math.hypot(dx / 7, (i - 6) / 6)
            paper = mix((255, 236, 150), (232, 82, 42), heat + 0.08 * (1 - glow))
            if abs(dx) in (3, 6) or edge > 0.9:     # bamboo ribs
                paper = mix(paper, (150, 40, 30), 0.4)
            rows[top + i][cx + dx] = paper

    for dx in range(-2, 3):                          # wooden rims
        rows[top - 1][cx + dx] = (120, 62, 40)
        rows[top + len(SHAPE)][cx + dx] = (120, 62, 40)
    flame = top + len(SHAPE) - 2
    rows[flame][cx] = (255, 255, 235)
    rows[flame - 1][cx] = mix((255, 220, 100), (255, 255, 230), glow)


def water(above, t):
    """Mirror the sky into a darker, rippling lake."""
    rows = []
    for depth in range(HEIGHT - HORIZON):
        # squash the mirror image so the lantern's reflection fits the lake
        source = above[max(0, HORIZON - 1 - round(depth * 1.45))]
        shift = round(math.sin(depth * 1.9 - t * 2.4) * (0.4 + depth * 0.13))
        row = []
        for x in range(WIDTH):
            colour = source[min(WIDTH - 1, max(0, x + shift))]
            colour = mix(colour, (6, 22, 52), 0.28 + depth * 0.025)
            wave = math.sin(x * 0.55 + depth * 2.3 + t * 1.7)
            if wave > 0.86 and depth % 2:
                colour = mix(colour, (150, 180, 230), 0.22)
            row.append(colour)
        # golden glimmers trailing below the lantern
        glimmer = lantern_position(t)[0] + round(2 * math.sin(depth * 2.6 + t * 3))
        if depth % 3 == 1:
            for x in range(glimmer - 2, glimmer + 3):
                row[x] = mix(row[x], (255, 196, 100), 0.55 - abs(x - glimmer) * 0.15)
        rows.append(row)
    return rows


def picture(t):
    """The whole scene at time t: HEIGHT rows of WIDTH RGB pixels."""
    above = sky(t)
    return above + water(above, t)


def to_ansi(pixels):
    """Pack two pixel rows into each text row using the upper half block."""
    lines = []
    for upper, lower in zip(pixels[::2], pixels[1::2]):
        parts, last = [], None
        for top, bottom in zip(upper, lower):
            if (top, bottom) != last:
                parts.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (top + bottom))
                last = (top, bottom)
            parts.append("\u2580")
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out, sleep=time.sleep, frames=None):
    """Draw frames until Ctrl+C (or for a set number), then tidy the screen."""
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        frame = 0
        while frames is None or frame < frames:
            out.write("\x1b[H" + to_ansi(picture(frame * 0.1)))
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
        print(to_ansi(picture(1.2)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
