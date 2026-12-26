#!/usr/bin/env python3
"""A polar bear painting the northern lights with a big brush."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI 256-color helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

# Palette (256-color indices)
BG_NIGHT = 17       # Deep midnight blue
BG_NIGHT_LOW = 18   # Slightly lighter horizon blue
BG_SNOW = 255       # Bright snow white
BG_SNOW_SHADE = 195 # Icy blue-white snow shadow

FG_STAR_BRIGHT = 231
FG_STAR_DIM = 153
FG_MOUNTAIN = 231
FG_MOUNTAIN_SHADE = 110
FG_SNOW = 255
FG_SNOW_SHADE = 153
FG_BEAR = 255
FG_BEAR_OUTLINE = 250
FG_BEAR_EYE = 16
FG_BEAR_CHEEK = 217
FG_SCARF = 196
FG_WOOD = 136
FG_WOOD_DARK = 94
FG_FERRULE = 250
FG_BUCKET = 252

# Aurora gradient: emerald green -> cyan -> teal -> violet -> magenta
AURORA_COLORS = [46, 48, 50, 51, 87, 141, 177, 207]
AURORA_CHARS = ["░", "▒", "▓", "█"]

# Fixed star positions (col, row, phase)
STARS = [
    (2, 1, 0.0), (8, 2, 1.2), (14, 0, 2.4), (21, 1, 0.7),
    (29, 0, 1.9), (36, 2, 3.1), (43, 1, 0.4), (51, 0, 2.1),
    (57, 2, 1.5), (5, 4, 2.8), (11, 5, 0.9), (47, 4, 1.7),
    (54, 5, 0.3), (17, 3, 2.2), (39, 3, 1.1), (58, 6, 2.6),
]

# Polar bear sprite (facing left, standing on snow at row 16)
BEAR_ORIGIN_X = 39
BEAR_ORIGIN_Y = 8
BEAR_SPRITE = [
    # Ears (row 8)
    (5, 0, "╭", FG_BEAR_OUTLINE), (6, 0, "─", FG_BEAR_OUTLINE), (7, 0, "╮", FG_BEAR_OUTLINE),
    (10, 0, "╭", FG_BEAR_OUTLINE), (11, 0, "─", FG_BEAR_OUTLINE), (12, 0, "╮", FG_BEAR_OUTLINE),
    # Head top (row 9)
    (3, 1, "╭", FG_BEAR_OUTLINE), (4, 1, "─", FG_BEAR_OUTLINE), (5, 1, "╯", FG_BEAR_OUTLINE),
    (6, 1, " ", FG_BEAR), (7, 1, "╰", FG_BEAR_OUTLINE), (8, 1, "─", FG_BEAR_OUTLINE),
    (9, 1, "─", FG_BEAR_OUTLINE), (10, 1, "╯", FG_BEAR_OUTLINE), (11, 1, " ", FG_BEAR),
    (12, 1, "╰", FG_BEAR_OUTLINE), (13, 1, "╮", FG_BEAR_OUTLINE),
    # Eyes & forehead (row 10)
    (2, 2, "╭", FG_BEAR_OUTLINE), (3, 2, "╯", FG_BEAR_OUTLINE), (4, 2, " ", FG_BEAR),
    (5, 2, "●", FG_BEAR_EYE), (6, 2, " ", FG_BEAR), (7, 2, " ", FG_BEAR),
    (8, 2, " ", FG_BEAR), (9, 2, "●", FG_BEAR_EYE), (10, 2, " ", FG_BEAR),
    (11, 2, " ", FG_BEAR), (12, 2, " ", FG_BEAR), (13, 2, "│", FG_BEAR_OUTLINE),
    # Snout & nose (row 11)
    (0, 3, "●", FG_BEAR_EYE), (1, 3, "─", FG_BEAR_OUTLINE), (2, 3, "─", FG_BEAR_OUTLINE),
    (3, 3, "╮", FG_BEAR_OUTLINE), (4, 3, " ", FG_BEAR), (5, 3, " ", FG_BEAR),
    (6, 3, "╰", FG_BEAR_OUTLINE), (7, 3, "─", FG_BEAR_OUTLINE), (8, 3, "╯", FG_BEAR_OUTLINE),
    (9, 3, " ", FG_BEAR), (10, 3, " ", FG_BEAR), (11, 3, " ", FG_BEAR),
    (12, 3, " ", FG_BEAR), (13, 3, "│", FG_BEAR_OUTLINE),
    # Cozy red scarf (row 12)
    (2, 4, "╰", FG_BEAR_OUTLINE), (3, 4, "▓", FG_SCARF), (4, 4, "▓", FG_SCARF),
    (5, 4, "▓", FG_SCARF), (6, 4, "▓", FG_SCARF), (7, 4, "▓", FG_SCARF),
    (8, 4, "▓", FG_SCARF), (9, 4, "▓", FG_SCARF), (10, 4, "▓", FG_SCARF),
    (11, 4, "▓", FG_SCARF), (12, 4, "▓", FG_SCARF), (13, 4, "╮", FG_BEAR_OUTLINE),
    # Raised paw holding brush + torso (row 13)
    (-1, 5, "╭", FG_BEAR_OUTLINE), (0, 5, "─", FG_BEAR_OUTLINE), (1, 5, "─", FG_BEAR_OUTLINE),
    (2, 5, "╯", FG_BEAR_OUTLINE), (3, 5, " ", FG_BEAR), (4, 5, " ", FG_BEAR),
    (5, 5, " ", FG_BEAR), (6, 5, " ", FG_BEAR), (7, 5, " ", FG_BEAR),
    (8, 5, " ", FG_BEAR), (9, 5, " ", FG_BEAR), (10, 5, " ", FG_BEAR),
    (11, 5, " ", FG_BEAR), (12, 5, " ", FG_BEAR), (13, 5, " ", FG_BEAR),
    (14, 5, "╰", FG_BEAR_OUTLINE), (15, 5, "╮", FG_BEAR_OUTLINE),
    # Belly (row 14)
    (2, 6, "│", FG_BEAR_OUTLINE), (3, 6, " ", FG_BEAR), (4, 6, " ", FG_BEAR),
    (5, 6, "╭", FG_BEAR_OUTLINE), (6, 6, "─", FG_BEAR_OUTLINE), (7, 6, "─", FG_BEAR_OUTLINE),
    (8, 6, "─", FG_BEAR_OUTLINE), (9, 6, "─", FG_BEAR_OUTLINE), (10, 6, "─", FG_BEAR_OUTLINE),
    (11, 6, "╮", FG_BEAR_OUTLINE), (12, 6, " ", FG_BEAR), (13, 6, " ", FG_BEAR),
    (14, 6, " ", FG_BEAR), (15, 6, "│", FG_BEAR_OUTLINE),
    # Legs (row 15)
    (2, 7, "│", FG_BEAR_OUTLINE), (3, 7, " ", FG_BEAR), (4, 7, " ", FG_BEAR),
    (5, 7, "│", FG_BEAR_OUTLINE), (11, 7, "│", FG_BEAR_OUTLINE),
    (12, 7, " ", FG_BEAR), (13, 7, " ", FG_BEAR), (14, 7, " ", FG_BEAR),
    (15, 7, "│", FG_BEAR_OUTLINE),
    # Paws (row 16)
    (2, 8, "╰", FG_BEAR_OUTLINE), (3, 8, "─", FG_BEAR_OUTLINE), (4, 8, "─", FG_BEAR_OUTLINE),
    (5, 8, "╯", FG_BEAR_OUTLINE), (11, 8, "╰", FG_BEAR_OUTLINE),
    (12, 8, "─", FG_BEAR_OUTLINE), (13, 8, "─", FG_BEAR_OUTLINE), (14, 8, "─", FG_BEAR_OUTLINE),
    (15, 8, "╯", FG_BEAR_OUTLINE),
]


class Canvas:
    """Fixed-size 60x18 character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" " for _ in range(width)] for _ in range(height)]
        self.fgs = [[FG_STAR_BRIGHT for _ in range(width)] for _ in range(height)]
        self.bgs = [[BG_NIGHT for _ in range(width)] for _ in range(height)]

    def set(self, x: int, y: int, ch: str, fg: int | None = None, bg: int | None = None) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            if fg is not None:
                self.fgs[y][x] = fg
            if bg is not None:
                self.bgs[y][x] = bg

    def render(self) -> list[str]:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            last_fg = -1
            last_bg = -1
            for x in range(self.width):
                fg = self.fgs[y][x]
                bg = self.bgs[y][x]
                if fg != last_fg or bg != last_bg:
                    parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                    last_fg = fg
                    last_bg = bg
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return lines


