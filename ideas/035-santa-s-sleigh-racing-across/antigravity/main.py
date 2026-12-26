#!/usr/bin/env python3
"""Santa's sleigh racing across a wintry city skyline in the terminal."""

from __future__ import annotations

import argparse
import math
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes (16-color / bright variants for broad terminal compatibility)
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME = "\033[H"
CLEAR_SCREEN = "\033[2J"

C_STAR = "\033[97m"        # bright white
C_STAR_DIM = "\033[94m"    # bright blue / dim star
C_MOON = "\033[93m"        # bright yellow
C_SNOW = "\033[97m"        # bright white
C_TRAIL_GOLD = "\033[93m"  # bright yellow
C_TRAIL_CYAN = "\033[96m"  # bright cyan
C_SANTA_RED = "\033[91m"   # bright red
C_SANTA_HAT = "\033[97m"   # white trim
C_GIFT_GREEN = "\033[92m"  # bright green gift sack
C_SLEIGH = "\033[33m"      # gold/yellow
C_SLEIGH_HI = "\033[93m"   # bright gold
C_REINDEER = "\033[33m"    # warm brown/amber
C_ANTLER = "\033[37m"      # light gray
C_RUDOLPH = "\033[91m"     # bright red nose
C_BLDG_DARK = "\033[34m"   # deep blue
C_BLDG_MID = "\033[90m"    # dark gray
C_BLDG_LIGHT = "\033[36m"  # cyan-slate
C_WINDOW_LIT = "\033[93m"  # warm yellow window
C_WINDOW_OFF = "\033[90m"  # dark window
C_ROOF_SNOW = "\033[97m"   # white snow on roofs
C_BEACON = "\033[91m"      # red rooftop beacon
C_GROUND = "\033[97m"      # snowy street
C_BANNER = "\033[96m"      # cyan footer accent

# Deterministic stars: (x, y, phase, char)
STARS = [
    (3, 1, 0, "*"),
    (11, 2, 2, "."),
    (18, 0, 1, "+"),
    (25, 3, 3, "."),
    (31, 1, 0, "*"),
    (39, 2, 2, "."),
    (44, 0, 1, "+"),
    (56, 3, 3, "*"),
    (7, 5, 1, "."),
    (22, 6, 0, "*"),
    (36, 5, 2, "."),
    (49, 6, 3, "+"),
    (14, 8, 1, "."),
    (29, 7, 2, "*"),
]

# Deterministic snowflakes: (x0, y0, speed_y, drift_x, char)
SNOWFLAKES = [
    (2, 0, 1, -1, "."),
    (9, 4, 1, 0, "*"),
    (16, 2, 1, -1, "."),
    (23, 7, 1, 0, "."),
    (30, 1, 1, -1, "*"),
    (37, 5, 1, 0, "."),
    (45, 3, 1, -1, "."),
    (52, 6, 1, 0, "*"),
    (58, 2, 1, -1, "."),
    (6, 9, 1, 0, "."),
    (20, 11, 1, -1, "*"),
    (41, 10, 1, 0, "."),
]

# City skyline segments repeating seamlessly every 60 columns:
# (width, height, style_color, has_spire, window_pattern)
SKYLINE_BLOCKS = [
    (7, 5, C_BLDG_DARK, False, "o.o"),
    (6, 7, C_BLDG_MID, True, "##"),
    (8, 4, C_BLDG_LIGHT, False, "o..o"),
    (7, 8, C_BLDG_DARK, True, "o#o"),
    (6, 6, C_BLDG_MID, False, "##"),
    (8, 5, C_BLDG_LIGHT, False, "o.oo"),
    (6, 9, C_BLDG_DARK, True, "##"),
    (6, 4, C_BLDG_MID, False, "oo"),
    (6, 6, C_BLDG_LIGHT, False, "o#"),
]


