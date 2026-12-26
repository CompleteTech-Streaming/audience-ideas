"""A steam train crossing a stone bridge in a snowstorm."""
import math
import os
import random
import signal
import sys
import time

W, H = 60, 18
DECK = 11          # text row of the rails; the train sits just above it
SPEED = 0.5        # train cells per frame

MOON = (246, 240, 214)
SNOW = (236, 242, 252)
STONE = (112, 96, 104)
STONE_DARK = (80, 68, 82)

# Sprite colour keys: (foreground, background or None for the scenery behind)
PALETTE = {
    "k": ((24, 24, 34), None),              # black iron
    "K": ((160, 172, 196), (24, 24, 34)),   # detail on iron
    "r": ((196, 52, 56), None),             # red paint
    "g": ((42, 128, 92), None),             # green coach
    "G": ((236, 196, 92), (42, 128, 92)),   # gold trim on green
    "y": ((120, 72, 30), (255, 205, 92)),   # lit window
    "s": (SNOW, None),                      # snow on roofs
    "w": ((214, 220, 232), None),           # wheels
    "l": ((255, 232, 140), None),           # lamp
}

# Each car is (characters, colour keys), four rows, facing right.
COACH = (
    ("▗▄▄▄▄▄▄▄▄▄▄▖ ",
     "▐ ▌ ▌ ▌ ▌ ▌▌ ",
     "▐══════════▌━",
     " ●●      ●●  "),
    ("ssssssssssss ",
     "gygygygygygg ",
     "gGGGGGGGGGGgk",
     " ww      ww  "),
)
ENGINE = (
    ("▗▄▄▄▄▄▖     ▜█▛    ",
     "▐█   ██▄▄▟█▄▄█▄▄▖  ",
     "▐█████████████████●",
     " ●●● ◉━◉━◉   ●● ◣  "),
    ("sssssss     kkk    ",
     "kkyyykkkkkkkkkkkk  ",
     "rrrrrrrrrrrrrrrrrrl",
     " www wwwww   ww r  "),
)
CARS = (COACH, COACH, ENGINE)
TRAIN_LEN = sum(len(car[0][0]) for car in CARS)
CHIMNEY = TRAIN_LEN - len(ENGINE[0][0]) + 13


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def train_x(tick):
    """Left edge of the train. It enters from the left and leaves on the right."""
    return int(tick * SPEED) % (W + TRAIN_LEN) - TRAIN_LEN