def draw_sky_and_stars(canvas: Canvas, phase: float) -> None:
    """Fill night sky gradient and twinkling stars."""
    for y in range(HEIGHT):
        bg = BG_NIGHT if y < 8 else BG_NIGHT_LOW
        for x in range(WIDTH):
            canvas.set(x, y, " ", FG_STAR_DIM, bg)

    for sx, sy, s_phase in STARS:
        twinkle = math.sin(phase * 2.5 + s_phase)
        if twinkle > 0.4:
            ch, fg = "✦", FG_STAR_BRIGHT
        elif twinkle > -0.3:
            ch, fg = "*", FG_STAR_DIM
        else:
            ch, fg = "·", FG_STAR_DIM
        canvas.set(sx, sy, ch, fg)


def draw_aurora(canvas: Canvas, phase: float, brush_x: int, brush_y: int) -> None:
    """Draw flowing northern lights ribbons across the upper sky."""
    for x in range(WIDTH):
        wave1 = 2.8 + 1.6 * math.sin(x * 0.14 - phase * 1.4) + 0.6 * math.cos(x * 0.07 + phase * 0.8)
        wave2 = 4.2 + 1.3 * math.sin(x * 0.11 - phase * 1.0 + 1.7)

        for y in range(0, 8):
            d1 = abs(y - wave1)
            d2 = abs(y - wave2)
            dist = min(d1, d2)

            if dist < 2.1:
                norm = 1.0 - (dist / 2.1)
                char_idx = min(len(AURORA_CHARS) - 1, int(norm * len(AURORA_CHARS)))
                ch = AURORA_CHARS[char_idx]

                color_pos = (x * 0.12 + y * 0.4 - phase * 0.9) % len(AURORA_COLORS)
                fg = AURORA_COLORS[int(color_pos)]

                bdist = math.hypot(x - brush_x, y - brush_y)
                if bdist < 4.5:
                    ch = "█" if bdist < 2.2 else "▓"
                    fg = 46 if int(phase * 4) % 2 == 0 else 51

                canvas.set(x, y, ch, fg)


