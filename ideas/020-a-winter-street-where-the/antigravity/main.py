#!/usr/bin/env python3
"""A winter street where the lamps switch on one after another."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import random
import sys
import time

WIDTH = 60
HEIGHT = 18

# 256-color ANSI helpers for rich winter blues and warm golden lamp glow.
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"


def fg(color_code: int) -> str:
    """Return an ANSI 256-color foreground escape sequence."""
    return f"\x1b[38;5;{color_code}m"


def bg(color_code: int) -> str:
    """Return an ANSI 256-color background escape sequence."""
    return f"\x1b[48;5;{color_code}m"


# Palette (256-color indices)
C_SKY_STAR = fg(253)
C_STAR_DIM = fg(60)
C_MOON = fg(229)
C_SNOW_AIR = fg(195)
C_SNOW_WARM = fg(229)
C_SNOW_GROUND = fg(255)
C_SNOW_SHADOW = fg(110)
C_ROOF_SNOW = fg(254)
C_HOUSE_WALL = fg(240)
C_HOUSE_DARK = fg(236)
C_DOOR = fg(94)
C_TREE = fg(29)
C_TREE_SNOW = fg(159)
C_TRUNK = fg(94)
C_SMOKE = fg(248)
C_POST_OFF = fg(242)
C_POST_ON = fg(179)
C_LANTERN_OFF = fg(244)
C_SPARK = fg(214)
C_WARM_CORE = fg(226)
C_WARM_MID = fg(220)
C_WARM_SOFT = fg(178)
C_WARM_POOL = fg(221)
C_WIN_OFF = fg(24)
C_WIN_ON = fg(220)
C_STREET = fg(60)
C_CURB = fg(146)
C_HUD = fg(153)
C_HUD_ACCENT = fg(221)

LAMP_XS = (6, 18, 30, 42, 54)
LAMP_INTERVAL_FRAMES = 14
HOLD_LIT_FRAMES = 32
CYCLE_FRAMES = LAMP_INTERVAL_FRAMES * len(LAMP_XS) + HOLD_LIT_FRAMES + 10


@dataclass
class Snowflake:
    """A single drifting snowflake in the winter street scene."""

    x: float
    y: float
    speed_y: float
    drift_phase: float
    char: str


@dataclass(frozen=True)
class Cell:
    """A single character cell with optional ANSI foreground color."""

    char: str = " "
    color: str = ""


def make_snowflakes(count: int = 34, seed: int = 2026) -> list[Snowflake]:
    """Create a deterministic list of snowflakes distributed across the sky."""
    rng = random.Random(seed)
    chars = ("*", "·", "·", "+", "·")
    flakes: list[Snowflake] = []
    for _ in range(count):
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 3),
                speed_y=rng.uniform(0.18, 0.42),
                drift_phase=rng.uniform(0, math.tau),
                char=rng.choice(chars),
            )
        )
    return flakes


def step_snowflakes(flakes: list[Snowflake], frame: int) -> None:
    """Advance snowflake positions by one animation frame."""
    for flake in flakes:
        flake.y += flake.speed_y
        flake.x += 0.16 * math.sin(frame * 0.14 + flake.drift_phase)
        if flake.x < 0:
            flake.x += WIDTH
        elif flake.x >= WIDTH:
            flake.x -= WIDTH
        if flake.y >= HEIGHT - 2:
            flake.y = 0.0


def lamp_levels(frame: int, all_on: bool = False) -> list[float]:
    """Compute illumination level [0.0, 1.0] for each streetlamp at a given frame."""
    if all_on:
        return [1.0] * len(LAMP_XS)

    phase = frame % CYCLE_FRAMES
    levels: list[float] = []
    fade_start = LAMP_INTERVAL_FRAMES * len(LAMP_XS) + HOLD_LIT_FRAMES
    for idx in range(len(LAMP_XS)):
        on_frame = idx * LAMP_INTERVAL_FRAMES + 4
        if phase < on_frame:
            levels.append(0.0)
        elif phase >= fade_start:
            # Gentle end-of-night dim before the next cycle begins
            t = (phase - fade_start) / max(1, CYCLE_FRAMES - fade_start)
            levels.append(max(0.0, 1.0 - t * 1.4))
        else:
            elapsed = phase - on_frame
            if elapsed == 0:
                levels.append(0.25)
            elif elapsed == 1:
                levels.append(0.55)
            elif elapsed == 2:
                levels.append(0.35)
            elif elapsed == 3:
                levels.append(0.8)
            else:
                levels.append(1.0)
    return levels


def _put(grid: list[list[Cell]], x: int, y: int, text: str, color: str = "") -> None:
    """Draw a string horizontally onto the grid, clipped to screen bounds."""
    if not (0 <= y < HEIGHT):
        return
    for offset, ch in enumerate(text):
        px = x + offset
        if 0 <= px < WIDTH:
            grid[y][px] = Cell(ch, color)


def _draw_sky(grid: list[list[Cell]], frame: int) -> None:
    """Draw stars and a crescent moon in the upper sky."""
    stars = (
        (3, 1), (11, 0), (16, 2), (23, 1), (34, 0),
        (39, 1), (46, 2), (57, 1), (8, 2), (26, 0),
    )
    for idx, (sx, sy) in enumerate(stars):
        twinkle = (frame + idx * 3) % 12
        if twinkle < 3:
            _put(grid, sx, sy, "✦", C_SKY_STAR)
        elif twinkle < 8:
            _put(grid, sx, sy, "·", C_SKY_STAR)
        else:
            _put(grid, sx, sy, "·", C_STAR_DIM)

    # Crescent moon in upper right
    _put(grid, 53, 0, "▄▀", C_MOON)
    _put(grid, 52, 1, "█", C_MOON)
    _put(grid, 53, 2, "▀▄", C_MOON)


def _draw_houses_and_trees(
    grid: list[list[Cell]], levels: list[float], frame: int
) -> None:
    """Draw snow-topped houses, warm windows, chimney smoke, and pine trees."""
    # Left cottage (x=1..11), warms up when lamp 0 turns on
    win1_color = C_WIN_ON if levels[0] >= 0.8 else C_WIN_OFF
    _put(grid, 3, 4, "▄", C_HOUSE_DARK)
    _put(grid, 2, 5, "╱", C_ROOF_SNOW)
    _put(grid, 3, 5, "▀▀▀▀▀▀▀", C_ROOF_SNOW)
    _put(grid, 10, 5, "╲", C_ROOF_SNOW)
    _put(grid, 1, 6, "╱", C_ROOF_SNOW)
    _put(grid, 2, 6, "▄▄▄▄▄▄▄▄▄", C_ROOF_SNOW)
    _put(grid, 11, 6, "╲", C_ROOF_SNOW)
    for row in range(7, 13):
        _put(grid, 2, row, "│", C_HOUSE_WALL)
        _put(grid, 3, row, "       ", C_HOUSE_DARK)
        _put(grid, 10, row, "│", C_HOUSE_WALL)
    _put(grid, 8, 8, "▓▓", win1_color)
    _put(grid, 8, 9, "▓▓", win1_color)
    _put(grid, 3, 10, "┌┐", C_DOOR)
    _put(grid, 3, 11, "││", C_DOOR)
    _put(grid, 3, 12, "││", C_DOOR)

    # Center townhouse (x=20..28), warms up when lamp 2 turns on
    win2_color = C_WIN_ON if levels[2] >= 0.8 else C_WIN_OFF
    _put(grid, 26, 3, "▄", C_HOUSE_DARK)
    _put(grid, 21, 4, "╱", C_ROOF_SNOW)
    _put(grid, 22, 4, "▀▀▀▀▀▀", C_ROOF_SNOW)
    _put(grid, 28, 4, "╲", C_ROOF_SNOW)
    _put(grid, 20, 5, "╱", C_ROOF_SNOW)
    _put(grid, 21, 5, "▄▄▄▄▄▄▄▄", C_ROOF_SNOW)
    _put(grid, 29, 5, "╲", C_ROOF_SNOW)
    for row in range(6, 13):
        _put(grid, 21, row, "│", C_HOUSE_WALL)
        _put(grid, 22, row, "      ", C_HOUSE_DARK)
        _put(grid, 28, row, "│", C_HOUSE_WALL)
    _put(grid, 23, 7, "▓▓", win2_color)
    _put(grid, 26, 7, "▓", win2_color)
    _put(grid, 25, 10, "▓▓", win2_color)
    _put(grid, 22, 10, "┌┐", C_DOOR)
    _put(grid, 22, 11, "││", C_DOOR)
    _put(grid, 22, 12, "││", C_DOOR)

    # Right chalet (x=44..52), warms up when lamp 3 turns on
    win3_color = C_WIN_ON if levels[3] >= 0.8 else C_WIN_OFF
    _put(grid, 49, 4, "▄", C_HOUSE_DARK)
    _put(grid, 45, 5, "╱", C_ROOF_SNOW)
    _put(grid, 46, 5, "▀▀▀▀▀", C_ROOF_SNOW)
    _put(grid, 51, 5, "╲", C_ROOF_SNOW)
    _put(grid, 44, 6, "╱", C_ROOF_SNOW)
    _put(grid, 45, 6, "▄▄▄▄▄▄▄", C_ROOF_SNOW)
    _put(grid, 52, 6, "╲", C_ROOF_SNOW)
    for row in range(7, 13):
        _put(grid, 45, row, "│", C_HOUSE_WALL)
        _put(grid, 46, row, "     ", C_HOUSE_DARK)
        _put(grid, 51, row, "│", C_HOUSE_WALL)
    _put(grid, 46, 8, "▓▓", win3_color)
    _put(grid, 49, 8, "▓", win3_color)
    _put(grid, 47, 10, "┌┐", C_DOOR)
    _put(grid, 47, 11, "││", C_DOOR)
    _put(grid, 47, 12, "││", C_DOOR)

    # Gentle chimney smoke puffs
    for cx, base_y in ((3, 3), (26, 2), (49, 3)):
        drift = (frame // 3) % 2
        _put(grid, cx + drift, base_y, "~", C_SMOKE)
        _put(grid, cx + 1 - drift, base_y - 1, "°", C_SMOKE)

    # Snow-dusted pine trees between buildings
    for tx in (14, 35, 57):
        _put(grid, tx, 8, "▲", C_TREE_SNOW)
        _put(grid, tx - 1, 9, "╱▲╲", C_TREE)
        _put(grid, tx, 9, "▲", C_TREE_SNOW)
        _put(grid, tx - 1, 10, "╱█╲", C_TREE)
        _put(grid, tx - 2, 11, "╱███╲", C_TREE)
        _put(grid, tx, 12, "│", C_TRUNK)


def _draw_ground(grid: list[list[Cell]]) -> None:
    """Draw the snowy sidewalk, curb, street, and foreground snowbank."""
    _put(grid, 0, 13, "═" * WIDTH, C_CURB)
    _put(grid, 0, 14, "·  ~   ·    ~    ·   ~    ·    ~    ·   ~   ·   ~    ·   ~  ", C_STREET)
    _put(grid, 0, 15, "   ·      ~    ·      ~      ·      ~      ·      ~     ·   ", C_SNOW_SHADOW)
    _put(grid, 0, 16, "▂▃▄▃▂▁▂▃▄▅▄▃▂▁▂▃▄▃▂▁▂▃▄▅▄▃▂▁▂▃▄▃▂▁▂▃▄▅▄▃▂▁▂▃▄▃▂▁▂▃▄▅▄▃▂▁▂▃▄▂", C_SNOW_GROUND)


def _draw_lamp_and_glow(grid: list[list[Cell]], x: int, level: float) -> None:
    """Draw one vintage streetlamp and its warm golden light cone."""
    # Draw light cone first so the lamp post renders cleanly on top.
    if level >= 0.4:
        cone_rows = (
            (8, 2, "·", C_WARM_MID),
            (9, 2, "░", C_WARM_SOFT),
            (10, 3, "░", C_WARM_SOFT),
            (11, 3, "·", C_WARM_SOFT),
            (12, 4, "·", C_WARM_SOFT),
        )
        max_row = 12 if level >= 0.8 else 10
        for row, radius, ch, color in cone_rows:
            if row > max_row:
                continue
            for dx in range(-radius, radius + 1):
                px = x + dx
                if 0 <= px < WIDTH and grid[row][px].char == " ":
                    _put(grid, px, row, ch, color)

    # Warm pool of light on the sidewalk and street snow
    if level >= 0.7:
        pool_radius = 4 if level >= 0.95 else 2
        for dx in range(-pool_radius, pool_radius + 1):
            px = x + dx
            if 0 <= px < WIDTH:
                _put(grid, px, 13, "═", C_WARM_POOL)
                if abs(dx) <= pool_radius - 1:
                    _put(grid, px, 14, "░", C_WARM_SOFT)

    # Lamp post and lantern frame
    post_color = C_POST_ON if level >= 0.5 else C_POST_OFF
    frame_color = C_WARM_MID if level >= 0.7 else C_LANTERN_OFF

    _put(grid, x - 1, 7, "╭─╮", frame_color)
    _put(grid, x - 1, 8, "│", frame_color)
    _put(grid, x + 1, 8, "│", frame_color)
    _put(grid, x - 1, 9, "╰┬╯", post_color)
    for row in (10, 11, 12):
        _put(grid, x, row, "│", post_color)
    _put(grid, x, 13, "┴", post_color)

    # Lantern bulb state
    if level <= 0.05:
        _put(grid, x, 8, "·", C_LANTERN_OFF)
    elif level < 0.45:
        _put(grid, x, 8, "+", C_SPARK)
    elif level < 0.85:
        _put(grid, x, 8, "✦", C_WARM_MID)
    else:
        _put(grid, x, 8, "♦", C_WARM_CORE)


def _draw_snowflakes(
    grid: list[list[Cell]], flakes: list[Snowflake], levels: list[float]
) -> None:
    """Overlay falling snowflakes; flakes near lit lamps glow warm gold."""
    for flake in flakes:
        ix = int(flake.x) % WIDTH
        iy = int(flake.y)
        if not (0 <= iy < HEIGHT - 2):
            continue
        if grid[iy][ix].char not in (" ", "·", "░"):
            continue
        near_lit = any(
            lvl >= 0.7 and abs(ix - lx) <= 4 and 7 <= iy <= 14
            for lx, lvl in zip(LAMP_XS, levels)
        )
        color = C_SNOW_WARM if near_lit else C_SNOW_AIR
        _put(grid, ix, iy, flake.char, color)


def _draw_status(grid: list[list[Cell]], levels: list[float], once: bool) -> None:
    """Draw the bottom status line within 60 columns."""
    lit_count = sum(1 for lvl in levels if lvl >= 0.7)
    total = len(LAMP_XS)
    hint = "All lamps lit" if once else "Ctrl+C to quit"
    bar = f"  * Winter Street  |  Lamps lit: {lit_count}/{total}  |  {hint}"
    _put(grid, 0, HEIGHT - 1, bar[:WIDTH].ljust(WIDTH), C_HUD)
    # Highlight the lit count in warm gold
    count_str = f"{lit_count}/{total}"
    pos = bar.find(count_str)
    if pos >= 0:
        _put(grid, pos, HEIGHT - 1, count_str, C_HUD_ACCENT)


def render_frame(
    frame: int, flakes: list[Snowflake], all_on: bool = False
) -> str:
    """Render a single 60x18 ANSI-colored frame as a newline-joined string."""
    grid: list[list[Cell]] = [[Cell() for _ in range(WIDTH)] for _ in range(HEIGHT)]
    levels = lamp_levels(frame, all_on=all_on)

    _draw_sky(grid, frame)
    _draw_houses_and_trees(grid, levels, frame)
    _draw_ground(grid)
    for lx, lvl in zip(LAMP_XS, levels):
        _draw_lamp_and_glow(grid, lx, lvl)
    _draw_snowflakes(grid, flakes, levels)
    _draw_status(grid, levels, once=all_on)

    lines: list[str] = []
    for row in grid:
        parts: list[str] = []
        last_color = ""
        for cell in row:
            if cell.color != last_color:
                parts.append(cell.color if cell.color else RESET)
                last_color = cell.color
            parts.append(cell.char)
        if last_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def run_once() -> None:
    """Print one finished picture in color and return immediately."""
    flakes = make_snowflakes()
    for step in range(18):
        step_snowflakes(flakes, step)
    print(render_frame(frame=18, flakes=flakes, all_on=True))


def run_animation(fps: float = 10.0, max_frames: int | None = None) -> None:
    """Run the continuous winter street animation until Ctrl+C."""
    flakes = make_snowflakes()
    delay = 1.0 / fps
    frame = 0

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while max_frames is None or frame < max_frames:
            output = render_frame(frame=frame, flakes=flakes, all_on=False)
            sys.stdout.write(HOME_CURSOR + output)
            sys.stdout.flush()
            step_snowflakes(flakes, frame)
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A winter street where the lamps switch on one after another."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the winter street program."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
