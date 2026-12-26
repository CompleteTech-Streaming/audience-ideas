"""A clock tower counting down to midnight in the snow."""
import math
import random
import shutil
import signal
import sys
import time

WIDTH, HEIGHT = 60, 18
START = 30      # seconds on the countdown
PARTY = 10      # seconds of celebration before it starts again
GROUND = 16
MID = 29        # centre column of the tower

# 256-colour codes
SKY, STAR, MOON, STONE, ROOF, SNOW = 17, 110, 230, 180, 131, 255
FACE, HAND, SWEEP, GOLD, GLOW, PINE, WOOD = 223, 255, 203, 220, 214, 29, 137


def seconds_left(t):
    """Whole seconds until midnight at time t; 0 during the celebration."""
    return max(0, math.ceil(START - t % (START + PARTY)))


def put(grid, x, y, text, colour):
    """Write text onto the grid, clipped to its edges. Spaces are kept."""
    for i, ch in enumerate(text):
        if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
            grid[y][x + i] = (ch, colour)


def stamp(grid, x, y, rows, colour):
    for i, row in enumerate(rows):
        put(grid, x, y + i, row, colour)


def hand(grid, cy, turn, length, colour):
    """Draw a clock hand. turn is the fraction of a circle, 0 at twelve."""
    angle = turn * 2 * math.pi
    dx, dy = math.sin(angle) * 2.2, -math.cos(angle)
    slope = math.degrees(math.atan2(-dy, dx / 2)) % 180
    ch = "─" if slope < 25 or slope > 155 else "╱" if slope < 65 else "│" if slope < 115 else "╲"
    for step in range(1, length + 1):
        put(grid, MID + round(dx * step), cy + round(dy * step), ch, colour)


def dial(turn):
    """Where a fraction of a circle falls on the rim of the clock face."""
    angle = turn * 2 * math.pi
    return round(math.sin(angle) * 6), round(-math.cos(angle) * 3)


def tower(grid, left, party, t):
    stamp(grid, MID - 9, 0, [
        "         ★",
        "        ▄█▄",
        "     ▄▄█████▄▄",
        " ▄▄█████████████▄▄",
    ], ROOF)
    put(grid, MID, 0, "★", GOLD)
    for x, y in ((-8, 3), (-7, 3), (7, 3), (8, 3), (-4, 2), (4, 2), (0, 1)):
        put(grid, MID + x, y, "▄", SNOW)

    stone = GOLD if party and int(t * 4) % 2 else STONE
    put(grid, MID - 8, 4, "╔" + "═" * 15 + "╗", stone)
    for y in range(5, 12):
        put(grid, MID - 8, y, "║" + " " * 15 + "║", stone)
    put(grid, MID - 8, 12, "╠" + "═" * 15 + "╣", stone)

    cy = 8
    for hour in (1, 2, 4, 5, 7, 8, 10, 11):
        x, y = dial(hour / 12)
        put(grid, MID + x, cy + y, "·", FACE)
    for x, y, mark in ((-1, -3, "12"), (6, 0, "3"), (0, 3, "6"), (-6, 0, "9")):
        put(grid, MID + x, cy + y, mark, FACE)
    minutes = 0 if party else 60 - left / 60      # past eleven o'clock
    hours = 12 if party else 11 + minutes / 60
    hand(grid, cy, minutes / 60, 2, HAND)
    hand(grid, cy, hours / 12, 1, GOLD)  # on top: both point near twelve
    put(grid, MID, cy, "●", GOLD)
    if not party:  # a red light runs round the dial, reaching 12 at midnight
        x, y = dial(-left / 60)
        put(grid, MID + x, cy + y, "◆", SWEEP)

    swing = int(t * 3) % 2 if party else 0
    stamp(grid, MID - 8, 13, [
        "║     ╭───╮     ║",
        "║     │   │     ║",
        "║     │   │     ║",
    ], STONE)
    put(grid, MID - 1 + swing, 14, "▟▙" if swing else "▗█▖", GOLD)
    put(grid, MID - 1, 15, "▐█▌", WOOD)
    for x in (-5, 4):
        put(grid, MID + x, 14, "▮▮", GLOW)


