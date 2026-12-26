"""A walrus playing a tiny piano on an ice floe."""

import math
import shutil
import sys
import time

WIDTH, HEIGHT = 60, 18          # terminal cells
PW, PH = WIDTH, HEIGHT * 2      # pixels: two per cell, drawn with half blocks
HORIZON = 22
FPS = 8

# 256-colour palette
SKY = (17, 17, 18, 18, 24, 24)
SEA, SEA_DEEP, FOAM = 24, 23, 67
ICE, ICE_SIDE, ICE_DARK = 255, 153, 110
SKIN, SKIN_LIGHT, SKIN_DARK = 137, 180, 95
TUSK, BLACK, WHITE, NOSE = 230, 16, 231, 52
WOOD, WOOD_LIGHT, WOOD_DARK = 124, 167, 88
RED, GOLD = 196, 220

STARS = ((3, 2), (9, 7), (14, 1), (21, 5), (27, 2), (33, 9), (38, 3),
         (44, 11), (57, 13), (5, 14), (55, 2), (2, 9))
NOTE_COLOURS = (220, 213, 87, 156, 231)


def put(px, x, y, colour):
    if 0 <= x < PW and 0 <= y < PH:
        px[y][x] = colour


def rect(px, x0, y0, x1, y1, colour):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(px, x, y, colour)


def oval(px, cx, cy, rx, ry, colour):
    for y in range(int(cy - ry), int(cy + ry) + 2):
        for x in range(int(cx - rx), int(cx + rx) + 2):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                put(px, x, y, colour)


