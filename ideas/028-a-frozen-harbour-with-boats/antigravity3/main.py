#!/usr/bin/env python3
"""A frozen harbour with boats covered in lights (60x18 terminal scene)."""

from __future__ import annotations

import argparse
import re
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME_CURSOR = "\x1b[H"

# 256-color foreground helpers for crisp winter & festive palette
FG_SKY_STAR = "\x1b[38;5;230m"
FG_MOON = "\x1b[38;5;229m"
FG_SNOW = "\x1b[38;5;255m"
FG_SNOW_DIM = "\x1b[38;5;153m"
FG_HILL = "\x1b[38;5;24m"
FG_SNOW_CAP = "\x1b[38;5;195m"
FG_COTTAGE = "\x1b[38;5;245m"
FG_WINDOW = "\x1b[38;5;220m"
FG_LIGHTHOUSE_W = "\x1b[38;5;255m"
FG_LIGHTHOUSE_R = "\x1b[38;5;196m"
FG_BEAM = "\x1b[38;5;228m"
FG_PIER = "\x1b[38;5;137m"
FG_PIER_DARK = "\x1b[38;5;94m"
FG_ICE_DARK = "\x1b[38;5;31m"
FG_ICE_MID = "\x1b[38;5;74m"
FG_ICE_LIGHT = "\x1b[38;5;117m"
FG_ICE_CRACK = "\x1b[38;5;159m"
FG_HULL_BLUE = "\x1b[38;5;33m"
FG_HULL_RED = "\x1b[38;5;167m"
FG_HULL_WOOD = "\x1b[38;5;179m"
FG_CABIN = "\x1b[38;5;252m"
FG_MAST = "\x1b[38;5;180m"
FG_SMOKE = "\x1b[38;5;248m"

# Festive fairy-light colors (bright & dim pairs for twinkling)
LIGHT_PALETTE = [
    ("\x1b[38;5;196m", "\x1b[38;5;124m"),  # Red
    ("\x1b[38;5;226m", "\x1b[38;5;178m"),  # Gold
    ("\x1b[38;5;46m", "\x1b[38;5;34m"),    # Green
    ("\x1b[38;5;51m", "\x1b[38;5;38m"),    # Cyan
    ("\x1b[38;5;213m", "\x1b[38;5;133m"),  # Pink
    ("\x1b[38;5;230m", "\x1b[38;5;187m"),  # Warm white
]

# Subtle dark night-sky & ice background tints
BG_SKY = "\x1b[48;5;17m"
BG_ICE = "\x1b[48;5;18m"
BG_ICE_FAR = "\x1b[48;5;24m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


