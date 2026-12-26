"""A husky pulls a sled of presents past snowy pine trees."""

import shutil
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2          # each character cell holds two stacked pixels
HORIZON = 23

# Colour numbers from the 256-colour palette.
SKY = (17, 17, 17, 18, 18, 18, 19, 19, 25, 25, 61, 61)
INK = {
    "k": 233, "d": 239, "g": 245, "w": 255, "b": 45, "p": 211,
    "r": 160, "R": 203, "n": 94, "N": 137, "y": 220, "e": 35, "s": 223,
}

HUSKY = (
    "..............k...k...",
    ".............kpk.kpk..",
    ".............ddddddd..",
    "............ddwdddwdd.",
    ".ww.........dwbkwwbkw.",
    "wwdd........ddwwwwwwwk",
    "dd.dd.......ddwwwwwkk.",
    "dd..........rrwwwpp...",
    ".ddddddddddddrrww.....",
    "..dddddddddddgrrw.....",
    "..ggggggggggggwrr.....",
    "...ggwwwwwwwwwggg.....",
)

# Three moments of the running stride.
LEGS = (
    ("..ddg.gggg....gg.gg...",
     ".dd....gg......gg.gg..",
     "ww......ww......ww.ww."),
    ("...ddgg......gggg.....",
     "....ddg.......ggg.....",
     "....www.......www....."),
    ("...dd.gg....gg..gg....",
     "....dd.gg..gg....gg...",
     ".....wwww..www...www.."),
)

SLED = (
    ".....yy..........",
    "....ryyr.........",
    "...eeyyee...yRRy.",
    "n..eeyyee..RRyyRR",
    "nn.yyyyyy..RRyyRR",
    ".n.eeyyee..RRyyRR",
    ".nNNNNNNNNNNNNNN.",
    ".nnnnnnnnnnnnnnnn",
    "..n....n.....n..n",
    "yyyyyyyyyyyyyyyy.",
)


def stamp(pixels, sprite, left, top):
    """Paint a sprite, skipping dots and anything off the canvas."""
    for dy, line in enumerate(sprite):
        for dx, key in enumerate(line):
            x, y = left + dx, top + dy
            if key != "." and 0 <= x < WIDTH and 0 <= y < HEIGHT:
                pixels[y][x] = INK[key]


def dot(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pixels[y][x] = colour


def pine(pixels, x, base, height, greens, snow):
    """A tiered pine with snow resting on the left of each bough."""
    top = base - height
    for i in range(height - 2):
        half = (i % 4) + i // 4 + (1 if i else 0)
        for dx in range(-half, half + 1):
            edge = i % 4 == 3 and dx < 0 or (dx == -half and i % 4 > 0)
            dot(pixels, x + dx, top + i, snow if edge or i == 0 else greens[dx > 0])
    for y in (base - 2, base - 1):
        dot(pixels, x, y, 58)


def forest(pixels, shift, spacing, base, heights, greens, snow):
    """An endless row of pines, scrolled left by `shift` pixels."""
    loop = spacing * len(heights)
    for i, height in enumerate(heights):
        x = (i * spacing - shift) % loop - 10
        while x < WIDTH + 10:
            pine(pixels, x, base, height, greens, snow)
            x += loop


def scene(tick=0):
    """Return the picture at one moment as rows of colour numbers."""
    pixels = [
        [SKY[min(y // 2, len(SKY) - 1)]] * WIDTH for y in range(HEIGHT)
    ]

    # Stars and a crescent moon.
    for i in range(26):
        x, y = (i * i * 13 + i * 29 + 7) % WIDTH, (i * i * 7 + i * 3 + 1) % 15
        dot(pixels, x, y, 255 if (i + tick // 4) % 7 == 0 else 146)
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            if dx * dx + dy * dy <= 17 and (dx - 2) ** 2 + (dy + 1) ** 2 > 12:
                dot(pixels, 42 + dx, 6 + dy, 230)

    # Distant mountains.
    for x in range(WIDTH):
        wx = x + tick // 8
        peak = 13 + min(abs(wx % 34 - 17) * 2 // 3, abs((wx + 9) % 23 - 11))
        for y in range(peak, HORIZON):
            pixels[y][x] = 189 if y < peak + 2 and peak < 18 else 60

    # Snowfield.
    for y in range(HORIZON, HEIGHT):
        colour = 146 if y == HORIZON else 189 if y < 27 else 153 if y < 34 else 189
        pixels[y] = [colour] * WIDTH

    forest(pixels, tick // 2, 8, 25, (8, 6, 10, 7, 9, 5, 8), (23, 23), 67)
    forest(pixels, tick + 28, 32, 27, (21, 17, 19), (29, 22), 255)

    # Snow tracks and bumps rushing by.
    for x in range(WIDTH):
        wx = x + tick * 2
        if wx % 13 < 4:
            dot(pixels, x, 34, 147)
        if wx % 29 < 2:
            dot(pixels, x, 30, 255)
    for x in range(0, 9):
        dot(pixels, x, 33, 103)

    bob = 1 if tick % 6 in (2, 3) else 0
    # Shadows, then the rope, then the sled and the dog.
    for x in range(8, 26):
        dot(pixels, x, 33, 103)
    for x in range(34, 52):
        dot(pixels, x, 33, 103)
    for x in range(23, 43):
        sag = 1 if 27 < x < 37 else 0
        dot(pixels, x, 29 + sag, 94)
    stamp(pixels, SLED, 8, 23)
    stamp(pixels, HUSKY + LEGS[(tick // 2) % len(LEGS)], 32, 18 - bob)

    # Paw spray and falling snow.
    for i in range(5):
        age = (tick + i * 2) % 10
        dot(pixels, 35 - age, 32 - (i * age) % 4, 255)
    for i in range(20):
        x = (i * 41 + 3 - tick * (1 + i % 2)) % WIDTH
        y = (i * i * 11 + i * 5 + tick // (1 + i % 3)) % HEIGHT
        dot(pixels, x, y, 255 if i % 3 else 189)
    return pixels


def render(pixels, width=WIDTH, rows=ROWS):
    """Turn pixels into lines of half blocks, cropped to the terminal."""
    lines = []
    for row in range(max(0, min(rows, ROWS))):
        parts, last = [], None
        for x in range(max(0, min(width, WIDTH))):
            pair = pixels[row * 2][x], pixels[row * 2 + 1][x]
            if pair != last:
                parts.append(f"\x1b[38;5;{pair[0]};48;5;{pair[1]}m")
                last = pair
            parts.append("▀")
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def animate(out=sys.stdout, sleep=time.sleep):
    """Run until Ctrl+C, then put the terminal back as it was."""
    out.write("\x1b[?1049h\x1b[?25l\x1b[?7l")
    try:
        tick, size = 0, None
        while True:
            now = shutil.get_terminal_size((WIDTH, ROWS))
            if now != size:
                out.write("\x1b[2J")
                size = now
            lines = render(scene(tick), size.columns, size.lines)
            # Position each line so nothing ever scrolls the screen.
            out.write("".join(
                f"\x1b[{n};1H{line}" for n, line in enumerate(lines, 1)))
            out.flush()
            sleep(0.08)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(scene(0))))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
