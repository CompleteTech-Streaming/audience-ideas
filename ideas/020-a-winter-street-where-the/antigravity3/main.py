"""A winter street where the lamps switch on one after another."""

from __future__ import annotations

import argparse
import random
import signal
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18

# ANSI escape helpers (standard library only, no external deps)
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME = "\033[H"
CLEAR_SCREEN = "\033[2J\033[H"

# 256-color palette for rich, cozy winter contrast
C_SKY = "\033[38;5;24m"        # Deep winter blue
C_STAR = "\033[38;5;229m"      # Soft pale yellow starlight
C_MOON = "\033[38;5;228m"      # Warm cream moon
C_SNOW = "\033[38;5;255m"      # Crisp white snow
C_SNOW_DIM = "\033[38;5;153m"  # Cool icy blue-white snow shadow
C_SMOKE = "\033[38;5;246m"     # Soft grey chimney smoke
C_ROOF = "\033[38;5;195m"      # Frosty snow-covered roof
C_WALL = "\033[38;5;67m"       # Twilight slate house wall
C_WALL_WARM = "\033[38;5;180m" # Warmed wall near lit lamp
C_WOOD = "\033[38;5;130m"      # Cozy timber / door
C_PINE = "\033[38;5;29m"       # Winter evergreen
C_POST = "\033[38;5;240m"      # Cast-iron lamp post
C_POST_LIT = "\033[38;5;248m"  # Lit iron post highlight
C_LAMP_OFF = "\033[38;5;60m"   # Unlit lantern glass
C_LAMP_DIM = "\033[38;5;178m"  # Warming-up amber
C_LAMP_ON = "\033[38;5;220m"   # Bright golden lantern
C_HALO = "\033[38;5;222m"      # Soft golden aura around lit lamp
C_GLOW_HI = "\033[38;5;221m"   # Bright pool of light on snow
C_GLOW_LO = "\033[38;5;179m"   # Outer edge of light pool
C_WIN_ON = "\033[38;5;215m"    # Warm house window
C_WIN_OFF = "\033[38;5;61m"    # Cool dark window
C_ROAD = "\033[38;5;238m"      # Dark winter cobblestone road
C_CURB = "\033[38;5;146m"      # Snowy curb edge

LAMP_XS = (6, 21, 36, 51)


class Cell:
    """A single terminal cell with a character and an ANSI color prefix."""

    __slots__ = ("ch", "color")

    def __init__(self, ch: str = " ", color: str = "") -> None:
        self.ch = ch
        self.color = color


def make_canvas(width: int = WIDTH, height: int = HEIGHT) -> list[list[Cell]]:
    """Create a blank 2D canvas of Cells."""
    return [[Cell() for _ in range(width)] for _ in range(height)]


def put_str(
    canvas: list[list[Cell]], x: int, y: int, text: str, color: str = ""
) -> None:
    """Draw a string onto the canvas, clipping safely to canvas bounds."""
    height = len(canvas)
    if y < 0 or y >= height:
        return
    width = len(canvas[y])
    for i, ch in enumerate(text):
        cx = x + i
        if 0 <= cx < width:
            canvas[y][cx].ch = ch
            canvas[y][cx].color = color


def draw_sky_and_moon(canvas: list[list[Cell]], tick: int) -> None:
    """Draw twinkling stars and a crescent moon in the upper sky."""
    stars = [
        (3, 1, "*"),
        (14, 0, "·"),
        (19, 2, "*"),
        (28, 1, "·"),
        (34, 0, "+"),
        (41, 2, "·"),
        (48, 1, "*"),
        (56, 0, "·"),
        (10, 3, "·"),
        (31, 3, "·"),
    ]
    for idx, (sx, sy, ch) in enumerate(stars):
        twinkle = (tick + idx * 3) % 10
        color = C_STAR if twinkle < 7 else C_SKY
        put_str(canvas, sx, sy, ch, color)

    # Crescent moon at top-right
    put_str(canvas, 54, 0, "▄▀", C_MOON)
    put_str(canvas, 53, 1, "█", C_MOON)
    put_str(canvas, 54, 2, "▀▄", C_MOON)