class Canvas:
    """Fixed-size character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" "] * width for _ in range(height)]
        self.colors = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_str(self, x: int, y: int, text: str, color: str = "") -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def to_lines(self) -> list[str]:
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
        return lines


def _draw_moon(canvas: Canvas) -> None:
    moon = [
        "▄▀▀",
        "█  ",
        "▀▄▄",
    ]
    mx, my = canvas.width - 7, 1
    for dy, row in enumerate(moon):
        for dx, ch in enumerate(row):
            if ch != " ":
                canvas.put(mx + dx, my + dy, ch, C_MOON)


def _draw_stars_and_snow(canvas: Canvas, tick: int) -> None:
    for x, y, phase, ch in STARS:
        twinkle = (tick // 3 + phase) % 4
        if twinkle == 0:
            canvas.put(x, y, "+", C_STAR)
        elif twinkle == 2:
            canvas.put(x, y, ch, C_STAR_DIM)
        else:
            canvas.put(x, y, ch, C_STAR)

    for x0, y0, sy, dx, ch in SNOWFLAKES:
        step = tick // 2
        sx = (x0 + step * dx) % canvas.width
        sy_pos = (y0 + step * sy) % (canvas.height - 2)
        canvas.put(sx, sy_pos, ch, C_SNOW)


def _draw_skyline(canvas: Canvas, tick: int) -> None:
    scroll = (tick // 3) % sum(b[0] for b in SKYLINE_BLOCKS)
    total_w = sum(b[0] for b in SKYLINE_BLOCKS)
    ground_y = canvas.height - 2  # row 16

    # Build a 60-col (or wider) skyline by tiling SKYLINE_BLOCKS
    x_cursor = -scroll
    b_idx = 0
    while x_cursor < canvas.width:
        bw, bh, bcol, spire, wpat = SKYLINE_BLOCKS[b_idx % len(SKYLINE_BLOCKS)]
        bx = x_cursor
        top_y = ground_y - bh + 1

        # Draw building body
        for y in range(top_y, ground_y + 1):
            for dx in range(bw):
                px = bx + dx
                if not (0 <= px < canvas.width and 0 <= y < canvas.height):
                    continue
                if dx == 0:
                    canvas.put(px, y, "│", bcol)
                elif dx == bw - 1:
                    canvas.put(px, y, "│", bcol)
                elif y == top_y:
                    canvas.put(px, y, "▀", C_ROOF_SNOW)
                else:
                    # Windows on interior rows
                    if (y - top_y) % 2 == 1 and 1 <= dx <= bw - 2:
                        pat_ch = wpat[(dx - 1 + y) % len(wpat)]
                        lit_flicker = ((tick // 8 + px + y) % 11) == 0
                        if pat_ch == "#" or (pat_ch == "o" and not lit_flicker):
                            canvas.put(px, y, "▪", C_WINDOW_LIT)
                        else:
                            canvas.put(px, y, "·", C_WINDOW_OFF)
                    else:
                        canvas.put(px, y, "░", bcol)

        # Roof corners
        if 0 <= top_y < canvas.height:
            canvas.put(bx, top_y, "▄", C_ROOF_SNOW)
            canvas.put(bx + bw - 1, top_y, "▄", C_ROOF_SNOW)

        # Optional spire + blinking red beacon
        if spire and top_y - 2 >= 0:
            sx = bx + bw // 2
            canvas.put(sx, top_y - 1, "│", bcol)
            beacon_on = (tick // 4 + b_idx) % 2 == 0
            if beacon_on:
                canvas.put(sx, top_y - 2, "*", C_BEACON)
            else:
                canvas.put(sx, top_y - 2, "╷", bcol)

        x_cursor += bw
        b_idx += 1
        if x_cursor > canvas.width + total_w:
            break

    # Snowy street & festive ground line (rows 16 and 17)
    for x in range(canvas.width):
        canvas.put(x, canvas.height - 2, "▀", C_GROUND)
    footer = "  *  *  Santa's Sleigh over the City  *  *  [Ctrl+C]  "
    pad_left = max(0, (canvas.width - len(footer)) // 2)
    canvas.put_str(0, canvas.height - 1, " " * canvas.width, C_BANNER)
    canvas.put_str(pad_left, canvas.height - 1, footer[: canvas.width], C_BANNER)


def _draw_sleigh_and_reindeer(canvas: Canvas, tick: int) -> None:
    # Sprite is 29 chars wide, 3 rows tall; race left-to-right across the sky
    sprite_w = 29
    x = (tick % (canvas.width + sprite_w + 6)) - sprite_w
    y_base = 3 + round(math.sin(tick * 0.25))

    # Magic stardust trail behind the sleigh
    trail_chars = ["*", "+", ".", "*", "~", "."]
    for i in range(1, 12):
        tx = x - i
        ty = y_base + 1 + ((i + tick) % 2)
        if 0 <= tx < canvas.width:
            ch = trail_chars[(i + tick) % len(trail_chars)]
            col = C_TRAIL_GOLD if (i + tick) % 2 == 0 else C_TRAIL_CYAN
            canvas.put(tx, ty, ch, col)

    # Gallop animation frame for reindeer legs
    gallop = (tick // 2) % 2 == 0
    legs_str = "/\\ /\\   /\\ /\\" if gallop else "|/ \\|   |/ \\|"

    # Row 0: Gift sack, Santa's hat, reindeer antlers
    row0 = [
        (2, "▄", C_GIFT_GREEN),
        (3, "▄", C_SANTA_RED),
        (5, "o", C_SANTA_HAT),
        (6, "^", C_SANTA_RED),
        (7, "▄", C_SANTA_RED),
        (16, "\\", C_ANTLER),
        (17, "/", C_ANTLER),
        (24, "\\", C_ANTLER),
        (25, "/", C_ANTLER),
    ]
    for dx, ch, col in row0:
        canvas.put(x + dx, y_base, ch, col)

    # Row 1: Sleigh body, gift sack, Santa, harness, reindeer bodies, Rudolph's nose
    segments_r1 = [
        (0, "╭", C_SLEIGH_HI),
        (1, "█", C_SLEIGH),
        (2, "█", C_GIFT_GREEN),
        (3, "█", C_GIFT_GREEN),
        (4, "▄", C_SLEIGH_HI),
        (5, "█", C_SANTA_HAT),
        (6, "█", C_SANTA_RED),
        (7, "█", C_SANTA_RED),
        (8, "╮", C_SLEIGH_HI),
        (9, "═", C_TRAIL_GOLD),
        (10, "═", C_TRAIL_GOLD),
        (11, "═", C_TRAIL_GOLD),
        (12, "═", C_TRAIL_GOLD),
        (13, "(", C_REINDEER),
        (14, "█", C_REINDEER),
        (15, "█", C_REINDEER),
        (16, "█", C_REINDEER),
        (17, ">", C_REINDEER),
        (18, "═", C_TRAIL_GOLD),
        (19, "═", C_TRAIL_GOLD),
        (20, "═", C_TRAIL_GOLD),
        (21, "(", C_REINDEER),
        (22, "█", C_REINDEER),
        (23, "█", C_REINDEER),
        (24, "█", C_REINDEER),
        (25, ">", C_REINDEER),
        (26, "*", C_RUDOLPH),
    ]
    for dx, ch, col in segments_r1:
        canvas.put(x + dx, y_base + 1, ch, col)

    # Row 2: Sleigh runners + galloping reindeer legs
    runner = "╰═══════╯"
    for i, ch in enumerate(runner):
        canvas.put(x + i, y_base + 2, ch, C_SLEIGH_HI)
    for i, ch in enumerate(legs_str):
        if ch != " ":
            canvas.put(x + 13 + i, y_base + 2, ch, C_REINDEER)


def render_frame(tick: int, width: int = WIDTH, height: int = HEIGHT) -> list[str]:
    """Render one 60x18 frame of Santa's sleigh racing across the city skyline."""
    canvas = Canvas(width=width, height=height)
    _draw_stars_and_snow(canvas, tick)
    _draw_moon(canvas)
    _draw_skyline(canvas, tick)
    _draw_sleigh_and_reindeer(canvas, tick)
    return canvas.to_lines()


def run_once(tick: int = 42) -> int:
    """Print one finished 60x18 picture in colour and exit."""
    lines = render_frame(tick)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()
    return 0


def run_animation(delay: float = 0.09) -> int:
    """Run the terminal animation until Ctrl+C."""
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    tick = 0
    try:
        while True:
            frame = "\n".join(render_frame(tick))
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        return 0
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Santa's sleigh racing across a city skyline."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        return run_once()
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