class Canvas:
    """Fixed 60x18 character-and-color grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.fgs: list[list[str]] = [["" for _ in range(width)] for _ in range(height)]
        self.bgs: list[list[str]] = [
            [BG_SKY if y < 7 else (BG_ICE_FAR if y < 10 else BG_ICE) for _ in range(width)]
            for y in range(height)
        ]

    def put(self, x: int, y: int, ch: str, fg: str = "", bg: str | None = None) -> None:
        """Place a single 1-column character on the canvas if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.fgs[y][x] = fg
            if bg is not None:
                self.bgs[y][x] = bg

    def text(self, x: int, y: int, s: str, fg: str = "", bg: str | None = None) -> None:
        """Draw a string horizontally, clipping at canvas bounds."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, fg=fg, bg=bg)

    def render(self, use_color: bool = True) -> str:
        """Serialize the canvas to lines, optionally with ANSI colors."""
        lines: list[str] = []
        for y in range(self.height):
            if not use_color:
                lines.append("".join(self.chars[y]))
                continue
            parts: list[str] = []
            prev_style = ""
            for x in range(self.width):
                style = self.bgs[y][x] + self.fgs[y][x]
                if style != prev_style:
                    parts.append(RESET + style if prev_style else style)
                    prev_style = style
                parts.append(self.chars[y][x])
            if prev_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def _draw_sky_and_shore(c: Canvas, tick: int) -> None:
    # Twinkling stars in upper sky (rows 0..4)
    stars = [
        (3, 0, "*"), (11, 1, "."), (18, 0, "+"), (25, 2, "·"),
        (33, 0, "*"), (40, 1, "·"), (47, 0, "+"), (56, 2, "."),
        (7, 2, "·"), (15, 3, "*"), (29, 1, "."), (44, 3, "*"),
        (22, 3, "·"), (37, 2, "+"), (57, 0, "*"),
    ]
    for idx, (sx, sy, ch) in enumerate(stars):
        bright = (tick + idx * 3) % 7 < 5
        fg = FG_SKY_STAR if bright else FG_SNOW_DIM
        c.put(sx, sy, ch, fg=fg)

    # Crescent moon on the upper right
    c.text(50, 1, " ▄▀", FG_MOON)
    c.text(50, 2, " ▀▄", FG_MOON)

    # Distant snowy hills & harbour village on far shore (rows 5..6)
    hills = [
        (0, 5, "▄▄▄", FG_SNOW_CAP),
        (3, 5, "▄███▄", FG_HILL),
        (10, 5, "▄▄", FG_SNOW_CAP),
        (12, 5, "████▄", FG_HILL),
        (17, 5, "▄▄███▄", FG_HILL),
        (23, 5, "▄▄▄", FG_SNOW_CAP),
        (26, 5, "█████▄", FG_HILL),
        (32, 5, "▄▄▄▄", FG_SNOW_CAP),
        (36, 5, "████▄", FG_HILL),
        (41, 5, "▄▄▄", FG_SNOW_CAP),
        (44, 5, "█████▄", FG_HILL),
        (50, 5, "▄▄▄", FG_SNOW_CAP),
        (53, 5, "██████▄", FG_HILL),
    ]
    for hx, hy, seg, fg in hills:
        c.text(hx, hy, seg, fg=fg)

    # Snowy shoreline bank (row 6)
    c.text(0, 6, "▁" * WIDTH, FG_SNOW_CAP)

    # Cozy harbour cottages on far shore (kept clear of sailboat mast at x=36)
    cottages = [(14, 5), (20, 5), (27, 5), (44, 5)]
    for cx, cy in cottages:
        c.text(cx, cy, "▄█▄", FG_COTTAGE)
        c.put(cx + 1, cy + 1, "▪", FG_WINDOW)
        c.put(cx, cy + 1, "▄", FG_SNOW_CAP)
        c.put(cx + 2, cy + 1, "▄", FG_SNOW_CAP)

    # Lighthouse on left headland (x=4..6, y=2..6)
    c.put(5, 2, "▲", FG_LIGHTHOUSE_R)
    lamp_on = (tick % 6) < 4
    c.put(5, 3, "◉" if lamp_on else "○", FG_BEAM if lamp_on else FG_SNOW_DIM)
    c.put(5, 4, "█", FG_LIGHTHOUSE_W)
    c.put(5, 5, "█", FG_LIGHTHOUSE_R)
    c.text(4, 6, "▄█▄", FG_SNOW_CAP)

    # Lighthouse sweeping beam
    beam_phase = tick % 6
    if beam_phase in (0, 1):
        c.text(6, 3, "─══", FG_BEAM)
    elif beam_phase in (2, 3):
        c.text(6, 2, " ╱", FG_BEAM)
        c.put(6, 3, "╱", FG_BEAM)


def _draw_ice_and_pier(c: Canvas, tick: int) -> None:
    # Frozen harbour ice texture (rows 7..17), placed clear of boat silhouettes
    ice_marks = [
        (2, 8, "~"), (10, 7, "─"), (27, 7, "~"), (48, 8, "─"),
        (3, 12, "╱"), (4, 11, "─"), (25, 10, "~"), (45, 9, "─"),
        (54, 15, "~"), (8, 15, "─"), (30, 15, "~"), (44, 15, "─"),
        (4, 16, "─"), (33, 16, "~"), (55, 16, "─"), (11, 17, "─"),
        (39, 17, "~"), (50, 17, "─"),
    ]
    for ix, iy, ch in ice_marks:
        c.put(ix, iy, ch, FG_ICE_CRACK)

    # Wooden pier on the right side (rows 11..13)
    c.text(49, 11, "▄▄▄▄▄▄▄▄▄▄▄", FG_SNOW_CAP)
    c.text(49, 12, "███████████", FG_PIER)
    for px in (50, 54, 58):
        c.put(px, 13, "│", FG_PIER_DARK)
    # Pier lantern post & reflection on the ice
    c.put(50, 9, "┬", FG_PIER_DARK)
    c.put(50, 10, "│", FG_PIER_DARK)
    lantern_fg = FG_WINDOW if (tick % 4) != 3 else FG_BEAM
    c.put(49, 9, "◉", lantern_fg)
    c.put(49, 14, "░", FG_WINDOW)


def _draw_light_string(
    c: Canvas,
    points: Sequence[tuple[int, int]],
    tick: int,
    phase_offset: int = 0,
    reflect_y: int | None = None,
    reflect_rows: int = 2,
) -> None:
    """Draw a string of twinkling fairy lights and optional ice reflections."""
    for idx, (lx, ly) in enumerate(points):
        bright_fg, dim_fg = LIGHT_PALETTE[(idx + phase_offset) % len(LIGHT_PALETTE)]
        is_bright = ((tick + idx + phase_offset) % 3) != 0
        fg = bright_fg if is_bright else dim_fg
        ch = "•" if is_bright else "·"
        c.put(lx, ly, ch, fg=fg)
        if reflect_y is not None and is_bright:
            ry = reflect_y + (idx % reflect_rows)
            if 7 <= ry < HEIGHT:
                c.put(lx, ry, "░", fg=dim_fg)


def _draw_trawler(c: Canvas, tick: int) -> None:
    """Draw a cozy fishing trawler on the left-center ice (x=8..23, y=7..12)."""
    # Chimney smoke drifting up
    smoke_shift = tick % 3
    c.put(13 + (1 if smoke_shift == 1 else 0), 7, "°", FG_SMOKE)
    c.put(13 + (1 if smoke_shift == 2 else 0), 6, "·", FG_SMOKE)

    # Mast & cabin
    c.put(17, 7, "│", FG_MAST)
    c.put(17, 8, "┼", FG_MAST)
    c.put(13, 8, "╻", FG_PIER_DARK)  # chimney
    c.text(14, 9, "╭───╮", FG_CABIN)
    c.text(14, 10, "│▪ ▪│", FG_CABIN)
    c.put(15, 10, "▪", FG_WINDOW)
    c.put(17, 10, "▪", FG_WINDOW)

    # Rigging stays
    c.put(12, 9, "╱", FG_MAST)
    c.put(20, 9, "╲", FG_MAST)

    # Hull
    c.text(9, 11, "╲▄▄▄▄▄▄▄▄▄▄▄▄▄╱", FG_HULL_BLUE)
    c.text(10, 12, "╰───────────╯", FG_HULL_RED)

    # Fairy lights draped from masthead to bow & stern and along gunwale
    lights = [
        (17, 7), (15, 8), (13, 9), (11, 10),
        (19, 8), (21, 9), (22, 10),
        (10, 11), (12, 11), (14, 11), (16, 11), (18, 11), (20, 11), (22, 11),
    ]
    _draw_light_string(c, lights, tick, phase_offset=0, reflect_y=13, reflect_rows=1)


def _draw_sailboat(c: Canvas, tick: int) -> None:
    """Draw a tall-masted sailboat in the center-right (x=28..45, y=4..12)."""
    # Tall mast & yardarms
    for my in range(5, 11):
        c.put(36, my, "│", FG_MAST)
    c.put(36, 4, "★", FG_BEAM if tick % 2 == 0 else FG_MOON)
    c.text(33, 7, "───┼───", FG_MAST)

    # Hull
    c.text(29, 11, "╲▄▄▄▄▄▄▄▄▄▄▄▄▄╱", FG_HULL_RED)
    c.text(30, 12, "╰───────────╯", FG_HULL_WOOD)

    # Cascading fairy lights down the forestay, backstay, and hull
    lights = [
        (35, 5), (34, 6), (32, 7), (31, 8), (30, 9), (29, 10),
        (37, 5), (38, 6), (40, 7), (41, 8), (42, 9), (43, 10),
        (31, 11), (33, 11), (35, 11), (37, 11), (39, 11), (41, 11), (43, 11),
    ]
    _draw_light_string(c, lights, tick, phase_offset=2, reflect_y=13)


def _draw_dinghy(c: Canvas, tick: int) -> None:
    """Draw a small foreground rowboat on the lower-left ice (x=17..28, y=14..16)."""
    c.text(18, 15, "╲▄▄▄▄▄▄▄╱", FG_HULL_WOOD)
    c.text(19, 16, "╰─────╯", FG_HULL_BLUE)
    c.put(22, 14, "│", FG_MAST)

    lights = [
        (22, 14), (20, 14), (24, 14),
        (19, 15), (21, 15), (23, 15), (25, 15),
    ]
    _draw_light_string(c, lights, tick, phase_offset=4, reflect_y=17, reflect_rows=1)


def _draw_snowfall(c: Canvas, tick: int) -> None:
    """Overlay gentle falling snowflakes across the scene."""
    flakes = [
        (2, 1), (9, 3), (16, 2), (24, 0), (31, 4), (39, 2), (46, 1), (55, 3),
        (6, 7), (14, 13), (26, 8), (35, 14), (47, 9), (57, 6), (3, 15), (42, 16),
    ]
    for idx, (fx0, fy0) in enumerate(flakes):
        fy = (fy0 + tick) % HEIGHT
        drift = (tick // 2 + idx) % 3 - 1
        fx = (fx0 + drift) % WIDTH
        # Only draw snow on empty/water/sky cells so boat lights stay crisp
        if c.chars[fy][fx] in (" ", "~", "─"):
            ch = "*" if idx % 3 == 0 else "·"
            c.put(fx, fy, ch, FG_SNOW if idx % 2 == 0 else FG_SNOW_DIM)


def render_frame(tick: int = 0, use_color: bool = True) -> str:
    """Render one 60x18 frame of the frozen harbour."""
    c = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_shore(c, tick)
    _draw_ice_and_pier(c, tick)
    _draw_trawler(c, tick)
    _draw_sailboat(c, tick)
    _draw_dinghy(c, tick)
    _draw_snowfall(c, tick)
    return c.render(use_color=use_color)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A frozen harbour with boats covered in lights."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the frozen harbour animation or print a single frame."""
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_frame(tick=1, use_color=True) + "\n")
        sys.stdout.flush()
        return 0

    tick = 0
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while True:
            sys.stdout.write(HOME_CURSOR + render_frame(tick=tick, use_color=True))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.25)
    except KeyboardInterrupt:
        return 0
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    raise SystemExit(main())
