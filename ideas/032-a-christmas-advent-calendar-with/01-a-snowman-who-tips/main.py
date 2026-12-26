"""A snowman who tips his hat: one small scene behind an advent calendar door."""
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
GROUND = 14
CYCLE = 48  # frames in one bow

SKY, SNOWFIELD, WOOD = 17, 255, 94
WHITE, FLAKE, SHADE, COAL, HAT, BAND, CARROT, SCARF, STICK, GOLD, PINE = (
    231, 153, 110, 16, 234, 160, 208, 196, 137, 220, 29)

HAT_ART = ("  ▄▄▄▄▄  ",
           "  █████  ",
           "  ▓▓▓▓▓  ",
           "▀▀▀▀▀▀▀▀▀")
HAT_TILTED = ("     ▄▄▄ ",
              "  ▄█████ ",
              " ▐██▓▓▀▀ ",
              "▄▄▓▀▀    ")


def pose(frame):
    """Return (hat, dx, dy, greeting) for a frame: rest, reach, lift, tip, return."""
    step = frame % CYCLE
    if step < 12:
        return "rest", 0, 0, False
    if step < 16:
        return "hold", 0, 0, False
    if step < 20 or step >= 40:
        return ("hold", 0, -1, False) if step < 44 else ("rest", 0, 0, False)
    return "tip", 7, 0, True


def put(canvas, x, y, text, fg, bg=None, clear=" "):
    """Draw text, skipping `clear` characters and anything off the canvas."""
    for i, char in enumerate(text):
        col = x + i
        if char != clear and 0 <= col < WIDTH and 0 <= y < HEIGHT:
            back = canvas[y][col][2] if bg is None else bg
            canvas[y][col] = (char, fg, back)


def scenery(canvas):
    for x, y in ((5, 2), (13, 4), (21, 1), (39, 2), (7, 6), (52, 8)):
        put(canvas, x, y, "·", 189)
    for x, y, art in ((47, 2, "▄██▄"), (46, 3, "███▀"), (46, 4, "███▄"),
                      (47, 5, "▀██▀")):
        put(canvas, x, y, art, 229)
    for centre, top in ((8, 7), (51, 9)):
        for row in range(GROUND - top - 1):
            half = row % 3 + row // 3 + 1
            put(canvas, centre - half, top + row, "▲" * (half * 2 + 1), PINE)
        put(canvas, centre, top - 1, "★", GOLD)
        put(canvas, centre, GROUND - 1, "█", WOOD)
        for i, (dx, dy) in enumerate(((-1, 1), (1, 2), (-2, 4), (2, 3))):
            if top + dy < GROUND - 1:
                put(canvas, centre + dx, top + dy, "●", (196, 220, 45, 213)[i], clear="")