def draw_sky(px, t):
    for y in range(HORIZON):
        rect(px, 0, y, PW - 1, y, SKY[y * len(SKY) // HORIZON])
    for x in range(PW):                      # aurora
        top = 3 + int(2.4 * math.sin(x / 7 + t / 9) + math.sin(x / 3))
        for dy, colour in enumerate((36, 29, 23)):
            put(px, x, top + dy, colour)
    for i, (x, y) in enumerate(STARS):
        put(px, x, y, WHITE if (t // 3 + i) % 4 else 103)
    oval(px, 50, 7, 4, 4, 230)               # moon
    oval(px, 48.5, 6, 1, 1, 187)
    put(px, 52, 9, 187)


def draw_sea(px, t):
    for y in range(HORIZON, PH):
        rect(px, 0, y, PW - 1, y, SEA if y < 29 else SEA_DEEP)
        for x in range(PW):
            if (x + y * 7 + (t // 2 if y % 2 else -(t // 2))) % 17 < 3:
                put(px, x, y, FOAM)
    for y in range(HORIZON, PH, 2):          # moonlight on the water
        half = 1 + (y + t // 3) % 3
        rect(px, 52 - half, y, 52 + half, y, 187 if y < 27 else 109)
    for x0, peak in ((0, 4), (55, 3)):       # far icebergs
        for row in range(peak):
            rect(px, x0 + 2 - row, HORIZON - peak + row,
                 x0 + 2 + row, HORIZON - peak + row, 146 if row else 189)


def draw_floe(px):
    oval(px, 29, 32.5, 27, 3.4, ICE_DARK)
    oval(px, 29, 31, 27, 3.4, ICE_SIDE)
    oval(px, 29, 30, 26, 2.6, ICE)
    for x, y in ((8, 30), (9, 30), (47, 31), (48, 31), (30, 32), (52, 29)):
        put(px, x, y, 189)


def sway(t):
    """The walrus nods along to the music."""
    return (0, 0, 1, 1)[(t // 4) % 4]


def draw_walrus(px, t):
    hx, hy = 21 + sway(t), 14
    # tail, body and belly
    oval(px, 7, 28, 5, 2, SKIN_DARK)
    oval(px, 4, 26, 2.5, 1.5, SKIN_DARK)
    oval(px, 18, 24, 11, 7.5, SKIN)
    oval(px, 21, 26, 6, 5, SKIN_LIGHT)
    # head
    oval(px, hx, hy, 8.5, 7, SKIN)
    # red hat
    for row, half in enumerate((1, 2, 4, 5)):
        rect(px, hx - half - 1, 5 + row, hx + half - 1, 5 + row, RED)
    rect(px, hx - 7, 9, hx + 5, 9, WHITE)
    oval(px, hx - 6, 5, 1.5, 1.5, WHITE)
    # eyes, closed now and then in bliss
    for ex in (hx - 2, hx + 4):
        if t % 32 >= 26:
            rect(px, ex - 1, 12, ex + 1, 12, BLACK)
        else:
            rect(px, ex, 11, ex + 1, 12, BLACK)
            put(px, ex + 1, 11, WHITE)
    # scarf
    rect(px, hx - 7, 21, hx + 6, 22, RED)
    rect(px, hx - 8, 23, hx - 6, 27, RED)
    for x in range(hx - 6, hx + 5, 3):
        put(px, x, 21, GOLD)
    oval(px, hx - 1.5, 16.5, 4, 3, SKIN_LIGHT)
    oval(px, hx + 5.5, 16.5, 4, 3, SKIN_LIGHT)
    for dx, dy in ((-4, 16), (-2, 17), (-3, 18), (6, 17), (8, 16), (7, 18)):
        put(px, hx + dx, dy, SKIN_DARK)
    oval(px, hx + 2, 14.5, 2, 1.2, NOSE)


def draw_piano(px, t):
    rect(px, 36, 19, 49, 29, WOOD)           # case
    rect(px, 35, 18, 50, 18, WOOD_LIGHT)     # lid
    rect(px, 38, 20, 47, 22, WOOD_DARK)      # music stand
    rect(px, 39, 20, 46, 22, WHITE)
    for x, y in ((40, 21), (42, 20), (44, 21), (45, 20)):
        put(px, x, y, BLACK)
    rect(px, 31, 24, 49, 24, WOOD_LIGHT)     # key shelf
    for x in range(31, 49):
        put(px, x, 25, BLACK if x % 3 == 1 else WHITE)
        put(px, x, 26, WHITE if x % 2 else 253)
    rect(px, 31, 27, 49, 27, WOOD_DARK)
    for x in (32, 48):                       # legs
        rect(px, x, 28, x, 30, WOOD_DARK)
    rect(px, 41, 28, 43, 28, GOLD)           # emblem
    # candle
    put(px, 48, 15, GOLD if t % 4 < 2 else 214)
    put(px, 48, 14, 214 if t % 4 < 2 else SKY[3])
    rect(px, 48, 16, 48, 17, WHITE)


def draw_flippers(px, t):
    """Two flippers take turns pressing the keys."""
    for i, (x, colour) in enumerate(((32, SKIN_DARK), (37, SKIN))):
        down = (t // 2) % 2 == i
        y = 24 if down else 22
        for step in range(9):                # arm, from shoulder to paw
            f = step / 8
            oval(px, 27 + (x - 27) * f, 23 + (y - 23) * f, 2.4 - f, 2 - f, colour)
        oval(px, x + 1, y, 2.5, 1.3, colour)


def draw_tusks(px, t):
    """Drawn last so they stay in front of the arms."""
    hx = 21 + sway(t)
    # long tusks, curving a little apart
    for x, lean in ((hx - 3, -1), (hx + 6, 1)):
        rect(px, x, 19, x + 1, 23, WHITE)
        rect(px, x + lean, 24, x + lean + 1, 25, TUSK)
        put(px, x + lean * 2 + (lean > 0), 26, TUSK)


def notes(t):
    """Floating notes as (column, row, glyph, colour)."""
    found = []
    for i in range(5):
        age = (t + i * 6) % 30
        x = 36 + i * 2 + age // 4 + round(1.5 * math.sin(age / 3 + i))
        y = 7 - age // 4
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            found.append((x, y, "♪♫"[i % 2], NOTE_COLOURS[i]))
    return found


def paint(t):
    px = [[SKY[0]] * PW for _ in range(PH)]
    draw_sky(px, t)
    draw_sea(px, t)
    draw_floe(px)
    draw_piano(px, t)
    draw_walrus(px, t)
    draw_flippers(px, t)
    draw_tusks(px, t)
    return px


def cells(t):
    """The frame as HEIGHT rows of (glyph, foreground, background)."""
    px = paint(t)
    grid = []
    for row in range(HEIGHT):
        line = []
        for top, bottom in zip(px[row * 2], px[row * 2 + 1]):
            line.append((" " if top == bottom else "▀", top, bottom))
        grid.append(line)
    for x, y, glyph, colour in notes(t):
        grid[y][x] = (glyph, colour, grid[y][x][2])
    title = " ♪ The Walrus Nocturne ♪ "
    left = (WIDTH - len(title)) // 2
    for i, glyph in enumerate(title):
        grid[HEIGHT - 1][left + i] = (glyph, 230, 17)
    return grid


def render(t):
    """The frame as a list of HEIGHT strings with ANSI colours."""
    lines = []
    for row in cells(t):
        parts, last = [], None
        for glyph, fg, bg in row:
            if (fg, bg) != last:
                parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            parts.append(glyph)
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def animate(out, sleep=time.sleep):
    """Play until Ctrl+C, then give the terminal back as it was."""
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        t, size = 0, None
        while True:
            now = shutil.get_terminal_size((WIDTH, HEIGHT))
            if now != size:
                out.write("\x1b[2J")
                size = now
            if now.columns < WIDTH or now.lines < HEIGHT:
                out.write(f"\x1b[HNeeds {WIDTH}x{HEIGHT}")
            else:
                out.write("\x1b[H" + "\n".join(render(t)))
            out.flush()
            sleep(1 / FPS)
            t += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(9)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
