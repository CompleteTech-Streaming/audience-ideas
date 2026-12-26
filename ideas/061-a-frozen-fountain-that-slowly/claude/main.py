#!/usr/bin/env python3
"""A frozen fountain that slowly thaws and flows again."""
import argparse
import sys
import time

WIDTH = 60
HEIGHT = 18
CX = 30                 # fountain centre column
SURFACE = 11            # row of the basin's water surface
BASIN_LEFT, BASIN_RIGHT = 6, 53
CYCLE = 30.0            # seconds for one freeze, thaw, flow, refreeze loop
FPS = 8

RESET = "\033[0m"
ICE = "\033[38;5;159m"
ICE_DEEP = "\033[38;5;117m"
WATER = "\033[38;5;39m"
DEEP = "\033[38;5;27m"
SPRAY = "\033[38;5;255m"
RIM = "\033[38;5;180m"
GOLD = "\033[38;5;221m"
DIM = "\033[38;5;245m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR = "\033[2J"
HOME = "\033[H"


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def thaw_level(seconds):
    """0.0 is solid ice, 1.0 is a full flow. Thaws slowly, then freezes again."""
    p = seconds % CYCLE
    if p < 4.0:                      # frozen, holding its breath
        return 0.0
    if p < 16.0:                     # thawing slowly
        return smooth((p - 4.0) / 12.0)
    if p < 23.0:                     # flowing
        return 1.0
    return 1.0 - smooth((p - 23.0) / 7.0)   # settling back to ice


def blank_grid():
    return [[(" ", "")] * WIDTH for _ in range(HEIGHT)]


def put(grid, x, y, ch, color=""):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (ch, color)


def write_centered(grid, y, text, color):
    x0 = (WIDTH - len(text)) // 2
    for i, ch in enumerate(text):
        put(grid, x0 + i, y, ch, color)


def draw_snow(grid, tick):
    for y in range(1, 10):
        for x in range(WIDTH):
            if (x * 31 + y * 17 + (tick // 3) * 7) % 53 == 0:
                put(grid, x, y, "·", DIM)


def draw_basin(grid, level, tick):
    frozen = level < 0.5
    for x in range(BASIN_LEFT, BASIN_RIGHT + 1):
        if frozen:
            put(grid, x, SURFACE, "▒" if (x + tick // 3) % 3 else "░", ICE_DEEP)
            put(grid, x, SURFACE + 1, "░", ICE_DEEP)
        else:
            wave = (x + tick) % 4
            put(grid, x, SURFACE, "~" if wave < 2 else "≈", WATER if wave < 2 else DEEP)
            put(grid, x, SURFACE + 1, "≈", DEEP)
        put(grid, x, SURFACE + 2, "─", RIM)
    for y in (SURFACE, SURFACE + 1):
        put(grid, BASIN_LEFT - 1, y, "│", RIM)
        put(grid, BASIN_RIGHT + 1, y, "│", RIM)
    put(grid, BASIN_LEFT - 1, SURFACE + 2, "╰", RIM)
    put(grid, BASIN_RIGHT + 1, SURFACE + 2, "╯", RIM)


def draw_ice(grid, level, tick):
    height = round((1.0 - level) * 6)
    for k in range(1, height + 1):
        y = SURFACE - k
        half = 2 if k <= 3 else 1
        for dx in range(-half, half + 1):
            put(grid, CX + dx, y, "▲" if k == height else "▓", ICE)
    if height:
        put(grid, CX + 2, SURFACE - 1 - (tick // 5) % height, "*", SPRAY)


def draw_jets(grid, level, tick):
    if level < 0.05:
        return
    peak = 1 + level * 7
    reach = 3 + level * 20
    if level > 0.3:
        for k in range(1, round(peak * 0.8) + 1):
            put(grid, CX, SURFACE - k, "│", WATER)
    for side in (-1, 1):
        # A lower, shorter inner arc gives the jet some body under the outer one.
        for i in range(41):
            s = i / 40
            x = CX + side * round(s * reach * 0.6)
            y = SURFACE - round(4 * peak * 0.6 * s * (1 - s))
            if level >= 0.4 and 0.1 < s < 0.9:
                put(grid, x, y, "·", DEEP)
        for i in range(41):
            s = i / 40
            x = CX + side * round(s * reach)
            y = SURFACE - round(4 * peak * s * (1 - s))
            if level < 0.4:
                put(grid, x, y, "*", ICE)
            else:
                put(grid, x, y, "•", WATER if i % 2 else DEEP)
        top_x = CX + side * round(reach / 2)
        top_y = SURFACE - round(peak)
        for dx in (-1, 0, 1):
            if (tick + side + dx) % 3 == 0:
                put(grid, top_x + dx, top_y - 1, "·", SPRAY)


def caption(level):
    if level < 0.05:
        return "frozen solid... waiting for the sun"
    if level < 0.5:
        return "thawing... drip, drip, drip"
    if level < 0.95:
        return "the water is waking up"
    return "flowing again!"


def render_grid(level, tick):
    grid = blank_grid()
    draw_snow(grid, tick)
    write_centered(grid, 0, "~ THE FROZEN FOUNTAIN ~", GOLD)
    draw_basin(grid, level, tick)
    draw_ice(grid, level, tick)
    draw_jets(grid, level, tick)
    write_centered(grid, 16, caption(level), DIM)
    return grid


def to_lines(grid):
    lines = []
    for row in grid:
        parts = []
        current = ""
        for ch, color in row:
            if color != current:
                parts.append(RESET + color)
                current = color
            parts.append(ch)
        parts.append(RESET)
        lines.append("".join(parts))
    return lines


def render_lines(level, tick):
    return to_lines(render_grid(level, tick))


def animate(out, frames=None, sleep=time.sleep):
    """Draw the fountain until Ctrl+C (or for `frames` frames, if given)."""
    out.write(HIDE_CURSOR + CLEAR)
    n = 0
    try:
        while frames is None or n < frames:
            frame = "\n".join(render_lines(thaw_level(n / FPS), n))
            out.write(HOME + frame)
            out.flush()
            n += 1
            sleep(1.0 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="A frozen fountain that slowly thaws and flows again.")
    parser.add_argument("--once", action="store_true", help="print one finished picture and stop")
    args = parser.parse_args(argv)
    if args.once:
        print("\n".join(render_lines(1.0, 0)))
        return 0
    return animate(sys.stdout)


if __name__ == "__main__":
    sys.exit(main())
