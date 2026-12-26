#!/usr/bin/env python3
"""A frozen harbour with boats covered in festive lights."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from dataclasses import dataclass

COLS = 60
ROWS = 18
FRAME_DELAY = 0.14

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

# ANSI 256-color foreground helpers (with dark night/ice backgrounds where helpful)
FG_SKY_STAR = "\x1b[38;5;229m"
FG_SNOW = "\x1b[38;5;255m"
FG_SNOW_DIM = "\x1b[38;5;250m"
FG_ICE = "\x1b[38;5;159m"
FG_ICE_CRACK = "\x1b[38;5;117m"
FG_WATER = "\x1b[38;5;33m"
FG_WATER_DARK = "\x1b[38;5;24m"
FG_ROCK = "\x1b[38;5;240m"
FG_WOOD = "\x1b[38;5;137m"
FG_ROOF = "\x1b[38;5;245m"
FG_COTTAGE = "\x1b[38;5;238m"
FG_WARM_WINDOW = "\x1b[38;5;220m"
FG_LIGHTHOUSE = "\x1b[38;5;254m"
FG_LIGHTHOUSE_RED = "\x1b[38;5;196m"
FG_BEAM = "\x1b[38;5;228m"
FG_SMOKE = "\x1b[38;5;247m"
FG_MAST = "\x1b[38;5;180m"
FG_HULL_TRAWLER = "\x1b[38;5;160m"
FG_HULL_SCHOONER = "\x1b[38;5;39m"
FG_HULL_DINGHY = "\x1b[38;5;34m"
FG_DECK = "\x1b[38;5;252m"
FG_PINE = "\x1b[38;5;29m"
FG_PINE_SNOW = "\x1b[38;5;195m"

# Festive fairy light palette (colour + dim reflection colour)
LIGHT_COLORS = [
    ("\x1b[38;5;196m", "\x1b[38;5;124m"),  # Red
    ("\x1b[38;5;46m", "\x1b[38;5;28m"),    # Green
    ("\x1b[38;5;226m", "\x1b[38;5;178m"),  # Gold
    ("\x1b[38;5;51m", "\x1b[38;5;37m"),    # Cyan
    ("\x1b[38;5;201m", "\x1b[38;5;127m"),  # Magenta
    ("\x1b[38;5;214m", "\x1b[38;5;166m"),  # Amber
]


@dataclass
class Cell:
    ch: str = " "
    style: str = ""


class Canvas:
    """Fixed-size 60x18 terminal character buffer."""

    def __init__(self, cols: int = COLS, rows: int = ROWS) -> None:
        self.cols = cols
        self.rows = rows
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(cols)] for _ in range(rows)
        ]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        if 0 <= x < self.cols and 0 <= y < self.rows and len(ch) == 1:
            self.grid[y][x] = Cell(ch=ch, style=style)

    def put_str(self, x: int, y: int, text: str, style: str = "") -> None:
        for idx, ch in enumerate(text):
            self.put(x + idx, y, ch, style)

    def render(self) -> list[str]:
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            current_style = ""
            for cell in row:
                if cell.style != current_style:
                    if current_style:
                        parts.append(RESET)
                    if cell.style:
                        parts.append(cell.style)
                    current_style = cell.style
                parts.append(cell.ch)
            if current_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


# Deterministic snow particles: (start_x, start_y, speed_div, char)
SNOW_FLAKES = [
    (3, 0, 2, "·"),
    (11, 1, 1, "*"),
    (18, 0, 2, "·"),
    (24, 2, 1, "·"),
    (31, 0, 2, "*"),
    (39, 1, 1, "·"),
    (45, 0, 2, "·"),
    (52, 2, 1, "*"),
    (57, 1, 2, "·"),
    (7, 3, 2, "·"),
    (15, 4, 1, "*"),
    (28, 3, 2, "·"),
    (42, 4, 1, "·"),
    (50, 3, 2, "*"),
]

# Stars: (x, y, phase)
STARS = [
    (1, 0, 0),
    (9, 1, 2),
    (14, 0, 4),
    (22, 1, 1),
    (29, 0, 3),
    (35, 1, 5),
    (41, 0, 2),
    (48, 0, 0),
    (55, 1, 4),
    (58, 2, 1),
    (19, 2, 3),
    (44, 2, 5),
]

# Festive light coordinates for each boat: (x, y, color_offset)
TRAWLER_LIGHTS = [
    (13, 9, 0),
    (14, 8, 1),
    (16, 7, 2),
    (17, 6, 3),
    (18, 5, 4),
    (19, 6, 5),
    (20, 7, 0),
    (21, 8, 1),
    (22, 9, 2),
    (13, 10, 3),
    (15, 10, 4),
    (17, 10, 5),
    (19, 10, 0),
    (21, 10, 1),
    (23, 10, 2),
]

SCHOONER_LIGHTS = [
    (27, 9, 0),
    (28, 8, 1),
    (29, 7, 2),
    (30, 6, 3),
    (31, 5, 4),
    (32, 4, 5),
    (34, 3, 0),
    (36, 2, 1),
    (38, 3, 2),
    (39, 4, 3),
    (40, 5, 4),
    (41, 6, 5),
    (42, 7, 0),
    (43, 8, 1),
    (44, 9, 2),
    (28, 10, 3),
    (30, 10, 4),
    (32, 10, 5),
    (34, 10, 0),
    (36, 10, 1),
    (38, 10, 2),
    (40, 10, 3),
    (42, 10, 4),
    (44, 10, 5),
]

DINGHY_LIGHTS = [
    (48, 10, 2),
    (50, 9, 3),
    (52, 8, 4),
    (54, 9, 5),
    (56, 10, 0),
    (49, 11, 1),
    (51, 11, 2),
    (53, 11, 3),
    (55, 11, 4),
]


def _draw_sky_and_snow(canvas: Canvas, tick: int) -> None:
    """Draw twinkling stars and gently falling snow."""
    for sx, sy, phase in STARS:
        twinkle = (tick + phase) % 8
        if twinkle in (0, 1):
            canvas.put(sx, sy, "✦", FG_SKY_STAR)
        elif twinkle in (2, 3, 4, 5):
            canvas.put(sx, sy, "·", FG_SNOW_DIM)
        else:
            canvas.put(sx, sy, "+", FG_SKY_STAR)

    # Crescent moon in upper right
    canvas.put(52, 1, "☾", FG_BEAM)

    for fx, fy, speed_div, ch in SNOW_FLAKES:
        y = (fy + (tick // speed_div)) % 14
        sway = ((tick // 3) + fx) % 3 - 1
        x = (fx + sway) % COLS
        canvas.put(x, y, ch, FG_SNOW if ch == "*" else FG_SNOW_DIM)


def _draw_harbour_backdrop(canvas: Canvas, tick: int) -> None:
    """Draw the snowy lighthouse headland, distant cottages, and piers."""
    # Lighthouse on left headland
    canvas.put_str(3, 1, "▄█▄", FG_LIGHTHOUSE)
    canvas.put_str(3, 2, "█", FG_LIGHTHOUSE)
    canvas.put(4, 2, "✦" if tick % 4 < 2 else "*", FG_BEAM)
    canvas.put_str(5, 2, "█", FG_LIGHTHOUSE)
    canvas.put_str(3, 3, "█▓█", FG_LIGHTHOUSE_RED)
    canvas.put_str(3, 4, "█░█", FG_LIGHTHOUSE)
    canvas.put_str(2, 5, "▄███▄", FG_SNOW)
    canvas.put_str(0, 6, "▄███████▄", FG_ROCK)
    canvas.put_str(1, 6, "▀▀▀▀▀", FG_SNOW)

    # Animated lighthouse beam
    beam_len = 5 + (tick % 4)
    for i in range(beam_len):
        bx = 7 + i
        ch = "─" if i < 2 else ("·" if (i + tick) % 2 == 0 else " ")
        if ch != " ":
            canvas.put(bx, 2, ch, FG_BEAM)

    # Snowy pine trees near cottages on right shore
    canvas.put(46, 5, "▲", FG_PINE_SNOW)
    canvas.put(46, 6, "▲", FG_PINE)
    canvas.put(58, 5, "▲", FG_PINE_SNOW)
    canvas.put(58, 6, "▲", FG_PINE)

    # Distant harbour cottages (rows 5-6)
    canvas.put_str(48, 5, "▄██▄", FG_ROOF)
    canvas.put_str(48, 6, "█▪▓█", FG_COTTAGE)
    canvas.put(49, 6, "▪", FG_WARM_WINDOW)
    canvas.put(50, 6, "▓", FG_WARM_WINDOW)

    canvas.put_str(53, 5, "▄█▄", FG_ROOF)
    canvas.put_str(53, 6, "█▪█", FG_COTTAGE)
    canvas.put(54, 6, "▪", FG_WARM_WINDOW)

    # Left wooden pier & lantern
    canvas.put_str(0, 7, "══════════╤", FG_WOOD)
    canvas.put_str(0, 8, "  │   │   │", FG_WOOD)
    canvas.put(9, 5, "•" if tick % 6 < 4 else "✦", FG_WARM_WINDOW)
    canvas.put(9, 6, "│", FG_WOOD)

    # Right wooden jetty & lantern
    canvas.put_str(47, 7, "╤════════════", FG_WOOD)
    canvas.put_str(47, 8, "│   │   │    ", FG_WOOD)
    canvas.put(47, 5, "•" if (tick + 3) % 6 < 4 else "✦", FG_WARM_WINDOW)
    canvas.put(47, 6, "│", FG_WOOD)


def _draw_boats(canvas: Canvas, tick: int) -> None:
    """Draw the three boats with cabins, masts, smoke, and festive lights."""
    # 1. Cozy Trawler (left-center, cols 11-24)
    # Smokestack + smoke wisps
    canvas.put(15, 7, "║", FG_ROCK)
    smoke_chars = ["·", "~", "°"]
    for step in range(3):
        sy = 6 - step
        sx = 15 + ((tick + step) % 2)
        canvas.put(sx, sy, smoke_chars[(tick + step) % 3], FG_SMOKE)

    # Mast & wheelhouse
    canvas.put(18, 5, "│", FG_MAST)
    canvas.put(18, 6, "│", FG_MAST)
    canvas.put(18, 7, "│", FG_MAST)
    canvas.put_str(16, 8, "┌───┐", FG_DECK)
    canvas.put_str(16, 9, "│▪▪ │", FG_DECK)
    canvas.put(17, 9, "▪", FG_WARM_WINDOW)
    canvas.put(18, 9, "▪", FG_WARM_WINDOW)

    # Trawler hull
    canvas.put_str(12, 10, "╲═══════════╱", FG_DECK)
    canvas.put_str(13, 11, "╲█████████╱", FG_HULL_TRAWLER)
    canvas.put_str(14, 12, "─────────", FG_WATER)

    # 2. Tall Schooner (center-right, cols 27-45)
    for y in range(2, 10):
        canvas.put(36, y, "│", FG_MAST)
    for y in range(4, 10):
        canvas.put(31, y, "│", FG_MAST)
    canvas.put_str(32, 9, "┌─▪─┴─▪─┐", FG_DECK)
    canvas.put(34, 9, "▪", FG_WARM_WINDOW)
    canvas.put(38, 9, "▪", FG_WARM_WINDOW)
    canvas.put_str(27, 10, "╲═════════════════╱", FG_DECK)
    canvas.put_str(28, 11, "╲███████████████╱", FG_HULL_SCHOONER)
    canvas.put_str(29, 12, "───────────────", FG_WATER)

    # 3. Harbour Dinghy (right, cols 48-56)
    canvas.put(52, 8, "│", FG_MAST)
    canvas.put(52, 9, "│", FG_MAST)
    canvas.put(52, 10, "│", FG_MAST)
    canvas.put_str(48, 11, "╲═══════╱", FG_DECK)
    canvas.put_str(49, 12, "╲█████╱", FG_HULL_DINGHY)

    # Overlay twinkling fairy lights on all three boats
    all_lights = TRAWLER_LIGHTS + SCHOONER_LIGHTS + DINGHY_LIGHTS
    for lx, ly, offset in all_lights:
        color_idx = (offset + (tick // 3)) % len(LIGHT_COLORS)
        fg, _ = LIGHT_COLORS[color_idx]
        bright = (tick + offset) % 5 != 0
        glyph = "•" if bright else "·"
        canvas.put(lx, ly, glyph, fg)


def _draw_ice_and_reflections(canvas: Canvas, tick: int) -> None:
    """Draw the frozen harbour ice sheet, open water leads, and reflections."""
    # Base ice & open water on rows 12-17
    ice_patterns = [
        (12, "░ ·  ░   ░  ·  ░      ·   ░       ·   ░  ·       ░   ·  ░  "),
        (13, " ░ ╱░  ·  ░   ~~~ ≈ ~~~~  ░  ~~~ ≈≈ ~~~  ░  ·  ~~~ ≈ ~~  ░ "),
        (14, "░ ╱  · ░   ░  ≈  ~  ≈  ~   ░  ~  ≈  ~   ░  ╱ ░  ~  ≈  ~ ░  "),
        (15, " ·  ░  ╲  ░  ·  ░   ·  ░  ·   ░   ·  ░  · ╱  ·  ░   ·  ░   "),
        (16, "░  ·   ░ ╲  ·  ░  ·   ░   ·  ░  ·   ░   ·   ░  ·  ░   ·  ░ "),
        (17, "▄▓░  ·  ░  ·  ░   ·  ░  ·   ░  ·  ░   ·  ░  ·  ░   ·  ░ ▓▄ "),
    ]

    for y, pattern in ice_patterns:
        for x in range(COLS):
            ch = pattern[x] if x < len(pattern) else " "
            # Don't overwrite boat hulls on row 12
            if y == 12 and canvas.grid[y][x].ch != " ":
                continue
            if ch in ("~", "≈"):
                wave_ch = "~" if (x + tick) % 3 == 0 else ch
                canvas.put(x, y, wave_ch, FG_WATER if wave_ch == "~" else FG_WATER_DARK)
            elif ch in ("╱", "╲"):
                canvas.put(x, y, ch, FG_ICE_CRACK)
            elif ch in ("▄", "▓"):
                canvas.put(x, y, ch, FG_SNOW)
            elif ch in ("░", "·"):
                canvas.put(x, y, ch, FG_ICE)

    # Shimmering coloured reflections beneath the boats' lights
    all_lights = TRAWLER_LIGHTS + SCHOONER_LIGHTS + DINGHY_LIGHTS
    for lx, ly, offset in all_lights:
        # Only reflect the lower/outer lights for clean vertical shimmer
        if ly < 9:
            continue
        color_idx = (offset + (tick // 3)) % len(LIGHT_COLORS)
        _, ref_fg = LIGHT_COLORS[color_idx]
        for depth in range(1, 4):
            ry = 12 + depth
            if ry >= ROWS - 1:
                break
            shimmer = (tick + offset + depth) % 4
            if shimmer == 0:
                canvas.put(lx, ry, "│", ref_fg)
            elif shimmer in (1, 2):
                canvas.put(lx, ry, ":" if depth == 1 else "·", ref_fg)


def render_frame(tick: int = 0) -> list[str]:
    """Render a single 60x18 frame for the given animation tick."""
    canvas = Canvas(COLS, ROWS)
    _draw_sky_and_snow(canvas, tick)
    _draw_harbour_backdrop(canvas, tick)
    _draw_boats(canvas, tick)
    _draw_ice_and_reflections(canvas, tick)
    return canvas.render()


def run_once(tick: int = 2) -> None:
    """Print one finished colour picture and exit."""
    for line in render_frame(tick=tick):
        sys.stdout.write(line + "\n")
    sys.stdout.flush()


def run_animation() -> int:
    """Run the live harbour animation until Ctrl+C / SIGTERM."""
    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()

    tick = 0
    try:
        while running:
            frame = "\n".join(render_frame(tick=tick))
            sys.stdout.write(HOME_CURSOR + frame + "\n")
            sys.stdout.flush()
            tick += 1
            time.sleep(FRAME_DELAY)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A frozen harbour with boats covered in festive lights."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