def draw_smoke(canvas: list[list[Cell]], x: int, top_y: int, tick: int) -> None:
    """Draw gently drifting chimney smoke."""
    for step in range(3):
        drift = ((tick // 3) + step) % 3 - 1
        ch = "~" if step == 0 else ("°" if step == 1 else "·")
        put_str(canvas, x + drift, top_y - step, ch, C_SMOKE)


def draw_houses_and_trees(
    canvas: list[list[Cell]], lamp_levels: Sequence[float], tick: int
) -> None:
    """Draw cozy winter cottages and snow-dusted pines along the street."""
    # Left pine tree (x=0..4), clear of lamp 0 (x=6, halo 4..8)
    put_str(canvas, 2, 8, "^", C_SNOW)
    put_str(canvas, 1, 9, "/^\\", C_PINE)
    put_str(canvas, 0, 10, "/·*·\\", C_PINE)
    put_str(canvas, 0, 11, "/~~~\\", C_PINE)
    put_str(canvas, 2, 12, "│", C_WOOD)

    # Left cottage (x=9..18), between lamp 0 (x=6) and lamp 1 (x=21)
    warm0 = lamp_levels[0] > 0.6 or lamp_levels[1] > 0.6
    wall0 = C_WALL_WARM if warm0 else C_WALL
    draw_smoke(canvas, 11, 3, tick)
    put_str(canvas, 11, 4, "▄", C_WOOD)
    put_str(canvas, 10, 5, "╱──────╲", C_ROOF)
    put_str(canvas, 9, 6, "╱▄▄▄▄▄▄▄▄╲", C_ROOF)
    for row in range(7, 13):
        put_str(canvas, 9, row, "│        │", wall0)
    put_str(canvas, 11, 8, "[▓]", C_WIN_ON)
    put_str(canvas, 15, 8, "[░]", C_WIN_ON if warm0 else C_WIN_OFF)
    put_str(canvas, 12, 10, "╭─╮", C_WOOD)
    put_str(canvas, 12, 11, "│ │", C_WOOD)
    put_str(canvas, 12, 12, "│·│", C_WOOD)

    # Middle townhouse (x=24..33), between lamp 1 (x=21) and lamp 2 (x=36)
    warm_mid = lamp_levels[1] > 0.6 or lamp_levels[2] > 0.6
    wall_mid = C_WALL_WARM if warm_mid else C_WALL
    draw_smoke(canvas, 30, 2, tick + 2)
    put_str(canvas, 30, 3, "▄", C_WOOD)
    put_str(canvas, 25, 4, "╭──────╮", C_ROOF)
    put_str(canvas, 24, 5, "╱▄▄▄▄▄▄▄▄╲", C_ROOF)
    for row in range(6, 13):
        put_str(canvas, 24, row, "│        │", wall_mid)
    put_str(canvas, 26, 7, "[▓]", C_WIN_ON)
    put_str(canvas, 30, 7, "[▓]", C_WIN_ON)
    put_str(canvas, 25, 10, "[░]", C_WIN_ON if warm_mid else C_WIN_OFF)
    put_str(canvas, 29, 10, "╭─╮", C_WOOD)
    put_str(canvas, 29, 11, "│ │", C_WOOD)
    put_str(canvas, 29, 12, "│·│", C_WOOD)

    # Right cottage (x=39..48), between lamp 2 (x=36) and lamp 3 (x=51)
    warm_r = lamp_levels[2] > 0.6 or lamp_levels[3] > 0.6
    wall_r = C_WALL_WARM if warm_r else C_WALL
    put_str(canvas, 40, 5, "╱──────╲", C_ROOF)
    put_str(canvas, 39, 6, "╱▄▄▄▄▄▄▄▄╲", C_ROOF)
    for row in range(7, 13):
        put_str(canvas, 39, row, "│        │", wall_r)
    put_str(canvas, 41, 8, "[▓]", C_WIN_ON)
    put_str(canvas, 45, 8, "[▓]", C_WIN_ON)
    put_str(canvas, 42, 10, "╭─╮", C_WOOD)
    put_str(canvas, 42, 11, "│ │", C_WOOD)
    put_str(canvas, 42, 12, "│·│", C_WOOD)

    # Right pine tree (x=55..59), clear of lamp 3 (x=51, halo 49..53)
    put_str(canvas, 57, 8, "^", C_SNOW)
    put_str(canvas, 56, 9, "/^\\", C_PINE)
    put_str(canvas, 55, 10, "/·*·\\", C_PINE)
    put_str(canvas, 55, 11, "/~~~\\", C_PINE)
    put_str(canvas, 57, 12, "│", C_WOOD)


def draw_street_and_snow(
    canvas: list[list[Cell]], lamp_levels: Sequence[float]
) -> None:
    """Draw the snowy sidewalk, curb, and cobblestone street with lamp light pools."""
    # Row 13: snowy sidewalk base
    put_str(canvas, 0, 13, "▁" * WIDTH, C_SNOW_DIM)
    # Row 14: sidewalk snow with light pools
    put_str(canvas, 0, 14, "░" * WIDTH, C_SNOW_DIM)
    # Row 15: curb
    put_str(canvas, 0, 15, "▀" * WIDTH, C_CURB)
    # Row 16: cobblestone street
    road = "·  ─  ·  ─  " * 5
    put_str(canvas, 0, 16, road[:WIDTH], C_ROAD)
    # Row 17: foreground snowbank
    put_str(canvas, 0, 17, "▄▁▂▁▄▁▂▁" * 7 + "▄▁▂▁", C_SNOW_DIM)

    # Cast warm pools of light beneath each lit lamp
    for lx, level in zip(LAMP_XS, lamp_levels):
        if level <= 0.1:
            continue
        radius = 5 if level >= 0.8 else 3
        for dx in range(-radius, radius + 1):
            cx = lx + dx
            if not (0 <= cx < WIDTH):
                continue
            dist = abs(dx)
            if dist <= 1 and level >= 0.8:
                put_str(canvas, cx, 14, "▓", C_GLOW_HI)
                put_str(canvas, cx, 15, "▀", C_GLOW_HI)
                put_str(canvas, cx, 16, "░", C_GLOW_LO)
            elif dist <= 3:
                put_str(canvas, cx, 14, "▒", C_GLOW_HI if level >= 0.8 else C_GLOW_LO)
                put_str(canvas, cx, 15, "▀", C_GLOW_LO)
                if dist <= 2:
                    put_str(canvas, cx, 16, "·", C_GLOW_LO)
            else:
                put_str(canvas, cx, 14, "░", C_GLOW_LO)


def draw_lamps(canvas: list[list[Cell]], lamp_levels: Sequence[float]) -> None:
    """Draw the four street lamps with their current brightness level (0.0 to 1.0)."""
    for lx, level in zip(LAMP_XS, lamp_levels):
        post_color = C_POST_LIT if level >= 0.8 else C_POST

        # Lantern cap & post
        put_str(canvas, lx - 1, 8, "╭─╮", post_color)
        put_str(canvas, lx - 1, 10, "╰┬╯", post_color)
        put_str(canvas, lx, 11, "│", post_color)
        put_str(canvas, lx, 12, "│", post_color)
        put_str(canvas, lx - 1, 13, "▄█▄", post_color)

        # Lantern glass & halo
        if level >= 0.85:
            put_str(canvas, lx - 1, 9, "│█│", C_LAMP_ON)
            # Soft golden halo around the lit lantern
            put_str(canvas, lx - 2, 8, "·", C_HALO)
            put_str(canvas, lx + 2, 8, "·", C_HALO)
            put_str(canvas, lx - 2, 9, "*", C_HALO)
            put_str(canvas, lx + 2, 9, "*", C_HALO)
        elif level >= 0.35:
            put_str(canvas, lx - 1, 9, "│▓│", C_LAMP_DIM)
            put_str(canvas, lx - 2, 9, "·", C_LAMP_DIM)
            put_str(canvas, lx + 2, 9, "·", C_LAMP_DIM)
        else:
            put_str(canvas, lx - 1, 9, "│░│", C_LAMP_OFF)


def make_snowflakes(count: int = 24, seed: int = 42) -> list[list[int]]:
    """Create deterministic initial snowflake positions [x, y, speed_mod, glyph_idx]."""
    rng = random.Random(seed)
    flakes = []
    for _ in range(count):
        flakes.append(
            [
                rng.randrange(WIDTH),
                rng.randrange(HEIGHT - 1),
                rng.choice((1, 2)),
                rng.randrange(3),
            ]
        )
    return flakes


def draw_snowflakes(
    canvas: list[list[Cell]], flakes: Sequence[Sequence[int]], tick: int
) -> None:
    """Overlay falling snowflakes onto the canvas."""
    glyphs = ("*", "·", "•")
    for x, y, speed_mod, glyph_idx in flakes:
        fx = (x + (tick // 4)) % WIDTH
        fy = (y + (tick // speed_mod)) % (HEIGHT - 1)
        ch = glyphs[glyph_idx]
        # Only place snow on empty sky cells so houses and lamps stay crisp
        existing = canvas[fy][fx]
        if existing.ch == " " and existing.color == "":
            put_str(canvas, fx, fy, ch, C_SNOW)


def compute_lamp_levels(tick: int) -> list[float]:
    """Compute brightness [0.0..1.0] for each of the 4 lamps at a given animation tick.

    Cycle:
      - Ticks 0..7: all off (quiet twilight)
      - Each lamp switches on 10 ticks apart with a brief warm-up flicker
      - Stays lit for 36 ticks, then dims down one by one for the next cycle
    """
    cycle_len = 100
    t = tick % cycle_len
    levels: list[float] = []
    for idx in range(len(LAMP_XS)):
        on_start = 6 + idx * 10
        off_start = 76 + idx * 5
        if t < on_start:
            levels.append(0.0)
        elif t < on_start + 2:
            levels.append(0.45)
        elif t < on_start + 3:
            levels.append(0.25)  # Subtle filament flicker
        elif t < on_start + 5:
            levels.append(0.65)
        elif t < off_start:
            levels.append(1.0)
        elif t < off_start + 3:
            levels.append(0.45)
        else:
            levels.append(0.0)
    return levels


def render_frame(
    tick: int = 0,
    lamp_levels: Sequence[float] | None = None,
    flakes: Sequence[Sequence[int]] | None = None,
) -> str:
    """Render one 60x18 frame as an ANSI-colored string."""
    if lamp_levels is None:
        lamp_levels = compute_lamp_levels(tick)
    if flakes is None:
        flakes = make_snowflakes()

    canvas = make_canvas(WIDTH, HEIGHT)
    draw_sky_and_moon(canvas, tick)
    draw_houses_and_trees(canvas, lamp_levels, tick)
    draw_street_and_snow(canvas, lamp_levels)
    draw_lamps(canvas, lamp_levels)
    draw_snowflakes(canvas, flakes, tick)

    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        last_color = ""
        for cell in row:
            if cell.color != last_color:
                parts.append(cell.color if cell.color else RESET)
                last_color = cell.color
            parts.append(cell.ch)
        if last_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def run_once() -> None:
    """Print one finished picture with all lamps lit and exit."""
    frame = render_frame(tick=12, lamp_levels=[1.0, 1.0, 1.0, 1.0])
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 8.0) -> None:
    """Run the continuous winter street animation until Ctrl+C."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.signal(signal.SIGINT, handle_sigint)
    flakes = make_snowflakes()
    tick = 0
    delay = 1.0 / fps

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while not stop:
            frame = render_frame(tick=tick, flakes=flakes)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A winter street where the lamps switch on one after another."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
