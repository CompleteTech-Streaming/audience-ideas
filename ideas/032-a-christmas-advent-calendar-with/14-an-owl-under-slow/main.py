#!/usr/bin/env python3
"""An owl under slow northern lights (60x18 terminal animation)."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import List, Tuple

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME_CURSOR = "\x1b[H"


def fg256(code: int) -> str:
    """Return ANSI 256-color foreground escape sequence."""
    return f"\x1b[38;5;{code}m"


def bg256(code: int) -> str:
    """Return ANSI 256-color background escape sequence."""
    return f"\x1b[48;5;{code}m"


# Precompute star positions: (x, y, phase, char_a, char_b, color_a, color_b)
STARS: Tuple[Tuple[int, int, float, str, str, int, int], ...] = (
    (3, 1, 0.2, "·", "*", 246, 255),
    (11, 0, 1.4, "*", "·", 253, 244),
    (18, 2, 2.7, "·", "+", 245, 229),
    (25, 0, 0.9, "·", "·", 244, 252),
    (34, 1, 3.5, "*", "·", 254, 245),
    (42, 0, 2.1, "·", "*", 247, 255),
    (51, 2, 4.0, "+", "·", 229, 245),
    (56, 0, 0.6, "·", "*", 246, 254),
    (7, 4, 3.1, "·", "·", 242, 250),
    (47, 4, 1.8, "·", "+", 243, 253),
    (54, 5, 2.4, "·", "·", 242, 249),
    (2, 6, 4.8, "·", "·", 242, 248),
)

# Falling snowflakes: (base_x, base_y, speed, sway_phase, char)
SNOWFLAKES: Tuple[Tuple[int, float, float, float, str], ...] = (
    (5, 1.0, 0.35, 0.0, "·"),
    (14, 4.0, 0.28, 1.3, "*"),
    (22, 0.5, 0.32, 2.1, "·"),
    (44, 2.0, 0.30, 0.8, "*"),
    (52, 5.5, 0.26, 2.9, "·"),
    (57, 1.5, 0.34, 1.7, "·"),
    (9, 8.0, 0.25, 3.4, "·"),
    (49, 9.0, 0.29, 0.4, "*"),
)

# Owl sprite rows (width 15, height 8) anchored at (OWL_X, OWL_Y)
OWL_X = 24
OWL_Y = 7

# Background pine silhouettes on left and right
LEFT_PINES = [
    (2, 10, "  /\\"),
    (1, 11, " /  \\   /\\"),
    (0, 12, "/ /\\ \\ /  \\"),
    (0, 13, "/_||_\\/_||_\\"),
]

RIGHT_PINES = [
    (50, 10, "   /\\"),
    (48, 11, "  /  \\  /\\"),
    (47, 12, " / /\\ \\/  \\"),
    (46, 13, "/_/||\\_\\||_\\"),
]


def aurora_cell(x: int, y: int, t: float) -> Tuple[str, int] | None:
    """Compute aurora character and 256-color code for sky cell (x, y) at time t."""
    if y > 8:
        return None

    # Slow undulating wave for the lower edge of the aurora curtain
    wave1 = math.sin(x * 0.11 - t * 0.45) * 1.6
    wave2 = math.sin(x * 0.05 + t * 0.25 + 1.2) * 1.1
    curtain_base = 5.2 + wave1 + wave2
    curtain_top = curtain_base - (3.4 + 0.8 * math.sin(x * 0.08 + t * 0.3))

    if y < curtain_top or y > curtain_base:
        return None

    # Normalized height within curtain: 0.0 at bottom (brightest), 1.0 at top (fading)
    span = max(0.5, curtain_base - curtain_top)
    rel = (curtain_base - y) / span

    # Shimmering vertical curtain rays
    ray = 0.5 + 0.5 * math.sin(x * 0.42 + t * 0.7 + math.sin(x * 0.13 - t * 0.2))
    intensity = (1.0 - rel * 0.75) * (0.45 + 0.55 * ray)

    if intensity < 0.22:
        return None

    if intensity < 0.42:
        ch = "░"
    elif intensity < 0.68:
        ch = "▒"
    else:
        ch = "▓"

    # Color gradient: bright emerald/mint at bottom -> cyan/teal -> soft violet at top
    if rel < 0.25:
        color = 48 if intensity > 0.6 else 42
    elif rel < 0.50:
        color = 49 if intensity > 0.55 else 36
    elif rel < 0.75:
        color = 44 if ray > 0.5 else 38
    else:
        color = 99 if ray > 0.45 else 61

    return ch, color


def put_str(
    grid: List[List[Tuple[str, int, int | None]]],
    x: int,
    y: int,
    text: str,
    fg: int,
    bg: int | None = None,
    transparent_space: bool = True,
) -> None:
    """Draw text onto grid at (x, y) clipping safely to WIDTH x HEIGHT."""
    if y < 0 or y >= HEIGHT:
        return
    for i, ch in enumerate(text):
        gx = x + i
        if 0 <= gx < WIDTH:
            if transparent_space and ch == " ":
                continue
            grid[y][gx] = (ch, fg, bg)


def render_frame(t: float, blinking: bool = False) -> str:
    """Render a single 60x18 ANSI-colored frame for time t."""
    # Deep night sky background (233)
    sky_bg = 233
    grid: List[List[Tuple[str, int, int | None]]] = [
        [(" ", 250, sky_bg) for _ in range(WIDTH)] for _ in range(HEIGHT)
    ]

    # 1. Stars
    for sx, sy, phase, ch_a, ch_b, col_a, col_b in STARS:
        twinkle = math.sin(t * 1.4 + phase)
        if twinkle > 0.2:
            grid[sy][sx] = (ch_a, col_a, sky_bg)
        elif twinkle < -0.35:
            grid[sy][sx] = (ch_b, col_b, sky_bg)
        else:
            grid[sy][sx] = ("·", 242, sky_bg)

    # 2. Slow northern lights
    for y in range(0, 9):
        for x in range(WIDTH):
            aur = aurora_cell(x, y, t)
            if aur is not None:
                ch, col = aur
                grid[y][x] = (ch, col, sky_bg)

    # 3. Crescent moon in upper right (clear a small halo around it)
    moon_x, moon_y = 54, 1
    for my in range(moon_y, moon_y + 2):
        for mx in range(moon_x - 1, moon_x + 4):
            if 0 <= mx < WIDTH and 0 <= my < HEIGHT:
                grid[my][mx] = (" ", 250, sky_bg)
    put_str(grid, moon_x, moon_y, "▀▄", 229, sky_bg, transparent_space=False)
    put_str(grid, moon_x, moon_y + 1, "▄▀", 222, sky_bg, transparent_space=False)

    # 4. Distant snowy hills & pine silhouettes
    for x in range(WIDTH):
        hill_h = 15 if (x < 16 or x > 43) else 16
        for y in range(hill_h, HEIGHT):
            grid[y][x] = (" ", 255, 235 if y == 15 else 236)

    for px, py, line in LEFT_PINES:
        put_str(grid, px, py, line, 23, sky_bg)
        # Snow caps on pine tips
        for i, ch in enumerate(line):
            if ch == "/" and i + 1 < len(line) and line[i + 1] == "\\":
                grid[py][px + i] = ("/", 195, sky_bg)
                grid[py][px + i + 1] = ("\\", 195, sky_bg)

    for px, py, line in RIGHT_PINES:
        put_str(grid, px, py, line, 23, sky_bg)
        for i, ch in enumerate(line):
            if ch == "/" and i + 1 < len(line) and line[i + 1] == "\\":
                grid[py][px + i] = ("/", 195, sky_bg)
                grid[py][px + i + 1] = ("\\", 195, sky_bg)

    # Snowy ground at rows 16-17
    for x in range(WIDTH):
        ridge = "▄" if (x * 3 + int(math.sin(x * 0.4) * 2)) % 5 == 0 else " "
        grid[16][x] = (ridge, 253, 235)
        drift = "~" if (x % 7 == 0) else ("·" if x % 11 == 0 else " ")
        grid[17][x] = (drift, 252, 254 if x % 13 == 0 else 236)
    # Clean snow blanket on row 17
    for x in range(WIDTH):
        ch = "▀" if x % 4 == 0 else ("─" if x % 9 == 0 else " ")
        grid[17][x] = (ch, 255, 238)

    # 5. Falling snowflakes (behind branch & owl)
    for bx, by, speed, phase, ch in SNOWFLAKES:
        sy = int((by + t * speed) % 15)
        sx = int((bx + math.sin(t * 0.6 + phase) * 1.5) % WIDTH)
        if 0 <= sy < 15 and 0 <= sx < WIDTH:
            _, _, cur_bg = grid[sy][sx]
            grid[sy][sx] = (ch, 255, cur_bg)

    # 6. Snow-dusted pine branch from left edge to x=43 at row 15
    branch_y = 15
    for x in range(0, 44):
        if x % 6 == 2:
            grid[branch_y + 1][x] = ("\\", 22, 235)
        if x % 6 == 3:
            grid[branch_y + 1][x] = ("/", 22, 235)
        grid[branch_y][x] = ("═", 94, sky_bg)
    # Snow resting along the top of the branch
    for x in range(0, 43):
        if x < OWL_X + 1 or x > OWL_X + 11:
            if x % 3 != 0:
                grid[branch_y - 1][x] = ("▄", 255, sky_bg)
    put_str(grid, 42, branch_y, "═>", 94, sky_bg)

    # 7. The Owl perched on the branch (centered at OWL_X + 6)
    # Head & ear tufts
    put_str(grid, OWL_X + 3, OWL_Y, "/\\   /\\", 180, sky_bg)
    put_str(grid, OWL_X + 2, OWL_Y + 1, "/  \\_/  \\", 180, sky_bg)
    # Face & eyes
    put_str(grid, OWL_X, OWL_Y + 2, "(", 180, sky_bg)
    put_str(grid, OWL_X + 12, OWL_Y + 2, ")", 180, sky_bg)
    if blinking:
        put_str(grid, OWL_X + 2, OWL_Y + 2, "(-)", 223, sky_bg)
        put_str(grid, OWL_X + 8, OWL_Y + 2, "(-)", 223, sky_bg)
    else:
        put_str(grid, OWL_X + 2, OWL_Y + 2, "(", 223, sky_bg)
        put_str(grid, OWL_X + 3, OWL_Y + 2, "●", 220, sky_bg)
        put_str(grid, OWL_X + 4, OWL_Y + 2, ")", 223, sky_bg)
        put_str(grid, OWL_X + 8, OWL_Y + 2, "(", 223, sky_bg)
        put_str(grid, OWL_X + 9, OWL_Y + 2, "●", 220, sky_bg)
        put_str(grid, OWL_X + 10, OWL_Y + 2, ")", 223, sky_bg)
    put_str(grid, OWL_X + 6, OWL_Y + 2, "v", 208, sky_bg)

    # Lower face
    put_str(grid, OWL_X + 1, OWL_Y + 3, "\\  \\___/  /", 180, sky_bg)
    # Chest & wings
    put_str(grid, OWL_X, OWL_Y + 4, "/  ░▒▓█▓▒░  \\", 137, sky_bg)
    put_str(grid, OWL_X + 3, OWL_Y + 4, "░▒▓█▓▒░", 223, sky_bg)

    put_str(grid, OWL_X, OWL_Y + 5, "| / ░▒▓▒░ \\ |", 137, sky_bg)
    put_str(grid, OWL_X + 4, OWL_Y + 5, "░▒▓▒░", 223, sky_bg)

    put_str(grid, OWL_X + 1, OWL_Y + 6, "\\ \\ ░▒░ / /", 137, sky_bg)
    put_str(grid, OWL_X + 5, OWL_Y + 6, "░▒░", 223, sky_bg)

    # Talons gripping the branch (row 14)
    put_str(grid, OWL_X + 2, OWL_Y + 7, "\\_\\w_w/_/", 137, sky_bg)
    put_str(grid, OWL_X + 5, OWL_Y + 7, "w", 214, sky_bg)
    put_str(grid, OWL_X + 7, OWL_Y + 7, "w", 214, sky_bg)

    # Subtle advent calendar badge in bottom-right corner
    put_str(grid, 51, 17, "[Dec 14]", 250, 238)

    # Serialize grid with minimal ANSI state changes
    lines: List[str] = []
    for row in grid:
        parts: List[str] = []
        cur_fg: int | None = None
        cur_bg: int | None = None
        for ch, fg, bg in row:
            if fg != cur_fg:
                parts.append(fg256(fg))
                cur_fg = fg
            if bg != cur_bg:
                if bg is None:
                    parts.append("\x1b[49m")
                else:
                    parts.append(bg256(bg))
                cur_bg = bg
            parts.append(ch)
        parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def run_once() -> None:
    """Print one finished frame and exit."""
    frame = render_frame(t=2.4, blinking=False)
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 8.0) -> None:
    """Run the endless terminal animation until interrupted."""
    stop = False

    def _handle_sig(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    start = time.monotonic()
    dt = 1.0 / fps
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while not stop:
            t = time.monotonic() - start
            # Owl blinks briefly every ~5.5 seconds
            cycle = t % 5.5
            blinking = 4.9 <= cycle <= 5.15
            frame = render_frame(t=t, blinking=blinking)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            time.sleep(dt)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="An owl under slow northern lights (60x18)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