def snow(canvas, frame):
    rng = random.Random(24)
    for i in range(38):
        x, y = rng.randrange(1, WIDTH - 1), rng.randrange(GROUND + 1)
        row = (y + frame // (2 + i % 3)) % (GROUND + 1)
        col = 1 + (x - 1 + (frame // 9 + i) % 2) % (WIDTH - 2)
        put(canvas, col, row, "*" if i % 7 == 0 else "·", FLAKE)


def snowman(canvas, frame):
    hat, dx, dy, greeting = pose(frame)
    # Rows of the body; '.' is see-through, spaces are solid snow.
    for y, art in enumerate(("..▄█████▄..",
                             ".█       █.",
                             ".█       █.",
                             "..▀█████▀.."), 5):
        put(canvas, 24, y, art, WHITE, clear=".")
        if y in (6, 7):
            put(canvas, 26, y, " " * 7, WHITE, WHITE, clear="")
    for y, left, inner in ((9, 23, 11), (10, 22, 13), (11, 21, 15),
                           (12, 22, 13), (13, 23, 11)):
        put(canvas, left, y, "▐" + "█" * inner + "▌", WHITE)
        put(canvas, left + inner - 1, y, "█", 189)
    eye = "^" if greeting else "●"
    put(canvas, 27, 6, eye, COAL, WHITE)
    put(canvas, 31, 6, eye, COAL, WHITE)
    put(canvas, 29, 7, "▶▶▶" if greeting else "▶▶", CARROT, WHITE)
    put(canvas, 27, 8, "▚▄▄▄▞" if greeting else "▀▀▀▀▀", COAL, WHITE)
    put(canvas, 25, 9, "▓▓▓▓▓▓▓▓▓", SCARF, WHITE)
    for y in (10, 11):
        put(canvas, 32, y, "▓▓", SCARF, WHITE)
    for y in (10, 11, 12):
        put(canvas, 29, y, "●", COAL, WHITE)

    put(canvas, 16, 8, "─┬", STICK)
    put(canvas, 18, 9, "╲", STICK)
    put(canvas, 19, 10, "╲▁", STICK)
    if hat == "rest":
        put(canvas, 36, 10, "▁╱", STICK)
        put(canvas, 38, 9, "╱", STICK)
        put(canvas, 39, 8, "┴─", STICK)
    else:  # the arm is raised to the brim
        hand = 5 + dy
        for y in range(10, hand, -1):
            put(canvas, 36 + min(10 - y, 3), y, "╱", STICK)
        put(canvas, 36 + min(10 - hand, 3), hand, "Y", STICK)
        if hat == "hold":  # twig fingers on the brim
            put(canvas, 34, hand, "─────", STICK)
        else:
            put(canvas, 37, hand, "──", STICK)

    art = HAT_TILTED if hat == "tip" else HAT_ART
    for row, line in enumerate(art):
        for i, char in enumerate(line):
            if char != " ":
                colour = BAND if char == "▓" else HAT
                if char == "▀" and hat != "tip":
                    colour = HAT
                put(canvas, 25 + dx + i, 2 + dy + row, char, colour,
                    WHITE if 2 + dy + row == 5 and 27 <= 25 + dx + i <= 31 else None)
    if greeting:
        put(canvas, 3, 2, "╭─────────────────╮", GOLD)
        put(canvas, 3, 3, "│ Happy holidays! │", GOLD, clear="")
        put(canvas, 3, 4, "╰───────────┬─────╯", GOLD)
        put(canvas, 15, 5, "╲", GOLD)


def render(frame):
    """Build the picture: HEIGHT rows of WIDTH (char, fg, bg) cells."""
    canvas = [[(" ", WHITE, SKY)] * WIDTH for _ in range(HEIGHT)]
    for y in range(GROUND, HEIGHT):
        put(canvas, 0, y, " " * WIDTH, SHADE, SNOWFIELD, clear="")
    snow(canvas, frame)
    scenery(canvas)
    put(canvas, 0, GROUND, "▁▁▂▂▁▁▁▂▃▂▁▁" * 5, WHITE)
    put(canvas, 21, GROUND, "░" * 17, SHADE, SNOWFIELD)
    snowman(canvas, frame)
    # The open advent calendar door around the scene.
    for y in range(HEIGHT):
        put(canvas, 0, y, "▌", GOLD, WOOD)
        put(canvas, WIDTH - 1, y, "▐", GOLD, WOOD)
    put(canvas, 0, 0, "▀" * WIDTH, GOLD, WOOD)
    put(canvas, 0, HEIGHT - 1, "▄" * WIDTH, GOLD, WOOD)
    put(canvas, 19, 0, " ★ ADVENT CALENDAR ★ ", GOLD, WOOD, clear="")
    put(canvas, 9, 15, "A snowman tips his hat to wish you well.", 24, clear="")
    put(canvas, 15, 16, "· open a door, find a friend ·", 160, clear="")
    return canvas


def to_ansi(canvas):
    lines = []
    for row in canvas:
        parts, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out, sleep=time.sleep):
    """Play until Ctrl+C, then give the terminal back as it was."""
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        frame = 0
        while True:
            out.write("\x1b[H" + to_ansi(render(frame)))
            out.flush()
            sleep(0.15)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(to_ansi(render(28)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
