#!/usr/bin/env python3
"""A ski lift carrying penguins up a mountain."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18

# ANSI foreground colors
RESET = "\x1b[0m"
WHITE = "\x1b[97m"
BRIGHT_CYAN = "\x1b[96m"
CYAN = "\x1b[36m"
BLUE = "\x1b[34m"
BRIGHT_BLUE = "\x1b[94m"
DARK_GRAY = "\x1b[90m"
GRAY = "\x1b[37m"
YELLOW = "\x1b[93m"
ORANGE = "\x1b[33m"
RED = "\x1b[91m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
MAGENTA = "\x1b[95m"
BLACK_ON_WHITE = "\x1b[30;47m"
PENGUIN_DARK = "\x1b[94m"

# Mountain profile: y coordinate of the snow surface for each x in 0..59.
# Kept >= 4 rows below the haul cable so chairs never collide with the slope.
MOUNTAIN_Y: list[int] = [
    15, 15, 15, 15, 15, 15, 15, 15, 15, 15,  # 0..9: base lodge plateau
    15, 15, 14, 14, 14, 14, 13, 13, 13, 13,  # 10..19
    12, 12, 12, 11, 11, 11, 11, 10, 10, 10,  # 20..29
    9, 9, 9, 9, 8, 8, 8, 7, 7, 7,            # 30..39
    7, 6, 6, 6, 5, 5, 5, 5, 5, 5,            # 40..49: summit plateau
    5, 5, 5, 5, 5, 4, 3, 4, 5, 6,            # 50..59: station pad & peak
]

# Cable endpoints: from base station bullwheel to summit station bullwheel
CABLE_X0, CABLE_Y0 = 8, 9
CABLE_X1, CABLE_Y1 = 48, 1

# Deterministic snowflake seeds: (x0, y0, speed_y, drift_phase)
SNOWFLAKES: list[tuple[int, int, float, int]] = [
    (3, 1, 0.35, 0),
    (11, 4, 0.25, 2),
    (18, 0, 0.40, 4),
    (24, 3, 0.30, 1),
    (31, 1, 0.35, 3),
    (37, 2, 0.25, 5),
    (43, 0, 0.40, 2),
    (56, 1, 0.30, 4),
    (7, 6, 0.28, 1),
    (28, 5, 0.32, 3),
    (14, 2, 0.22, 5),
    (46, 1, 0.26, 0),
]

STARS: list[tuple[int, int, int]] = [
    (2, 0, 0),
    (9, 1, 2),
    (16, 0, 1),
    (26, 1, 3),
    (35, 0, 0),
    (41, 1, 2),
    (58, 0, 1),
]

TREE_POSITIONS: list[tuple[int, int, int]] = [
    # (x, y_base, height) placed cleanly on the mountain body away from towers & ski trail
    (14, 16, 2),
    (23, 15, 3),
    (29, 14, 2),
    (38, 12, 3),
    (46, 12, 2),
    (56, 11, 3),
    (51, 15, 3),
    (42, 16, 2),
    (32, 16, 2),
]


class Canvas:
    """Fixed-size 60x18 character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def set(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        for i, ch in enumerate(s):
            self.set(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def cable_y_at(x: float) -> float:
    """Return the y coordinate on the haul cable for a given x."""
    t = (x - CABLE_X0) / (CABLE_X1 - CABLE_X0)
    return CABLE_Y0 + t * (CABLE_Y1 - CABLE_Y0)


def _draw_sky_and_snow(canvas: Canvas, tick: int) -> None:
    # Crescent moon in top-left sky
    canvas.text(4, 1, "☾", YELLOW)

    # Twinkling stars
    for sx, sy, phase in STARS:
        if sy < MOUNTAIN_Y[sx]:
            ch = "✦" if (tick + phase) % 6 < 4 else "·"
            col = YELLOW if ch == "✦" else DARK_GRAY
            canvas.set(sx, sy, ch, col)

    # Drifting snowflakes
    for x0, y0, speed, phase in SNOWFLAKES:
        y = int((y0 + tick * speed) % (HEIGHT - 1))
        drift = int(round(math.sin((tick + phase) * 0.35)))
        x = (x0 + drift) % WIDTH
        if y < MOUNTAIN_Y[x]:
            ch = "*" if (tick + phase) % 4 == 0 else "·"
            canvas.set(x, y, ch, WHITE if ch == "*" else BRIGHT_CYAN)


def _draw_mountain(canvas: Canvas) -> None:
    for x in range(WIDTH):
        top_y = MOUNTAIN_Y[x]
        # Snow ridge edge
        if x < 55:
            ridge_ch = "╱" if x > 9 and MOUNTAIN_Y[x] < MOUNTAIN_Y[x - 1] else "─"
        elif x <= 57:
            ridge_ch = "▲" if x == 56 else "╱" if x == 55 else "╲"
        else:
            ridge_ch = "╲"
        canvas.set(x, top_y, ridge_ch, WHITE)

        # Fill mountain body below ridge
        for y in range(top_y + 1, HEIGHT - 1):
            depth = y - top_y
            if depth <= 2 or (top_y <= 4 and depth <= 4):
                # Snowy upper cap / slope
                ch = "░" if (x + y) % 5 == 0 else " "
                canvas.set(x, y, ch, BRIGHT_CYAN)
            else:
                # Deeper alpine slope with subtle snow texture
                if (x * 3 + y * 7) % 19 == 0:
                    canvas.set(x, y, "·", WHITE)
                elif (x + y) % 11 == 0:
                    canvas.set(x, y, "░", BLUE)
                else:
                    canvas.set(x, y, " ", "")


def _draw_trees(canvas: Canvas) -> None:
    for tx, ty, height in TREE_POSITIONS:
        # Trunk
        canvas.set(tx, ty, "│", ORANGE)
        # Foliage tiers
        for tier in range(height):
            y = ty - 1 - tier
            half_w = height - 1 - tier
            for dx in range(-half_w, half_w + 1):
                if dx == 0 and tier == height - 1:
                    canvas.set(tx, y, "▲", BRIGHT_GREEN)
                elif dx < 0:
                    canvas.set(tx + dx, y, "/", GREEN)
                elif dx > 0:
                    canvas.set(tx + dx, y, "\\", GREEN)
                else:
                    canvas.set(tx, y, "█", GREEN)


def _draw_stations_and_towers(canvas: Canvas, tick: int) -> None:
    # Base lodge / bottom lift station (x=1..8, y=12..15)
    canvas.text(1, 12, "╭──────╮", RED)
    canvas.text(1, 13, "│", GRAY)
    canvas.text(2, 13, "LIFT ", YELLOW)
    canvas.text(7, 13, "⚙", BRIGHT_CYAN if tick % 2 == 0 else CYAN)
    canvas.text(8, 13, "│", GRAY)
    canvas.text(1, 14, "│", GRAY)
    canvas.text(2, 14, "▪▪", YELLOW)  # warm lit windows
    canvas.text(4, 14, " ▄─ ", GRAY)
    canvas.text(8, 14, "│", GRAY)
    canvas.text(0, 15, "┴┴┴┴┴┴┴┴┴┴", WHITE)
    # Cable support post connecting base lodge to cable start (x=8, y=9..11)
    canvas.set(8, 9, "┌", GRAY)
    canvas.set(8, 10, "│", GRAY)
    canvas.set(8, 11, "│", GRAY)

    # Summit station (x=48..54, y=0..2)
    wheel = "◐" if tick % 4 == 0 else "◓" if tick % 4 == 1 else "◑" if tick % 4 == 2 else "◒"
    canvas.text(48, 0, "╭─────╮", RED)
    canvas.text(48, 1, "│", GRAY)
    canvas.set(49, 1, wheel, YELLOW)
    canvas.text(50, 1, " TOP│", WHITE)
    canvas.text(48, 2, "┴──┬──┴", GRAY)
    # Support stilts down to summit plateau (y=5)
    canvas.set(49, 3, "║", DARK_GRAY)
    canvas.set(53, 3, "║", DARK_GRAY)
    canvas.set(49, 4, "║", DARK_GRAY)
    canvas.set(53, 4, "║", DARK_GRAY)

    # Intermediate lift towers along the slope
    for tx in (19, 34):
        cy = int(round(cable_y_at(tx)))
        ground_y = MOUNTAIN_Y[tx]
        canvas.text(tx - 1, cy, "─┬─", GRAY)
        for y in range(cy + 1, ground_y):
            canvas.set(tx, y, "║", DARK_GRAY)
        canvas.text(tx - 1, ground_y, "═╧═", DARK_GRAY)


def _draw_cable(canvas: Canvas) -> None:
    # Draw haul cable from (CABLE_X0, CABLE_Y0) to (CABLE_X1, CABLE_Y1)
    for x in range(CABLE_X0, CABLE_X1 + 1):
        y = int(round(cable_y_at(x)))
        # Slight upward slant character
        prev_y = int(round(cable_y_at(x - 1)))
        ch = "╱" if y < prev_y else "─"
        canvas.set(x, y, ch, GRAY)

    # Draw fainter return cable 1 row above for depth
    for x in range(CABLE_X0 + 1, CABLE_X1 - 1, 2):
        y = int(round(cable_y_at(x))) - 1
        if 0 <= y < HEIGHT and canvas.chars[y][x] == " ":
            canvas.set(x, y, "·", DARK_GRAY)


def _draw_penguin_chair(canvas: Canvas, x: int, y: int, scarf_color: str, tick: int) -> None:
    """Draw a ski lift chair carrying a penguin at cable attachment (x, y)."""
    # Hanger bar on cable
    canvas.set(x, y, "┬", YELLOW)
    canvas.set(x, y + 1, "│", GRAY)
    # Penguin sitting on the chair:
    #   (•>   head: dark blue/black, white belly, orange beak, colorful scarf
    canvas.set(x - 1, y + 2, "(", PENGUIN_DARK)
    canvas.set(x, y + 2, "•", WHITE)
    canvas.set(x + 1, y + 2, ">", ORANGE)
    # Chair seat + skis sticking forward
    canvas.set(x - 1, y + 3, "╰", scarf_color)
    canvas.set(x, y + 3, "═", GRAY)
    canvas.set(x + 1, y + 3, "═", BRIGHT_CYAN)
    canvas.set(x + 2, y + 3, "╯" if tick % 2 == 0 else "─", BRIGHT_CYAN)


def _draw_skiers_and_queue(canvas: Canvas, tick: int) -> None:
    # Little penguin waiting in line at the base lodge
    bob = tick % 6 == 0
    qx = 11
    qy = 14 if bob else 14
    canvas.set(qx, qy - 1, "•", WHITE)
    canvas.set(qx + 1, qy - 1, ">", ORANGE)
    canvas.set(qx, qy, "▓", PENGUIN_DARK)

    # A penguin skiing down the snow slope!
    # Moves from x=49 down to x=16 along a lower snow trail
    span = 33
    progress = (tick * 0.6) % span
    sx = int(49 - progress)
    sy = MOUNTAIN_Y[sx] + 3
    if 16 <= sx <= 49 and sy < HEIGHT - 1:
        canvas.set(sx - 1, sy - 1, "<", ORANGE)
        canvas.set(sx, sy - 1, "•", WHITE)
        canvas.set(sx, sy, "▓", PENGUIN_DARK)
        canvas.set(sx - 1, sy, "═", YELLOW)
        canvas.set(sx + 1, sy, "═", YELLOW)
        # Snow spray behind the skier
        if sx + 2 < WIDTH:
            canvas.set(sx + 2, sy, "·", WHITE)


def _draw_status_bar(canvas: Canvas, tick: int) -> None:
    # Bottom row (y=17): cozy winter footer
    bg_bar = " " * WIDTH
    canvas.text(0, HEIGHT - 1, bg_bar, DARK_GRAY)
    title = " ❄ PENGUIN PEAK EXPRESS ❄ "
    hint = " [Ctrl+C to exit] "
    canvas.text(1, HEIGHT - 1, title, BRIGHT_CYAN)
    elev = 1200 + ((tick * 15) % 800)
    mid = f"▲ {elev}m "
    canvas.text(28, HEIGHT - 1, mid, WHITE)
    canvas.text(WIDTH - len(hint) - 1, HEIGHT - 1, hint, DARK_GRAY)


def render_frame(tick: int = 0) -> str:
    """Render one 60x18 ANSI-colored frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_snow(canvas, tick)
    _draw_mountain(canvas)
    _draw_trees(canvas)
    _draw_cable(canvas)
    _draw_stations_and_towers(canvas, tick)

    # 4 penguin chairs evenly spaced along the haul cable
    cable_len = CABLE_X1 - CABLE_X0 - 4
    num_chairs = 4
    scarf_colors: Sequence[str] = (RED, BRIGHT_GREEN, MAGENTA, BRIGHT_CYAN)
    offset = (tick * 0.5) % cable_len
    for i in range(num_chairs):
        pos = (offset + i * (cable_len / num_chairs)) % cable_len
        cx = int(round(CABLE_X0 + 2 + pos))
        cy = int(round(cable_y_at(cx)))
        _draw_penguin_chair(canvas, cx, cy, scarf_colors[i % len(scarf_colors)], tick)

    _draw_skiers_and_queue(canvas, tick)
    _draw_status_bar(canvas, tick)
    return canvas.render()


def run_animation(fps: float = 8.0) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / fps
    tick = 0
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        sys.stdout.flush()
        while not stop:
            frame = render_frame(tick)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A ski lift carrying penguins up a mountain."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_frame(tick=12) + "\n")
        sys.stdout.flush()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
