#!/usr/bin/env python3
"""Three candles in a window with a cat's silhouette behind."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 58
HEIGHT = 17

# Window interior bounds (inside the wooden frame)
WIN_LEFT = 4
WIN_RIGHT = 53
WIN_TOP = 1
WIN_BOTTOM = 13

# ANSI 256-color helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
HOME = "\x1b[H"

# Palette (256-color indices)
BG_WALL = 234       # dark cozy room wall
BG_SKY = 17         # deep midnight blue
BG_SKY_GLOW = 18    # slightly lighter night blue near moon/candles
BG_CAT = 232        # near-black silhouette
FG_CAT = 233        # dark silhouette edge
FG_CAT_EYE = 220    # warm golden cat eyes
FG_FRAME = 130      # warm wood frame
FG_FRAME_HI = 173   # wood highlight
FG_SILL = 94        # darker wood sill
FG_MULLION = 238    # subtle window bar
FG_STAR = 229       # pale starlight
FG_SNOW = 195       # soft icy white
FG_MOON = 229       # pale warm moon
FG_WAX = 254        # cream candle wax
FG_WAX_SHADE = 250  # shaded wax
FG_WICK = 236       # dark wick
FG_HOLDER = 178     # brass candle holder
FG_FLAME_CORE = 231 # white-hot core
FG_FLAME_MID = 220  # bright gold
FG_FLAME_OUT = 208  # warm orange
FG_GLOW = 214       # soft amber glow
FG_HOLLY = 28       # dark green holly
FG_BERRY = 196      # bright red berry
FG_TEXT = 248       # muted caption text


@dataclass
class Cell:
    ch: str = " "
    fg: int | None = None
    bg: int | None = None
    bold: bool = False


class Canvas:
    """Fixed-size 2D terminal cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(width)] for _ in range(height)
        ]

    def put(
        self,
        x: int,
        y: int,
        ch: str,
        fg: int | None = None,
        bg: int | None = None,
        bold: bool = False,
        keep_bg: bool = False,
    ) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            cell = self.grid[y][x]
            cell.ch = ch
            if fg is not None:
                cell.fg = fg
            if not keep_bg and bg is not None:
                cell.bg = bg
            cell.bold = bold

    def put_text(
        self,
        x: int,
        y: int,
        text: str,
        fg: int | None = None,
        bg: int | None = None,
        bold: bool = False,
        keep_bg: bool = False,
    ) -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, fg=fg, bg=bg, bold=bold, keep_bg=keep_bg)

    def fill_rect(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        ch: str = " ",
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        for y in range(max(0, y0), min(self.height, y1 + 1)):
            for x in range(max(0, x0), min(self.width, x1 + 1)):
                self.grid[y][x] = Cell(ch=ch, fg=fg, bg=bg)

    def render(self) -> str:
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            cur_fg: int | None = -1
            cur_bg: int | None = -1
            cur_bold: bool = False
            for cell in row:
                if (
                    cell.fg != cur_fg
                    or cell.bg != cur_bg
                    or cell.bold != cur_bold
                ):
                    codes: list[str] = ["0"]
                    if cell.bold:
                        codes.append("1")
                    if cell.fg is not None:
                        codes.append(f"38;5;{cell.fg}")
                    if cell.bg is not None:
                        codes.append(f"48;5;{cell.bg}")
                    parts.append(f"\x1b[{';'.join(codes)}m")
                    cur_fg = cell.fg
                    cur_bg = cell.bg
                    cur_bold = cell.bold
                parts.append(cell.ch)
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


# Precomputed star positions inside the window: (x, y, phase)
STARS = [
    (16, 2, 3),
    (22, 4, 5),
    (34, 2, 2),
    (41, 3, 4),
    (48, 2, 1),
    (8, 6, 6),
    (46, 6, 2),
    (18, 7, 4),
    (44, 8, 1),
]

# Precomputed snowflakes: (start_x, start_y, speed_div, phase)
SNOWFLAKES = [
    (7, 2, 3, 0),
    (13, 5, 4, 1),
    (19, 1, 3, 2),
    (25, 3, 5, 0),
    (32, 4, 3, 1),
    (39, 2, 4, 2),
    (45, 5, 3, 0),
    (50, 1, 4, 3),
    (10, 8, 5, 2),
    (49, 7, 3, 1),
]


def draw_night_sky(canvas: Canvas, tick: int) -> None:
    """Fill window interior with night sky, moon, twinkling stars, and snow."""
    canvas.fill_rect(WIN_LEFT, WIN_TOP, WIN_RIGHT, WIN_BOTTOM, ch=" ", bg=BG_SKY)

    # Crescent moon in upper-left pane
    moon_x, moon_y = 9, 2
    canvas.put_text(moon_x, moon_y, " ▄▀", fg=FG_MOON, bg=BG_SKY, bold=True)
    canvas.put_text(moon_x, moon_y + 1, "█  ", fg=FG_MOON, bg=BG_SKY, bold=True)
    canvas.put_text(moon_x, moon_y + 2, " ▀▄", fg=FG_MOON, bg=BG_SKY, bold=True)

    # Twinkling stars
    for sx, sy, phase in STARS:
        state = (tick // 4 + phase) % 6
        if state == 0:
            ch, bold = "✦", True
        elif state in (1, 2, 4):
            ch, bold = "·", False
        else:
            ch, bold = "*", False
        canvas.put(sx, sy, ch, fg=FG_STAR, bg=BG_SKY, bold=bold)

    # Drifting snowflakes
    sky_h = WIN_BOTTOM - WIN_TOP
    for fx, fy, div, phase in SNOWFLAKES:
        y = WIN_TOP + ((fy + (tick // div)) % sky_h)
        drift = int(round(math.sin((tick + phase * 3) * 0.25)))
        x = WIN_LEFT + ((fx - WIN_LEFT + drift) % (WIN_RIGHT - WIN_LEFT + 1))
        ch = "*" if (x + y) % 3 == 0 else "·"
        canvas.put(x, y, ch, fg=FG_SNOW, bg=BG_SKY)


def draw_mullions(canvas: Canvas) -> None:
    """Draw thin window pane dividers behind the cat and candles."""
    mid_x = (WIN_LEFT + WIN_RIGHT) // 2
    mid_y = 7
    for y in range(WIN_TOP, WIN_BOTTOM + 1):
        canvas.put(mid_x, y, "│", fg=FG_MULLION, keep_bg=True)
    for x in range(WIN_LEFT, WIN_RIGHT + 1):
        canvas.put(x, mid_y, "─", fg=FG_MULLION, keep_bg=True)
    canvas.put(mid_x, mid_y, "┼", fg=FG_MULLION, keep_bg=True)


def draw_cat_silhouette(canvas: Canvas, tick: int) -> None:
    """Draw a sitting cat silhouette behind the candles with blinking eyes and swaying tail."""
    # Cat positioned in the right pane, clearly separated from the candles
    cx = 34

    # Pointed ears (y=5)
    canvas.put(cx - 2, 5, "◢", fg=BG_CAT, bg=BG_SKY)
    canvas.put(cx - 1, 5, "◣", fg=BG_CAT, bg=BG_SKY)
    canvas.put(cx + 1, 5, "◢", fg=BG_CAT, bg=BG_SKY)
    canvas.put(cx + 2, 5, "◣", fg=BG_CAT, bg=BG_SKY)

    # Head (y=6, y=7)
    canvas.put_text(cx - 2, 6, "█████", fg=FG_CAT, bg=BG_CAT)
    canvas.put_text(cx - 2, 7, "█████", fg=FG_CAT, bg=BG_CAT)

    # Blinking eyes at y=6
    blink = (tick % 38) in (35, 36)
    eye_ch = "─" if blink else "●"
    canvas.put(cx - 1, 6, eye_ch, fg=FG_CAT_EYE, bg=BG_CAT, bold=not blink)
    canvas.put(cx + 1, 6, eye_ch, fg=FG_CAT_EYE, bg=BG_CAT, bold=not blink)

    # Neck & shoulders (y=8)
    canvas.put(cx - 2, 8, "◢", fg=BG_CAT, bg=BG_SKY)
    canvas.put_text(cx - 1, 8, "███", fg=FG_CAT, bg=BG_CAT)
    canvas.put(cx + 2, 8, "◣", fg=BG_CAT, bg=BG_SKY)

    # Torso (y=9..12)
    for y in range(9, 13):
        canvas.put_text(cx - 3, y, "███████", fg=FG_CAT, bg=BG_CAT)
    # Round off top of torso corners
    canvas.put(cx - 3, 9, "◢", fg=BG_CAT, bg=BG_SKY)
    canvas.put(cx + 3, 9, "◣", fg=BG_CAT, bg=BG_SKY)

    # Gently swaying tail curling to the right (cols 38..40)
    sway = (tick // 3) % 4
    if sway in (0, 3):
        canvas.put_text(cx + 4, 12, "▄▄", fg=BG_CAT, bg=BG_SKY)
        canvas.put_text(cx + 6, 11, "▀", fg=BG_CAT, bg=BG_SKY)
    elif sway == 1:
        canvas.put_text(cx + 4, 12, "▄▄▄", fg=BG_CAT, bg=BG_SKY)
    else:
        canvas.put_text(cx + 4, 12, "▄▄", fg=BG_CAT, bg=BG_SKY)
        canvas.put(cx + 5, 11, "▄", fg=BG_CAT, bg=BG_SKY)


def draw_candle(
    canvas: Canvas,
    cx: int,
    top_y: int,
    base_y: int,
    tick: int,
    phase: int,
) -> None:
    """Draw one candle with flickering flame, glow, wax body, and holder."""
    # Flame flickers between lean-left, upright, lean-right
    flicker = (tick // 2 + phase) % 5
    flame_dx = -1 if flicker == 1 else (1 if flicker == 3 else 0)
    flame_y = top_y - 2
    wick_y = top_y - 1

    # Soft glow halo around flame
    for dy in (-1, 0, 1):
        for dx in (-2, -1, 0, 1, 2):
            if dx == 0 and dy == 0:
                continue
            gx, gy = cx + dx, flame_y + dy
            if WIN_LEFT <= gx <= WIN_RIGHT and WIN_TOP <= gy <= WIN_BOTTOM:
                cell = canvas.grid[gy][gx]
                # Only tint sky/mullion, don't erase cat silhouette
                if cell.bg != BG_CAT and cell.ch in (" ", "│", "─", "·"):
                    glow_ch = "·" if abs(dx) + abs(dy) <= 2 and (tick + dx + phase) % 2 == 0 else cell.ch
                    canvas.put(gx, gy, glow_ch, fg=FG_GLOW, bg=BG_SKY_GLOW)

    # Outer tip sways gently while base stays anchored above the wick
    tip_ch = ")" if flame_dx < 0 else ("(" if flame_dx > 0 else "^")
    canvas.put(cx + flame_dx, flame_y - 1, tip_ch, fg=FG_FLAME_OUT, keep_bg=True, bold=True)
    canvas.put(cx, flame_y, "♦", fg=FG_FLAME_MID, keep_bg=True, bold=True)

    # Wick
    canvas.put(cx, wick_y, "│", fg=FG_WICK, keep_bg=True)

    # Wax body (3 chars wide)
    for y in range(top_y, base_y):
        if y == top_y:
            canvas.put_text(cx - 1, y, "▄█▄", fg=FG_WAX, bg=BG_SKY)
        else:
            canvas.put(cx - 1, y, "█", fg=FG_WAX, bg=FG_WAX)
            canvas.put(cx, y, "█", fg=FG_WAX, bg=FG_WAX)
            canvas.put(cx + 1, y, "█", fg=FG_WAX_SHADE, bg=FG_WAX_SHADE)

    # Brass holder at base_y
    canvas.put_text(cx - 2, base_y, "╰═══╯", fg=FG_HOLDER, keep_bg=True, bold=True)


def draw_window_frame(canvas: Canvas) -> None:
    """Draw the wooden window frame, sill, and cozy holly accents."""
    # Room wall around window
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if not (WIN_LEFT <= x <= WIN_RIGHT and WIN_TOP <= y <= WIN_BOTTOM):
                if y < 14:
                    canvas.put(x, y, " ", bg=BG_WALL)

    # Top frame
    inner_w = WIN_RIGHT - WIN_LEFT + 1
    canvas.put(WIN_LEFT - 1, 0, "╔", fg=FG_FRAME_HI, bg=BG_WALL, bold=True)
    canvas.put_text(WIN_LEFT, 0, "═" * inner_w, fg=FG_FRAME, bg=BG_WALL)
    canvas.put(WIN_RIGHT + 1, 0, "╗", fg=FG_FRAME_HI, bg=BG_WALL, bold=True)

    # Side frames
    for y in range(WIN_TOP, WIN_BOTTOM + 1):
        canvas.put(WIN_LEFT - 1, y, "║", fg=FG_FRAME, bg=BG_WALL)
        canvas.put(WIN_RIGHT + 1, y, "║", fg=FG_FRAME, bg=BG_WALL)

    # Wooden windowsill (y=14)
    sill_left = WIN_LEFT - 2
    sill_right = WIN_RIGHT + 2
    sill_w = sill_right - sill_left + 1
    canvas.put(sill_left, 14, "╞", fg=FG_FRAME_HI, bg=BG_WALL, bold=True)
    canvas.put_text(sill_left + 1, 14, "═" * (sill_w - 2), fg=FG_FRAME_HI, bg=BG_WALL, bold=True)
    canvas.put(sill_right, 14, "╡", fg=FG_FRAME_HI, bg=BG_WALL, bold=True)

    # Sill shadow / apron (y=15)
    canvas.put_text(sill_left + 1, 15, "▀" * (sill_w - 2), fg=FG_SILL, bg=BG_WALL)

    # Small holly sprigs on outer corners of the sill
    canvas.put_text(sill_left + 2, 13, "♠", fg=FG_HOLLY, bg=BG_SKY)
    canvas.put_text(sill_left + 3, 13, "•", fg=FG_BERRY, bg=BG_SKY, bold=True)
    canvas.put_text(sill_right - 3, 13, "•", fg=FG_BERRY, bg=BG_SKY, bold=True)
    canvas.put_text(sill_right - 2, 13, "♠", fg=FG_HOLLY, bg=BG_SKY)


def render_frame(tick: int, show_hint: bool = True) -> str:
    """Build and render a single animation frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_night_sky(canvas, tick)
    draw_mullions(canvas)
    draw_cat_silhouette(canvas, tick)

    # Three candles on the windowsill (base_y=13), staggered heights
    draw_candle(canvas, cx=14, top_y=9, base_y=13, tick=tick, phase=0)
    draw_candle(canvas, cx=25, top_y=10, base_y=13, tick=tick, phase=2)
    draw_candle(canvas, cx=43, top_y=11, base_y=13, tick=tick, phase=4)

    draw_window_frame(canvas)

    caption = "  Three candles in the window"
    if show_hint:
        right_hint = "[Ctrl+C to quit]  "
        pad = WIDTH - len(caption) - len(right_hint)
        footer = caption + (" " * max(1, pad)) + right_hint
    else:
        footer = caption + (" " * (WIDTH - len(caption)))
    canvas.put_text(0, HEIGHT - 1, footer[:WIDTH], fg=FG_TEXT)

    return canvas.render()


def run_animation(fps: float = 11.0, max_frames: int | None = None) -> None:
    """Run the terminal animation until Ctrl+C or max_frames."""
    delay = 1.0 / fps
    tick = 0
    sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR)
    sys.stdout.flush()
    try:
        while max_frames is None or tick < max_frames:
            frame = render_frame(tick, show_hint=True)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Three candles in a window with a cat's silhouette behind."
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
        print(render_frame(tick=4, show_hint=False))
        return 0

    def _handle_sigint(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, _handle_sigint)
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
