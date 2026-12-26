#!/usr/bin/env python3
"""A cozy terminal animation: a cat asleep on a warm radiator while snow falls outside."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI color helpers (256-color palette for wide terminal support)
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
CLEAR_SCREEN = "\x1b[2J"
HOME = "\x1b[H"


def fg(code: int) -> str:
    return f"\x1b[38;5;{code}m"


def bg(code: int) -> str:
    return f"\x1b[48;5;{code}m"


def fg_bg(fg_code: int, bg_code: int) -> str:
    return f"\x1b[38;5;{fg_code};48;5;{bg_code}m"


# Color palette
C_WALL_BG = 235       # warm dark charcoal room wall
C_WALL_FG = 239       # subtle wallpaper texture
C_FRAME = 94          # warm oak window frame
C_FRAME_HI = 137      # lighter wood highlight
C_SKY_BG = 17         # deep winter night blue
C_MOON = 229          # pale warm moon
C_STAR = 189          # soft starlight
C_SNOW = 255          # crisp white snow
C_SNOW_DIM = 153      # distant icy blue-white snow
C_PINE = 22           # dark winter pine
C_PINE_SNOW = 195     # snow-dusted pine tips
C_CAT_FUR = 215       # warm ginger/orange tabby
C_CAT_STRIPE = 166    # darker ginger stripes / ears
C_CAT_NOSE = 210      # soft pink nose
C_CAT_EYE = 223       # closed eyelid / cream face
C_ZZZ = 183           # soft lavender sleep zzz
C_RAD_TOP = 223       # warm cream radiator top
C_RAD_BODY = 179      # warm golden-cream cast iron
C_RAD_GLOW = 208      # warm orange inner heat glow
C_RAD_SHADOW = 130    # radiator shadow / pipe
C_HEAT = 216          # gentle rising heat shimmer
C_FLOOR = 58          # warm wooden floor
C_BLANKET = 131       # cozy burgundy/rose blanket under cat
C_CURTAIN = 88        # warm deep red curtains
C_CURTAIN_HI = 131    # curtain highlight fold

WINDOW_LEFT = 5
WINDOW_RIGHT = 54     # inclusive, width 50 (5..54)
WINDOW_MID_X = 29
WINDOW_TOP = 0
WINDOW_MID_Y = 4
WINDOW_SILL_Y = 9


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    drift: float
    phase: float
    char: str
    bright: bool


def create_snowflakes(seed: int = 42, count: int = 26) -> list[Snowflake]:
    """Create deterministic initial snowflakes inside the window bounds."""
    rng = random.Random(seed)
    chars = ["*", "·", ".", "+", "❄"]
    weights = [0.28, 0.32, 0.22, 0.10, 0.08]
    flakes: list[Snowflake] = []
    for i in range(count):
        x = rng.uniform(WINDOW_LEFT + 1, WINDOW_RIGHT - 1)
        y = rng.uniform(WINDOW_TOP + 1, WINDOW_SILL_Y - 1)
        speed = rng.uniform(0.18, 0.45)
        drift = rng.uniform(-0.12, 0.12)
        phase = rng.uniform(0, math.tau)
        char = rng.choices(chars, weights=weights, k=1)[0]
        bright = (i % 3 != 0)
        flakes.append(Snowflake(x=x, y=y, speed=speed, drift=drift, phase=phase, char=char, bright=bright))
    return flakes


def advance_snowflakes(flakes: list[Snowflake], tick: int, rng: random.Random) -> None:
    """Move snowflakes downward with gentle wind sway, wrapping at the sill."""
    for flake in flakes:
        flake.y += flake.speed
        flake.x += flake.drift + 0.08 * math.sin(tick * 0.15 + flake.phase)
        if flake.y >= WINDOW_SILL_Y:
            flake.y = WINDOW_TOP + 1.0 + rng.uniform(0.0, 0.5)
            flake.x = rng.uniform(WINDOW_LEFT + 1, WINDOW_RIGHT - 1)
        if flake.x <= WINDOW_LEFT + 1:
            flake.x = WINDOW_RIGHT - 2.0
        elif flake.x >= WINDOW_RIGHT - 1:
            flake.x = WINDOW_LEFT + 2.0


def new_canvas() -> list[list[tuple[str, int, int]]]:
    """Return a WIDTH x HEIGHT grid of (char, fg_color, bg_color)."""
    grid: list[list[tuple[str, int, int]]] = []
    for y in range(HEIGHT):
        row: list[tuple[str, int, int]] = []
        for x in range(WIDTH):
            ch = "·" if (x % 6 == 2 and y % 3 == 1) else " "
            row.append((ch, C_WALL_FG, C_WALL_BG))
        grid.append(row)
    return grid


def put_str(
    grid: list[list[tuple[str, int, int]]],
    x: int,
    y: int,
    text: str,
    fg_color: int,
    bg_color: int | None = None,
) -> None:
    """Draw text onto grid at (x, y), clipping cleanly to canvas bounds."""
    if not (0 <= y < HEIGHT):
        return
    for i, ch in enumerate(text):
        px = x + i
        if 0 <= px < WIDTH:
            cur_bg = bg_color if bg_color is not None else grid[y][px][2]
            grid[y][px] = (ch, fg_color, cur_bg)


def draw_window_scene(
    grid: list[list[tuple[str, int, int]]],
    flakes: list[Snowflake],
    tick: int,
) -> None:
    """Draw the winter night sky, moon, pine trees, snow, and wooden window frame."""
    # Fill sky interior
    for y in range(WINDOW_TOP + 1, WINDOW_SILL_Y):
        for x in range(WINDOW_LEFT + 1, WINDOW_RIGHT):
            grid[y][x] = (" ", C_STAR, C_SKY_BG)

    # Stars (twinkle gently)
    stars = [(9, 2), (14, 1), (22, 3), (34, 2), (40, 1), (46, 3), (18, 2)]
    for idx, (sx, sy) in enumerate(stars):
        twinkle = (tick // 4 + idx) % 5 == 0
        ch = "+" if twinkle else "."
        color = C_MOON if twinkle else C_STAR
        put_str(grid, sx, sy, ch, color, C_SKY_BG)

    # Crescent moon in upper-right pane
    put_str(grid, 48, 1, "☾", C_MOON, C_SKY_BG)

    # Distant snow-dusted hills & pine trees on bottom of window (rows 6..8)
    # Draw falling snowflakes first so trees & sill stay crisp
    for flake in flakes:
        fx = int(round(flake.x))
        fy = int(round(flake.y))
        if (
            WINDOW_LEFT < fx < WINDOW_RIGHT
            and WINDOW_TOP < fy < WINDOW_SILL_Y
            and fx != WINDOW_MID_X
            and fy != WINDOW_MID_Y
        ):
            color = C_SNOW if flake.bright else C_SNOW_DIM
            grid[fy][fx] = (flake.char, color, C_SKY_BG)

    # Pine trees
    put_str(grid, 8, 6, "▲", C_SNOW, C_SKY_BG)
    put_str(grid, 7, 7, "/▲\\", C_PINE, C_SKY_BG)
    put_str(grid, 8, 7, "▲", C_PINE_SNOW, C_SKY_BG)
    put_str(grid, 6, 8, "/███\\", C_PINE, C_SKY_BG)

    put_str(grid, 14, 7, "▲", C_PINE_SNOW, C_SKY_BG)
    put_str(grid, 13, 8, "/█\\", C_PINE, C_SKY_BG)

    put_str(grid, 42, 6, "▲", C_SNOW, C_SKY_BG)
    put_str(grid, 41, 7, "/▲\\", C_PINE, C_SKY_BG)
    put_str(grid, 42, 7, "▲", C_PINE_SNOW, C_SKY_BG)
    put_str(grid, 40, 8, "/███\\", C_PINE, C_SKY_BG)

    # Snow drift along bottom of window panes
    for x in range(WINDOW_LEFT + 1, WINDOW_RIGHT):
        if x != WINDOW_MID_X and grid[8][x][0] == " ":
            grid[8][x] = ("▁", C_SNOW, C_SKY_BG)

    # Wooden window frame
    inner_left = WINDOW_MID_X - WINDOW_LEFT - 1
    inner_right = WINDOW_RIGHT - WINDOW_MID_X - 1
    top_bar = "╔" + "═" * inner_left + "╤" + "═" * inner_right + "╗"
    mid_bar = "╟" + "─" * inner_left + "┼" + "─" * inner_right + "╢"
    sill_bar = "╚" + "═" * inner_left + "╧" + "═" * inner_right + "╝"

    put_str(grid, WINDOW_LEFT, WINDOW_TOP, top_bar, C_FRAME, C_WALL_BG)
    for y in range(WINDOW_TOP + 1, WINDOW_SILL_Y):
        put_str(grid, WINDOW_LEFT, y, "║", C_FRAME, C_WALL_BG)
        put_str(grid, WINDOW_MID_X, y, "│", C_FRAME_HI, C_SKY_BG)
        put_str(grid, WINDOW_RIGHT, y, "║", C_FRAME, C_WALL_BG)
    put_str(grid, WINDOW_LEFT, WINDOW_MID_Y, mid_bar, C_FRAME_HI, C_SKY_BG)
    put_str(grid, WINDOW_LEFT, WINDOW_MID_Y, "╟", C_FRAME, C_WALL_BG)
    put_str(grid, WINDOW_RIGHT, WINDOW_MID_Y, "╢", C_FRAME, C_WALL_BG)

    # Extended cozy window sill
    put_str(grid, WINDOW_LEFT - 1, WINDOW_SILL_Y, "═" + sill_bar + "═", C_FRAME_HI, C_WALL_BG)

    # Cozy curtains framing the window
    for y in range(WINDOW_TOP, WINDOW_SILL_Y):
        put_str(grid, 2, y, "▐", C_CURTAIN, C_WALL_BG)
        put_str(grid, 3, y, "▓", C_CURTAIN_HI, C_WALL_BG)
        put_str(grid, 4, y, "░", C_CURTAIN, C_WALL_BG)
        put_str(grid, 55, y, "░", C_CURTAIN, C_WALL_BG)
        put_str(grid, 56, y, "▓", C_CURTAIN_HI, C_WALL_BG)
        put_str(grid, 57, y, "▌", C_CURTAIN, C_WALL_BG)


def draw_radiator(grid: list[list[tuple[str, int, int]]], tick: int) -> None:
    """Draw the warm cast-iron radiator and rising heat shimmer."""
    rad_left = 10
    rad_right = 49  # width 40
    # Top rail of radiator (row 13)
    put_str(grid, rad_left, 13, "╔" + "═" * (rad_right - rad_left - 1) + "╗", C_RAD_TOP, C_WALL_BG)

    # Cozy folded blanket on top of radiator (row 12-13)
    put_str(grid, 17, 13, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", C_BLANKET, C_WALL_BG)

    # Cast-iron ribs (rows 14..15) with warm inner glow
    glow_shift = (tick // 3) % 2
    for row in (14, 15):
        put_str(grid, rad_left, row, "║", C_RAD_BODY, C_WALL_BG)
        for x in range(rad_left + 1, rad_right):
            rel = x - (rad_left + 1)
            if rel % 3 == 0:
                grid[row][x] = ("▐", C_RAD_BODY, C_WALL_BG)
            elif rel % 3 == 1:
                grid[row][x] = ("█", C_RAD_BODY, C_WALL_BG)
            else:
                glow_ch = "▒" if (rel // 3 + row + glow_shift) % 2 == 0 else "░"
                grid[row][x] = (glow_ch, C_RAD_GLOW, C_WALL_BG)
        put_str(grid, rad_right, row, "║", C_RAD_BODY, C_WALL_BG)

    # Side pipe & valve
    put_str(grid, rad_right + 1, 14, "═╗", C_RAD_SHADOW, C_WALL_BG)
    put_str(grid, rad_right + 2, 15, "║", C_RAD_SHADOW, C_WALL_BG)
    put_str(grid, rad_right + 2, 16, "╨", C_RAD_SHADOW, C_WALL_BG)

    # Bottom rail & feet (row 16)
    bottom = "╚══╩" + "═" * (rad_right - rad_left - 7) + "╩══╝"
    put_str(grid, rad_left, 16, bottom, C_RAD_BODY, C_WALL_BG)
    put_str(grid, rad_right + 1, 16, " ", C_WALL_BG, C_WALL_BG)

    # Gentle rising heat waves beside the cat (rows 10..12)
    wave_chars = ["~", "∼", "·"]
    for idx, hx in enumerate((12, 15, 42, 46)):
        hy = 12 - ((tick // 2 + idx) % 3)
        wch = wave_chars[(tick + idx) % len(wave_chars)]
        put_str(grid, hx, hy, wch, C_HEAT, C_WALL_BG)


def draw_sleeping_cat(grid: list[list[tuple[str, int, int]]], tick: int) -> None:
    """Draw a curled-up sleeping cat with gentle breathing and floating Zzz."""
    # Breathing cycle: subtle back expansion every ~1.2s
    inhale = (tick // 4) % 4 in (1, 2)
    tail_twitch = (tick // 6) % 5 == 0

    # Cat head & ears (row 10)
    put_str(grid, 20, 10, "/\\_/\\", C_CAT_STRIPE, C_WALL_BG)

    # Cat face & back (row 11)
    put_str(grid, 19, 11, "(", C_CAT_FUR, C_WALL_BG)
    put_str(grid, 20, 11, "˘", C_CAT_EYE, C_WALL_BG)
    put_str(grid, 21, 11, ".", C_CAT_NOSE, C_WALL_BG)
    put_str(grid, 22, 11, "˘", C_CAT_EYE, C_WALL_BG)
    put_str(grid, 23, 11, ")", C_CAT_FUR, C_WALL_BG)
    back_top = "⌒⌒⌒⌒⌒⌒" if inhale else "______"
    put_str(grid, 24, 11, back_top, C_CAT_FUR, C_WALL_BG)
    put_str(grid, 30, 11, "\\", C_CAT_STRIPE, C_WALL_BG)

    # Curled body & tail (row 12)
    put_str(grid, 18, 12, "(", C_CAT_FUR, C_WALL_BG)
    put_str(grid, 19, 12, '  "   ~   ~  ', C_CAT_FUR, C_WALL_BG)
    put_str(grid, 25, 12, "~", C_CAT_STRIPE, C_WALL_BG)
    put_str(grid, 29, 12, "~", C_CAT_STRIPE, C_WALL_BG)
    tail = ")~~)" if tail_twitch else ")~~╯"
    put_str(grid, 32, 12, tail, C_CAT_STRIPE, C_WALL_BG)

    # Floating sleep "z z Z" in open space above the cat's back (row 10)
    z_step = (tick // 3) % 4
    z_positions = [
        (27, 10, "z"),
        (29, 10, "z"),
        (31, 10, "Z"),
    ]
    for i, (zx, zy, zch) in enumerate(z_positions):
        if i <= z_step or tick == 0:
            bg_col = grid[zy][zx][2]
            put_str(grid, zx, zy, zch, C_ZZZ, bg_col)


def draw_floor(grid: list[list[tuple[str, int, int]]]) -> None:
    """Draw the cozy wooden floorboards along the bottom row."""
    for x in range(WIDTH):
        ch = "┬" if x % 10 == 0 else "─"
        grid[17][x] = (ch, C_FLOOR, C_WALL_BG)


def render_grid(grid: list[list[tuple[str, int, int]]]) -> str:
    """Convert grid to an ANSI-colored string of HEIGHT lines, each WIDTH visible chars."""
    lines: list[str] = []
    for row in grid:
        parts: list[str] = []
        last_fg = -1
        last_bg = -1
        for ch, fg_col, bg_col in row:
            if fg_col != last_fg or bg_col != last_bg:
                parts.append(fg_bg(fg_col, bg_col))
                last_fg = fg_col
                last_bg = bg_col
            parts.append(ch)
        parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def build_frame(flakes: list[Snowflake], tick: int) -> str:
    """Compose a complete 60x18 frame."""
    grid = new_canvas()
    draw_window_scene(grid, flakes, tick)
    draw_radiator(grid, tick)
    draw_sleeping_cat(grid, tick)
    draw_floor(grid)
    return render_grid(grid)


def run_once() -> None:
    """Print one finished 60x18 picture in color and exit."""
    flakes = create_snowflakes(seed=42, count=26)
    frame = build_frame(flakes, tick=0)
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 8.0) -> None:
    """Run the endless cozy animation until Ctrl+C / SIGTERM."""
    running = True

    def handle_stop(signum: int, frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_stop)
    signal.signal(signal.SIGTERM, handle_stop)

    flakes = create_snowflakes(seed=42, count=26)
    rng = random.Random(1234)
    tick = 0
    delay = 1.0 / fps

    sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while running:
            frame = build_frame(flakes, tick)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            advance_snowflakes(flakes, tick, rng)
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A cat asleep on a warm radiator while snow falls outside."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