def village(grid):
    for x, colour in ((2, 67), (43, 96)):
        stamp(grid, x, 11, ["    ▄▄    ", "  ▄████▄  ", "▄████████▄"], SNOW)
        stamp(grid, x + 1, 14, ["█ ▪▪ ▪▪█", "█    ▐▌█"], colour)
        put(grid, x + 3, 14, "▪▪", GLOW)
        put(grid, x + 6, 14, "▪▪", GLOW)
        put(grid, x + 6, 15, "▐▌", WOOD)
    for x in (14, 54):
        stamp(grid, x, 12, ["  ▲  ", " ▲▲▲ ", "▲▲▲▲▲", "  ┃  "], PINE)
        put(grid, x + 2, 12, "▲", SNOW)


def fireworks(grid, t):
    for i, (x, y) in enumerate(((10, 4), (48, 3), (16, 8), (44, 8))):
        age = (t * 2 + i * 1.3) % 4
        colour = (203, 220, 87, 213)[i]
        if age < 1:
            put(grid, x, y, "✦", colour)
            continue
        for k in range(8):
            a = k * math.pi / 4
            px, py = x + round(math.cos(a) * age * 2.4), y + round(math.sin(a) * age)
            if grid[py % HEIGHT][px % WIDTH][0] == " ":
                put(grid, px, py, "*" if age < 2.5 else "·", colour)


def render(t):
    """Return the picture at time t as HEIGHT rows of (char, colour) cells."""
    grid = [[(" ", SKY)] * WIDTH for _ in range(HEIGHT)]
    left = seconds_left(t)
    party = left == 0

    stamp(grid, 4, 1, ["  ▄██▀", " ███", " ███", "  ▀██▄"], MOON)
    tower(grid, left, party, t)
    village(grid)
    if party:
        fireworks(grid, t)

    rng = random.Random(16)
    for i in range(75):
        x, y, speed = rng.randrange(WIDTH), rng.uniform(0, GROUND), rng.uniform(0.8, 2.6)
        col = (x + round(math.sin(t + i))) % WIDTH
        row = int(y + t * speed) % GROUND
        clock = MID - 8 <= col <= MID + 8 and 4 <= row
        if grid[row][col][0] == " " and not clock:
            put(grid, col, row, "*" if speed > 2 else "·" if speed < 1.4 else "•",
                SNOW if speed > 1.4 else STAR)

    put(grid, 0, GROUND, "▁▂▂▃▂▁▁▂▃▃▂▂▁▂▃▂▁▁▂▂▃▅▅▅▅▅▅▅▅▅▅▅▅▅▅▅▃▂▁▁▂▃▂▂▁▂▃▃▂▁▁▂▂▃▂▁▁▂▂▁", SNOW)
    if party:
        words = "★  MIDNIGHT!  DING DONG!  ★"
    else:
        words = f"{left} second{'' if left == 1 else 's'} to midnight"
    put(grid, MID - len(words) // 2, 17, words, GOLD)
    return grid


def to_ansi(grid):
    """Turn a grid into colour text lines, one night-blue row each."""
    lines = []
    for row in grid:
        out, last = [f"\033[48;5;{SKY}m"], None
        for ch, colour in row:
            if colour != last:
                out.append(f"\033[38;5;{colour}m")
                last = colour
            out.append(ch)
        lines.append("".join(out) + "\033[0m")
    return lines


def animate():
    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    began = time.monotonic()
    size = None
    try:
        sys.stdout.write("\033[?1049h\033[?25l")
        while True:
            now = shutil.get_terminal_size()
            if now != size:
                size = now
                sys.stdout.write("\033[0m\033[2J")
            if size.columns < WIDTH or size.lines < HEIGHT:
                frame = "Please make the window 60x18."[:size.columns]
            else:
                frame = "\r\n".join(to_ansi(render(time.monotonic() - began)))
            sys.stdout.write("\033[H" + frame)
            sys.stdout.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[0m\033[?25h\033[?1049l")
        sys.stdout.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(to_ansi(render(START - 10))))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