def draw_mountains_and_snow(canvas: Canvas) -> None:
    """Draw distant snowy peaks and foreground snowbank."""
    peaks = [
        (0, 12), (1, 11), (2, 10), (3, 9), (4, 10), (5, 11), (6, 11),
        (7, 10), (8, 9), (9, 8), (10, 9), (11, 10), (12, 11), (13, 12),
        (14, 11), (15, 10), (16, 11), (17, 12),
    ]
    for px, top_y in peaks:
        for y in range(top_y, 14):
            if y == top_y:
                canvas.set(px, y, "▲", FG_MOUNTAIN)
            elif y == top_y + 1:
                canvas.set(px, y, "▒", FG_MOUNTAIN)
            else:
                canvas.set(px, y, "░", FG_MOUNTAIN_SHADE)

    # Smooth rolling snowbank (rows 14..17)
    for x in range(WIDTH):
        snow_top = 14
        if 0 <= x <= 6 or 54 <= x < WIDTH:
            snow_top = 13
        for y in range(snow_top, HEIGHT):
            if y == snow_top:
                canvas.set(x, y, "▄", BG_SNOW_SHADE, BG_NIGHT_LOW)
            elif y == snow_top + 1:
                canvas.set(x, y, " ", FG_SNOW, BG_SNOW_SHADE)
            else:
                canvas.set(x, y, " ", FG_SNOW, BG_SNOW)


def draw_paint_bucket(canvas: Canvas, phase: float) -> None:
    """Draw a bucket of glowing aurora paint sitting on the snow."""
    bx, by = 28, 13
    paint_fg = AURORA_COLORS[int(phase * 3) % len(AURORA_COLORS)]
    paint_fg2 = AURORA_COLORS[(int(phase * 3) + 2) % len(AURORA_COLORS)]
    paint_fg3 = AURORA_COLORS[(int(phase * 3) + 4) % len(AURORA_COLORS)]

    canvas.set(bx, by, "╭", FG_BUCKET)
    canvas.set(bx + 1, by, "─", FG_BUCKET)
    canvas.set(bx + 2, by, "─", FG_BUCKET)
    canvas.set(bx + 3, by, "─", FG_BUCKET)
    canvas.set(bx + 4, by, "╮", FG_BUCKET)

    canvas.set(bx, by + 1, "│", FG_BUCKET, BG_SNOW_SHADE)
    canvas.set(bx + 1, by + 1, "▓", paint_fg, BG_NIGHT_LOW)
    canvas.set(bx + 2, by + 1, "█", paint_fg2, BG_NIGHT_LOW)
    canvas.set(bx + 3, by + 1, "▓", paint_fg3, BG_NIGHT_LOW)
    canvas.set(bx + 4, by + 1, "│", FG_BUCKET, BG_SNOW_SHADE)

    canvas.set(bx, by + 2, "╰", FG_BUCKET, BG_SNOW_SHADE)
    canvas.set(bx + 1, by + 2, "─", FG_BUCKET, BG_SNOW_SHADE)
    canvas.set(bx + 2, by + 2, "─", FG_BUCKET, BG_SNOW_SHADE)
    canvas.set(bx + 3, by + 2, "─", FG_BUCKET, BG_SNOW_SHADE)
    canvas.set(bx + 4, by + 2, "╯", FG_BUCKET, BG_SNOW_SHADE)


