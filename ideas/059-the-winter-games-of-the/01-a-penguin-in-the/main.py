#!/usr/bin/env python3
"""A penguin in the ski jump — Winter Games of the Animals."""

from __future__ import annotations

import argparse
import math
import random
import sys
import time
from typing import List, Sequence, Tuple

WIDTH = 60
HEIGHT = 18

# ANSI color codes (standard 16/256-safe SGR sequences)
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

FG_BLACK = "\033[30m"
FG_RED = "\033[31m"
FG_GREEN = "\033[32m"
FG_YELLOW = "\033[33m"
FG_BLUE = "\033[34m"
FG_MAGENTA = "\033[35m"
FG_CYAN = "\033[36m"
FG_WHITE = "\033[37m"

FG_BRIGHT_BLACK = "\033[90m"
FG_BRIGHT_RED = "\033[91m"
FG_BRIGHT_GREEN = "\033[92m"
FG_BRIGHT_YELLOW = "\033[93m"
FG_BRIGHT_BLUE = "\033[94m"
FG_BRIGHT_CYAN = "\033[96m"
FG_BRIGHT_WHITE = "\033[97m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J"
HOME_CURSOR = "\033[H"

# Ramp profile: (x, y) points for the in-run track
RAMP_POINTS: List[Tuple[int, int]] = [
    (2, 4), (3, 4), (4, 5), (5, 5), (6, 6), (7, 6),
    (8, 7), (9, 7), (10, 8), (11, 8), (12, 9), (13, 9),
    (14, 9), (15, 9), (16, 9), (17, 9), (18, 9),
]


def landing_y(x: int) -> int:
    """Return the y-coordinate of the landing hill for a given column x."""
    if x < 20:
        return 17
    if x <= 52:
        # Smooth slope from y=11 at x=20 down to y=16 at x=52
        t = (x - 20) / 32.0
        return int(round(11 + 5 * t))
    return 16


