"""A snowman who juggles Christmas ornaments. Ctrl+C to stop."""
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
BALLS = 5
FLIGHT, HOLD = 0.38, 0.12          # shares of one full cycle (two throws)
CYCLE_SECONDS = 3.2
HAND_Y, APEX_Y = 11, 1             # rows of the ornament bodies
CENTRE = 30
ONCE_TIME = 3.408              # a moment with the ornaments well spread

WHITE, SHADE, COAL, CARROT, WOOD = 255, 153, 240, 208, 137
HAT, BAND, SCARF, GOLD, PINE, SNOW = 61, 160, 196, 220, 29, 189
ORNAMENTS = (196, 40, 33, 220, 165)


def ornament_position(index, t):
    """Return (x, y, holder): holder is 'left', 'right' or None in flight."""
    p = (t / CYCLE_SECONDS + index / BALLS) % 1.0
    side = 1                        # 1: the right hand throws first
    if p >= 0.5:
        p, side = p - 0.5, -1
    if p < FLIGHT:
        u = p / FLIGHT
        x = CENTRE + side * (9 - 24 * u)
        y = HAND_Y - (HAND_Y - APEX_Y) * 4 * u * (1 - u)
        return round(x), round(y), None
    u = (p - FLIGHT) / HOLD         # caught outside, carried inwards, low
    x = CENTRE - side * (15 - 6 * u)
    return round(x), HAND_Y, "left" if side == 1 else "right"


def put(grid, x, y, text, colour, background=None):
    """Draw text on the grid. Spaces are see-through; edges are clipped."""
    for i, char in enumerate(text):
        if char != " " and 0 <= y < HEIGHT and 0 <= x + i < WIDTH:
            grid[y][x + i] = (char, colour, background)


def draw_scenery(grid, t):
    for i in range(34):             # falling snow, the same for the same t
        x = (i * 37 + int(math.sin(t + i) * 1.5)) % WIDTH
        y = int(i * 7.3 + t * (1.5 + i % 3 * 0.6)) % (HEIGHT - 1)
        put(grid, x, y, "·" if i % 4 else "*", SNOW if i % 4 else WHITE)
    for left in (1, 50):
        put(grid, left + 4, 10, "★", GOLD)
        for row, half in enumerate((1, 2, 3, 2, 3, 4)):
            put(grid, left + 4 - half, 11 + row,
                "▟" + "█" * (2 * half - 1) + "▙", PINE)
        for n, (dx, dy) in enumerate(((3, 12), (5, 13), (4, 15), (2, 16), (6, 16))):
            lit = (int(t * 2) + n) % 5
            put(grid, left + dx, dy, "•", ORNAMENTS[lit], PINE)
    put(grid, 0, HEIGHT - 1, "▒" * WIDTH, SHADE, WHITE)


def draw_snowman(grid):
    # Hat
    put(grid, 27, 5, "▗▄▄▄▄▖", HAT)
    put(grid, 27, 6, "▐████▌", HAT)
    put(grid, 28, 6, "▀▀▀▀", BAND, HAT)
    put(grid, 25, 7, "▀▀▀▀▀▀▀▀▀▀", HAT)
    # Head
    put(grid, 26, 8, "████████", WHITE)
    put(grid, 25, 9, "▐████████▌", WHITE)
    put(grid, 28, 8, "●", COAL, WHITE)
    put(grid, 31, 8, "●", COAL, WHITE)
    put(grid, 30, 9, "▶▶", CARROT, WHITE)
    # Scarf
    put(grid, 26, 10, "▀▀▀▀▀▀▀▀", SCARF, WHITE)
    put(grid, 32, 11, "█▌", SCARF)
    # Middle and base
    put(grid, 26, 11, "██████", WHITE)
    put(grid, 25, 12, "▐████████▌", WHITE)
    put(grid, 26, 13, "▀██████▀", WHITE, SHADE)
    put(grid, 24, 14, "▟██████████▙", WHITE)
    put(grid, 23, 15, "▐████████████▌", WHITE)
    put(grid, 24, 16, "▜██████████▛", WHITE, SHADE)
    for y in (11, 12, 14):
        put(grid, 29, y, "●", COAL, WHITE)
    put(grid, 32, 12, "▀", SCARF, WHITE)


def draw_arms(grid, positions):
    hands = {"left": (18, HAND_Y + 1), "right": (42, HAND_Y + 1)}
    for x, y, holder in positions:
        if holder:
            hands[holder] = (x, y + 1)     # cup it from below
    for side, shoulder in (("left", 25), ("right", 34)):
        hx, hy = hands[side]
        steps = abs(hx - shoulder)
        for i in range(1, steps):
            put(grid, shoulder + (i if hx > shoulder else -i), hy, "━", WOOD)
        put(grid, hx - 1, hy, "╰━╯", WOOD)


def draw_ornament(grid, x, y, colour):
    put(grid, x, y - 1, "╻", GOLD)
    put(grid, x - 1, y, "▐", colour)
    put(grid, x, y, "✦", WHITE, colour)
    put(grid, x + 1, y, "▌", colour)


def draw_trails(grid, t):
    """Two faint sparks behind each ornament in the air show its path."""
    for i, colour in enumerate(ORNAMENTS):
        for lag in (0.14, 0.07):
            x, y, holder = ornament_position(i, t - lag)
            if not holder and y < HAND_Y - 1:
                put(grid, x, y, "∙", colour)


def frame(t):
    """The whole picture at time t, as rows of (char, colour, background)."""
    grid = [[(" ", None, None)] * WIDTH for _ in range(HEIGHT)]
    draw_scenery(grid, t)
    draw_trails(grid, t)
    draw_snowman(grid)
    positions = [ornament_position(i, t) for i in range(BALLS)]
    draw_arms(grid, positions)
    for colour, (x, y, _) in zip(ORNAMENTS, positions):
        draw_ornament(grid, x, y, colour)
    return grid


def render(grid):
    lines = []
    for row in grid:
        line, last = "", None
        for char, colour, background in row:
            if (colour, background) != last:
                last = (colour, background)
                line += "\x1b[0m"
                if colour is not None:
                    line += f"\x1b[38;5;{colour}m"
                if background is not None:
                    line += f"\x1b[48;5;{background}m"
            line += char
        lines.append(line + "\x1b[0m")
    return "\n".join(lines)


def animate(out):
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    try:
        start = time.monotonic()
        while True:
            out.write("\x1b[H" + render(frame(time.monotonic() - start)))
            out.flush()
            time.sleep(0.05)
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