def draw_polar_bear(canvas: Canvas) -> None:
    """Draw the polar bear standing on the snow."""
    for dx, dy, ch, fg in BEAR_SPRITE:
        x = BEAR_ORIGIN_X + dx
        y = BEAR_ORIGIN_Y + dy
        if y == 16:
            bg = BG_SNOW
        elif y == 15:
            bg = FG_BEAR
        elif ch == " " and y >= 9:
            bg = FG_BEAR
        else:
            bg = None
        canvas.set(x, y, ch, fg, bg)


def compute_brush_tip(phase: float) -> tuple[int, int]:
    """Return (tip_x, tip_y) for the sweeping big brush."""
    sweep_x = int(round(math.sin(phase * 1.6) * 3))
    sweep_y = int(round(math.cos(phase * 1.6) * 1.0))
    return 26 + sweep_x, 5 + sweep_y


def draw_big_brush(canvas: Canvas, phase: float) -> tuple[int, int]:
    """Draw a big paintbrush sweeping from the bear's paw up into the sky."""
    # Bear's raised paw is at (38, 13)
    paw_x, paw_y = 38, 13
    tip_x, tip_y = compute_brush_tip(phase)
    ferrule_x, ferrule_y = tip_x + 2, tip_y + 2

    # Draw thick wooden handle from paw up-left to ferrule
    steps = max(abs(paw_x - ferrule_x), abs(paw_y - ferrule_y))
    for i in range(steps + 1):
        t = i / max(1, steps)
        hx = int(round(paw_x + (ferrule_x - paw_x) * t))
        hy = int(round(paw_y + (ferrule_y - paw_y) * t))
        if i >= steps - 1:
            canvas.set(hx, hy, "▓", FG_FERRULE)
            canvas.set(hx - 1, hy, "▓", FG_FERRULE)
        else:
            canvas.set(hx, hy, "╲", FG_WOOD)
            canvas.set(hx - 1, hy, "╲", FG_WOOD_DARK)

    # Draw big flared bristles dipped in glowing aurora paint
    bristle_fg1 = AURORA_COLORS[int(phase * 2) % len(AURORA_COLORS)]
    bristle_fg2 = AURORA_COLORS[(int(phase * 2) + 3) % len(AURORA_COLORS)]
    bristles = [
        (-2, -1, "░", bristle_fg1), (-1, -1, "▒", bristle_fg2), (0, -1, "▓", bristle_fg1), (1, -1, "▓", bristle_fg2),
        (-2, 0, "░", bristle_fg2), (-1, 0, "▒", bristle_fg1), (0, 0, "▓", bristle_fg2), (1, 0, "█", bristle_fg1),
        (-1, 1, "▒", bristle_fg1), (0, 1, "▓", bristle_fg2), (1, 1, "█", bristle_fg1), (2, 1, "█", bristle_fg2),
    ]
    for dx, dy, ch, fg in bristles:
        canvas.set(tip_x + dx, tip_y + dy, ch, fg)

    # Paint sparkles trailing off the bristles
    for i in range(3):
        sx = tip_x - 4 - i * 2 + int(math.sin(phase * 3 + i) * 1.5)
        sy = tip_y - 1 + (i % 2)
        canvas.set(sx, sy, "✦" if i % 2 == 0 else "*", AURORA_COLORS[(i * 2 + int(phase * 4)) % len(AURORA_COLORS)])

    return tip_x, tip_y


def build_frame(phase: float) -> list[str]:
    """Build a single 60x18 ANSI-colored frame for the given animation phase."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_stars(canvas, phase)

    brush_x, brush_y = compute_brush_tip(phase)
    draw_aurora(canvas, phase, brush_x, brush_y)
    draw_mountains_and_snow(canvas)
    draw_paint_bucket(canvas, phase)
    draw_polar_bear(canvas)
    draw_big_brush(canvas, phase)
    return canvas.render()


def run_once(phase: float = 0.4) -> None:
    """Print one finished 60x18 picture in colour and exit."""
    lines = build_frame(phase)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 12.0) -> None:
    """Run the endless animation until Ctrl+C."""
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_sigint)
    frame_delay = 1.0 / fps
    start = time.monotonic()

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while running:
            phase = time.monotonic() - start
            lines = build_frame(phase)
            sys.stdout.write(HOME_CURSOR + "\n".join(lines))
            sys.stdout.flush()
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A polar bear painting the northern lights with a big brush."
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
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