class Canvas:
    """Fixed-size 60x18 character + ANSI-style buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: List[List[str]] = [[" "] * width for _ in range(height)]
        self.styles: List[List[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        """Place a single character with optional ANSI style inside bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.styles[y][x] = style

    def text(self, x: int, y: int, s: str, style: str = "") -> None:
        """Write a string horizontally, clipping cleanly at canvas edges."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, style)

    def render(self, use_color: bool = True) -> str:
        """Render the buffer into lines of exact visible width."""
        lines: List[str] = []
        for y in range(self.height):
            if not use_color:
                lines.append("".join(self.chars[y]))
                continue
            row_parts: List[str] = []
            cur_style = ""
            for x in range(self.width):
                st = self.styles[y][x]
                ch = self.chars[y][x]
                if st != cur_style:
                    if cur_style:
                        row_parts.append(RESET)
                    if st:
                        row_parts.append(st)
                    cur_style = st
                row_parts.append(ch)
            if cur_style:
                row_parts.append(RESET)
            lines.append("".join(row_parts))
        return "\n".join(lines)


def _draw_sky_and_snow(canvas: Canvas, frame: int, snow_seeds: Sequence[Tuple[int, int, int]]) -> None:
    """Draw twinkling stars and drifting snowflakes in the winter sky."""
    stars = [
        (7, 2, "."), (14, 1, "*"), (23, 2, "."), (31, 1, "+"),
        (39, 2, "*"), (47, 1, "."), (55, 2, "*"), (26, 3, "."),
        (43, 3, "."), (52, 3, "+"),
    ]
    for idx, (sx, sy, sch) in enumerate(stars):
        twinkle = (frame + idx * 3) % 10
        style = FG_BRIGHT_YELLOW + BOLD if twinkle < 2 else FG_BRIGHT_BLACK
        canvas.put(sx, sy, sch, style)

    for base_x, base_y, speed in snow_seeds:
        y = (base_y + (frame * speed) // 4) % (HEIGHT - 3) + 1
        sway = ((frame + base_x) // 5) % 3 - 1
        x = (base_x + sway) % WIDTH
        if canvas.chars[y][x] == " ":
            ch = "*" if speed > 1 else "."
            canvas.put(x, y, ch, FG_BRIGHT_WHITE)


def _draw_mountains_and_trees(canvas: Canvas) -> None:
    """Draw distant snow-capped peaks and evergreen trees."""
    peaks = [
        (38, 3, 7),
        (50, 4, 7),
    ]
    for cx, top_y, half_w in peaks:
        for dy in range(half_w):
            y = top_y + dy
            if y >= landing_y(cx) or y >= HEIGHT - 1:
                break
            lx = cx - dy
            rx = cx + dy
            cap = dy < 2
            edge_style = FG_BRIGHT_WHITE + BOLD if cap else FG_BRIGHT_BLACK
            fill_style = FG_WHITE if cap else FG_BLUE + DIM
            if dy == 0:
                if y < landing_y(cx):
                    canvas.put(cx, y, "^", edge_style)
                continue
            if y < landing_y(lx):
                canvas.put(lx, y, "/", edge_style)
            if y < landing_y(rx):
                canvas.put(rx, y, "\\", edge_style)
            for fx in range(lx + 1, rx):
                if y < landing_y(fx) and canvas.chars[y][fx] == " ":
                    canvas.put(fx, y, "^" if cap and dy == 1 else " ", fill_style)

    # Evergreen trees tucked along the snow ground away from struts/flags
    tree_spots = [(1, 16), (5, 16), (57, 15)]
    for tx, ty in tree_spots:
        if ty - 2 >= 1:
            canvas.put(tx, ty - 2, "^", FG_GREEN + BOLD)
            canvas.text(tx - 1, ty - 1, "/^\\", FG_GREEN)
            canvas.put(tx, ty, "|", FG_YELLOW + DIM)


def _draw_ramp_and_slope(canvas: Canvas, frame: int) -> None:
    """Draw the ski jump tower, in-run ramp, landing hill, and markers."""
    # Starting gate structure
    canvas.text(0, 3, "┌─┐", FG_BRIGHT_CYAN + BOLD)
    canvas.put(0, 4, "│", FG_BRIGHT_CYAN)
    canvas.put(1, 4, "═", FG_BRIGHT_CYAN)

    # Support struts under the ramp
    for px in (3, 7, 11, 15, 18):
        ry = dict(RAMP_POINTS).get(px, 9)
        for sy in range(ry + 1, HEIGHT - 1):
            canvas.put(px, sy, "│", FG_BRIGHT_BLACK)
    # Cross-brace
    canvas.text(4, 12, "───", FG_BRIGHT_BLACK)
    canvas.text(8, 13, "───", FG_BRIGHT_BLACK)
    canvas.text(12, 13, "───", FG_BRIGHT_BLACK)

    # Ramp track surface
    for idx, (rx, ry) in enumerate(RAMP_POINTS):
        if idx + 1 < len(RAMP_POINTS) and RAMP_POINTS[idx + 1][1] > ry:
            ch = "╲"
        else:
            ch = "─"
        canvas.put(rx, ry, ch, FG_BRIGHT_WHITE + BOLD)
    canvas.put(18, 9, "═", FG_BRIGHT_CYAN + BOLD)  # Take-off lip

    # Landing hill snow surface and snowpack
    for x in range(20, WIDTH):
        sy = landing_y(x)
        prev_y = landing_y(x - 1) if x > 20 else sy
        surface_ch = "╲" if sy > prev_y else "─"
        canvas.put(x, sy, surface_ch, FG_BRIGHT_WHITE + BOLD)
        for gy in range(sy + 1, HEIGHT - 1):
            ch = "░" if (x + gy) % 3 == 0 else " "
            canvas.put(x, gy, ch, FG_WHITE + DIM)

    # Bottom snow floor and distance markers
    for x in range(WIDTH):
        canvas.put(x, HEIGHT - 1, "▀", FG_BRIGHT_WHITE)

    markers = [(27, "30m"), (36, "60m"), (45, "90m"), (53, "K90")]
    for mx, label in markers:
        my = landing_y(mx) + 1
        if my < HEIGHT - 1:
            canvas.text(mx, my, label, FG_BRIGHT_CYAN + BOLD)

    # Cheering flags standing on the finish area snow
    flag_wave = "<" if (frame // 4) % 2 == 0 else ">"
    for fx, color in [(52, FG_BRIGHT_RED), (55, FG_BRIGHT_YELLOW), (59, FG_BRIGHT_GREEN)]:
        canvas.put(fx, 14, flag_wave, color + BOLD)
        canvas.put(fx, 15, "│", FG_WHITE)


def _draw_penguin(canvas: Canvas, x: int, y: int, pose: str, frame: int) -> None:
    """Draw the penguin jumper and skis at (x, y) for the given pose."""
    scarf_wave = "~" if (frame // 2) % 2 == 0 else "-"

    if pose == "ready":
        # Upright penguin at the gate
        canvas.put(x, y - 2, "O", FG_BRIGHT_BLUE + BOLD)
        canvas.put(x + 1, y - 2, ">", FG_BRIGHT_YELLOW + BOLD)
        canvas.put(x - 1, y - 1, scarf_wave, FG_BRIGHT_RED + BOLD)
        canvas.put(x, y - 1, "█", FG_BRIGHT_WHITE + BOLD)
        canvas.put(x - 1, y, "═", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x, y, "═", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x + 1, y, "═", FG_BRIGHT_CYAN + BOLD)
    elif pose == "inrun":
        # Aerodynamic crouch down the ramp
        canvas.put(x - 2, y - 1, scarf_wave, FG_BRIGHT_RED + BOLD)
        canvas.put(x - 1, y - 1, "o", FG_BRIGHT_WHITE + BOLD)
        canvas.put(x, y - 1, ">", FG_BRIGHT_YELLOW + BOLD)
        canvas.put(x - 1, y, "╲", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x, y, "═", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x + 1, y, "╲", FG_BRIGHT_CYAN + BOLD)
    elif pose == "flight":
        # Iconic V-style ski jump soar!
        canvas.text(x - 3, y - 1, scarf_wave + scarf_wave, FG_BRIGHT_RED + BOLD)
        canvas.put(x - 1, y - 1, "█", FG_BRIGHT_WHITE + BOLD)
        canvas.put(x, y - 1, "O", FG_BRIGHT_BLUE + BOLD)
        canvas.put(x + 1, y - 1, ">", FG_BRIGHT_YELLOW + BOLD)
        canvas.put(x - 1, y, "/", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x, y, "═", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x + 1, y, "═", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x + 2, y, "/", FG_BRIGHT_CYAN + BOLD)
    elif pose == "landing":
        # Telemark landing with knees bent
        canvas.put(x - 1, y - 2, "O", FG_BRIGHT_BLUE + BOLD)
        canvas.put(x, y - 2, ">", FG_BRIGHT_YELLOW + BOLD)
        canvas.put(x - 2, y - 1, scarf_wave, FG_BRIGHT_RED + BOLD)
        canvas.put(x - 1, y - 1, "█", FG_BRIGHT_WHITE + BOLD)
        canvas.put(x, y - 1, "/", FG_BRIGHT_WHITE)
        canvas.put(x - 1, y, "═", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x, y, "═", FG_BRIGHT_CYAN + BOLD)
        canvas.put(x + 1, y, "═", FG_BRIGHT_CYAN + BOLD)
    else:  # celebrate
        hop = -1 if (frame // 3) % 2 == 0 else 0
        canvas.put(x - 1, y - 2 + hop, "\\", FG_BRIGHT_WHITE + BOLD)
        canvas.put(x, y - 2 + hop, "O", FG_BRIGHT_BLUE + BOLD)
        canvas.put(x + 1, y - 2 + hop, "/", FG_BRIGHT_WHITE + BOLD)
        canvas.put(x, y - 1 + hop, "█", FG_BRIGHT_WHITE + BOLD)
        canvas.put(x + 1, y - 1 + hop, ">", FG_BRIGHT_YELLOW + BOLD)
        canvas.text(x - 1, y, "═══", FG_BRIGHT_CYAN + BOLD)


def _draw_hud(canvas: Canvas, phase: str, dist: float, best: float, wind: float) -> None:
    """Draw the top scoreboard bar within exact 60-column width."""
    title = " WINTER GAMES: SKI JUMP "
    info = f" {phase:<7} {dist:4.1f}m BEST:{best:4.1f}m "
    bar = f"┌{title}"
    pad = WIDTH - 1 - len(bar) - len(info)
    if pad < 0:
        info = info[: WIDTH - 1 - len(bar)]
        pad = 0
    full = f"{bar}{'─' * pad}{info}┐"[:WIDTH]
    canvas.text(0, 0, full, FG_BRIGHT_CYAN + BOLD)
    # Highlight title in bright yellow
    canvas.text(1, 0, title, FG_BRIGHT_YELLOW + BOLD)


def compute_jump_state(frame: int, target_dist: float = 92.5, wind: float = 1.2) -> Tuple[int, int, str, str, float]:
    """Compute (x, y, pose, phase_label, current_distance) for a 120-frame cycle."""
    f = frame % 120
    if f < 12:
        return 3, 4, "ready", "READY", 0.0
    if f < 32:
        idx = int((f - 12) / 19 * (len(RAMP_POINTS) - 1))
        rx, ry = RAMP_POINTS[idx]
        return rx, ry, "inrun", "IN-RUN", 0.0
    if f < 70:
        # Parabolic flight from (18, 9) to landing spot around x=47
        t = (f - 32) / 37.0
        x = int(round(18 + t * 29))
        end_y = landing_y(47)
        arc = math.sin(t * math.pi) * 4.2
        y = int(round(9 * (1 - t) + end_y * t - arc))
        dist = round(t * target_dist, 1)
        label = "TAKEOFF" if f < 38 else "FLIGHT"
        return x, y, "flight", label, dist
    if f < 94:
        t = (f - 70) / 23.0
        x = int(round(47 + t * 8))
        y = landing_y(x)
        return x, y, "landing", "LANDING", target_dist
    return 55, landing_y(55), "celebrate", "SCORE!", target_dist


def render_frame(
    frame: int,
    best: float = 92.5,
    wind: float = 1.2,
    target_dist: float = 92.5,
    use_color: bool = True,
) -> str:
    """Render a single 60x18 frame as a string."""
    canvas = Canvas(WIDTH, HEIGHT)
    rng = random.Random(42)
    snow_seeds = [(rng.randrange(WIDTH), rng.randrange(HEIGHT), rng.choice([1, 1, 2])) for _ in range(14)]

    _draw_sky_and_snow(canvas, frame, snow_seeds)
    _draw_mountains_and_trees(canvas)
    _draw_ramp_and_slope(canvas, frame)

    px, py, pose, phase, dist = compute_jump_state(frame, target_dist=target_dist, wind=wind)

    # Flight trail or landing snow spray
    f = frame % 120
    if 34 <= f < 70:
        for back in (4, 6, 8):
            tx = px - back
            if 19 <= tx < WIDTH:
                canvas.put(tx, py, "·", FG_BRIGHT_CYAN)
    elif 70 <= f < 80:
        spray_x = px - 2
        spray_y = py - 1
        canvas.text(spray_x, spray_y, "*.*", FG_BRIGHT_WHITE + BOLD)

    _draw_penguin(canvas, px, py, pose, frame)

    # Score popup during celebration
    if f >= 94:
        canvas.text(24, 3, "┌──────────────────────┐", FG_BRIGHT_YELLOW + BOLD)
        canvas.text(24, 4, f"│ DIST: {target_dist:4.1f}m  STYLE:19.5│", FG_BRIGHT_WHITE + BOLD)
        canvas.text(24, 5, "│   ★  GREAT JUMP!  ★  │", FG_BRIGHT_GREEN + BOLD)
        canvas.text(24, 6, "└──────────────────────┘", FG_BRIGHT_YELLOW + BOLD)

    _draw_hud(canvas, phase, dist, max(best, dist), wind)
    return canvas.render(use_color=use_color)


def run_animation(fps: float = 16.0) -> None:
    """Run the continuous terminal animation until Ctrl+C."""
    frame = 0
    best = 88.0
    rng = random.Random(2026)
    target_dist = 92.5
    wind = 1.2
    delay = 1.0 / fps

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            if frame % 120 == 0 and frame > 0:
                best = max(best, target_dist)
                wind = round(rng.uniform(-1.5, 2.2), 1)
                target_dist = round(84.0 + rng.uniform(0.0, 14.0), 1)
            output = render_frame(frame, best=best, wind=wind, target_dist=target_dist, use_color=True)
            sys.stdout.write(HOME_CURSOR + output + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(SHOW_CURSOR + RESET + "\n")
        sys.stdout.flush()


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ski jump CLI."""
    parser = argparse.ArgumentParser(description="A penguin in the ski jump.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        # Frame 47 showcases peak mid-air V-style flight
        print(render_frame(47, best=92.5, wind=1.2, target_dist=92.5, use_color=True))
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