def bridge_pixel(x, y):
    """Colour of the bridge at half-block pixel (x, y), or None for open air."""
    top = DECK * 2
    if y < top:
        return None
    if y == top:
        return SNOW
    if y == top + 1:
        return (58, 52, 66)
    if y <= top + 3:
        return STONE if (x // 3 + y) % 2 else mix(STONE, STONE_DARK, 0.5)
    dx = (x % 20) - 10                      # one arch every 20 columns
    rise = max(0.0, (top + 10 - y) / 6.5)   # round top, straight sides below
    if (dx / 8.0) ** 2 + rise ** 2 < 1:
        return None
    if abs(dx) == 10:
        return STONE
    return STONE_DARK if (x // 2 + y // 2) % 2 else mix(STONE, STONE_DARK, 0.6)


def scenery_pixel(x, y):
    """Sky, moon, mountains, gorge and river, without the bridge."""
    sky = mix((10, 14, 40), (72, 88, 132), min(1.0, y / 24))
    d = math.hypot(x - 50, y - 5)
    if d < 3.6:
        return mix(MOON, (206, 200, 186), 0.7) if (x, y) in ((49, 4), (51, 6), (52, 4)) else MOON
    if d < 6.5:
        sky = mix(sky, MOON, (6.5 - d) / 12)
    far = 13 + abs((x + 7) % 26 - 13) * 0.75
    near = 19 + abs((x + 22) % 34 - 17) * 0.55
    colour = sky
    if y >= far:
        colour = (150, 164, 200) if y < far + 2.5 else (66, 80, 122)
    if y >= near:
        colour = (176, 190, 220) if y < near + 2 else (44, 58, 96)
    # pine trees on the floor of the gorge
    for tx, height in ((2, 6), (17, 4), (23, 7), (38, 5), (44, 7), (57, 5)):
        up = 33 - y
        if 0 <= up < height and abs(x - tx) <= (height - up) // 2:
            colour = SNOW if up == height - 1 else (22, 62, 62)
    if y >= 34:
        colour = (112, 150, 190) if (x * 7 + y * 13) % 11 < 3 else (52, 82, 128)
    elif y >= 33:
        colour = (206, 218, 240)
    return colour


def background():
    """The still picture: a list of rows of [char, fg, bg] cells."""
    pixels = [[bridge_pixel(x, y) or scenery_pixel(x, y) for x in range(W)]
              for y in range(H * 2)]
    return [[["▀", pixels[2 * r][c], pixels[2 * r + 1][c]] for c in range(W)]
            for r in range(H)]


BACKGROUND = background()


def put(grid, x, y, char, fg, bg=None):
    """Draw one character, ignoring anything off the screen."""
    if 0 <= x < W and 0 <= y < H:
        cell = grid[y][x]
        cell[0], cell[1], cell[2] = char, fg, bg or cell[2]


def draw_train(grid, tick):
    left = train_x(tick)
    for chars, keys in CARS:
        for row, (line, colours) in enumerate(zip(chars, keys)):
            for i, (char, key) in enumerate(zip(line, colours)):
                if char == " " and key in " k":
                    continue
                fg, bg = PALETTE[key if key != " " else "k"]
                if key == "w" and char in "●◉" and (int(tick * SPEED) + i) % 2:
                    char = "◉" if char == "●" else "●"
                put(grid, left + i, DECK - 4 + row, char, fg, bg)
        left += len(chars[0])


def tint(grid, x, y, colour, amount):
    """Blend colour into half-block pixel (x, y), leaving sprites alone."""
    if 0 <= x < W and 0 <= y < H * 2 and grid[y // 2][x][0] == "▀":
        side = 1 + y % 2
        grid[y // 2][x][side] = mix(grid[y // 2][x][side], colour, amount)


def draw_smoke(grid, tick):
    """Round puffs rise from where the chimney was and blow back in the wind."""
    newest = tick - tick % 6
    for born in range(newest - 48, newest + 1, 6):
        age = tick - born
        cx = train_x(born) + CHIMNEY - age * 0.6
        cy = (DECK - 4) * 2 - 1 - age * 0.3 + math.sin(born) * 0.8
        radius = 1.3 + age * 0.06
        fade = max(0.25, 0.95 - age / 60)
        for y in range(int(cy - radius) - 1, int(cy + radius) + 2):
            for x in range(int(cx - radius * 1.3) - 1, int(cx + radius * 1.3) + 2):
                d = math.hypot((x - cx) / 1.3, y - cy) / radius
                if d <= 1 and y < (DECK - 4) * 2:
                    # lit from the moon side, shaded underneath
                    shade = (240, 240, 248) if y < cy and d > 0.3 else (176, 182, 206)
                    tint(grid, x, y, shade, fade)


def draw_beam(grid, tick):
    """The headlamp shines into the snow ahead."""
    lamp = train_x(tick) + TRAIN_LEN
    for i in range(10):
        for y in range((DECK - 2) * 2 - i // 3, (DECK - 2) * 2 + 2 + i // 2):
            tint(grid, lamp + i, y, (255, 226, 140), 0.6 * (1 - i / 10))


def flakes(tick):
    """Snow positions as (x, y, layer). Layer 2 is nearest and fastest."""
    rng = random.Random(22)
    gust = math.sin(tick / 25) * 4
    result = []
    for layer, count in enumerate((80, 44, 18)):
        for _ in range(count):
            x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
            sway = math.sin(tick / 6 + x0)
            x = (x0 - tick * (0.35 + 0.3 * layer) - gust + sway) % W
            y = (y0 + tick * (0.12 + 0.09 * layer)) % H
            result.append((int(x) % W, int(y) % H, layer))
    return result


def draw_snow(grid, tick):
    for x, y, layer in flakes(tick):
        if y != DECK and grid[y][x][0] in "▀░":  # keep the train and deck clear
            char = "·∙*"[layer]
            colour = ((150, 166, 204), (206, 216, 240), (255, 255, 255))[layer]
            bg = grid[y][x][2]
            put(grid, x, y, char, colour, bg)


def frame(tick):
    grid = [[cell[:] for cell in row] for row in BACKGROUND]
    draw_beam(grid, tick)
    draw_smoke(grid, tick)
    draw_train(grid, tick)
    draw_snow(grid, tick)
    return grid


def render(grid, width=W, height=H):
    """Turn the grid into lines of truecolor ANSI text, clipped to fit."""
    lines = []
    for row in grid[:height]:
        out, last = [], None
        for char, fg, bg in row[:width]:
            if (fg, bg) != last:
                out.append("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))
                last = (fg, bg)
            out.append(char)
        lines.append("".join(out) + "\x1b[0m")
    return lines


# A moment with the whole train on the bridge and the smoke trailing behind.
ONCE_TICK = int((TRAIN_LEN + 12) / SPEED)


def animate():
    def stop(signum, stack):
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    out = sys.stdout
    try:
        out.write("\x1b[?25l\x1b[?7l\x1b[2J")
        tick = TRAIN_LEN      # start with the train already arriving
        while True:
            try:
                width, height = os.get_terminal_size()
            except OSError:
                width, height = W, H
            lines = render(frame(tick), width, height)
            out.write("".join("\x1b[%d;1H%s" % (n + 1, line) for n, line in enumerate(lines)))
            out.flush()
            tick += 1
            time.sleep(0.09)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\n")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(frame(ONCE_TICK))))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
