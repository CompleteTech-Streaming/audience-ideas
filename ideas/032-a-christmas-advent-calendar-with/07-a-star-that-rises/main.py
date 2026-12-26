#!/usr/bin/env python3
"""A star that rises over sleeping hills — terminal animation & scene."""

from __future__ import annotations

import argparse
import math
import sys
import time

WIDTH = 60
HEIGHT = 18
HERO_FRAME = 75

# 256-color palette
BG_SKY_TOP = 17       # deep midnight blue
BG_SKY_MID = 18       # dark night blue
BG_SKY_LOW = 19       # slightly lighter horizon blue
BG_HILL_FAR = 235     # dark charcoal-blue
BG_HILL_MID = 234     # deeper slate
BG_HILL_NEAR = 233    # near-black valley
BG_STAR_GLOW = 58     # warm dark gold tint

FG_STAR_CORE = 231    # pure bright white
FG_STAR_GOLD = 220    # bright gold
FG_STAR_WARM = 214    # warm amber
FG_STAR_DIM = 178     # soft gold
FG_TWINKLE_HI = 231   # white star
FG_TWINKLE_MD = 153   # pale ice blue
FG_TWINKLE_LO = 60    # dim slate blue

FG_HILL_FAR = 60      # misty blue-grey ridge
FG_HILL_MID = 24      # deep teal-blue
FG_HILL_NEAR = 23     # dark pine-teal
FG_SNOW = 195         # pale frost blue-white
FG_PINE = 22          # dark pine green
FG_PINE_LIT = 29      # starlit pine
FG_WINDOW = 214       # warm cottage window
FG_ROOF = 240         # slate roof

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
HOME_CURSOR = "\033[H"


class Canvas:
    """Fixed-size character + 256-color cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.fgs: list[list[int | None]] = [[None] * width for _ in range(height)]
        self.bgs: list[list[int | None]] = [[None] * width for _ in range(height)]

    def set(
        self,
        x: int,
        y: int,
        ch: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        """Set a cell if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            if fg is not None:
                self.fgs[y][x] = fg
            if bg is not None:
                self.bgs[y][x] = bg

    def render_lines(self) -> list[str]:
        """Render the canvas to a list of ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_fg: int | None = -1
            cur_bg: int | None = -1
            for x in range(self.width):
                fg = self.fgs[y][x]
                bg = self.bgs[y][x]
                if fg != cur_fg or bg != cur_bg:
                    codes: list[str] = []
                    if fg != cur_fg:
                        codes.append("39" if fg is None else f"38;5;{fg}")
                        cur_fg = fg
                    if bg != cur_bg:
                        codes.append("49" if bg is None else f"48;5;{bg}")
                        cur_bg = bg
                    parts.append(f"\033[{';'.join(codes)}m")
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return lines


# Deterministic background starfield: (x, y, phase, speed, glyph_idx)
STARS: list[tuple[int, int, float, float, int]] = [
    (3, 1, 0.2, 0.12, 0),
    (8, 3, 1.5, 0.09, 1),
    (12, 0, 2.7, 0.15, 0),
    (17, 4, 0.8, 0.11, 2),
    (21, 2, 3.1, 0.10, 0),
    (25, 0, 4.2, 0.13, 1),
    (29, 5, 1.9, 0.08, 0),
    (36, 1, 2.4, 0.14, 2),
    (41, 3, 0.5, 0.10, 0),
    (45, 0, 3.8, 0.12, 1),
    (49, 4, 1.1, 0.09, 0),
    (53, 2, 2.9, 0.13, 2),
    (57, 1, 4.7, 0.11, 0),
    (5, 6, 3.3, 0.09, 0),
    (14, 7, 0.4, 0.12, 1),
    (23, 6, 2.1, 0.10, 0),
    (47, 6, 1.7, 0.11, 1),
    (55, 5, 3.9, 0.08, 0),
    (2, 8, 2.6, 0.10, 0),
    (58, 7, 0.9, 0.12, 0),
]


def _hill_far_y(x: int) -> float:
    """Height of the distant sleeping hill ridge (smaller y = higher)."""
    return 10.6 - 1.2 * math.sin(x * 0.09 + 0.4) - 0.6 * math.cos(x * 0.19 - 0.8)


def _hill_mid_y(x: int) -> float:
    """Height of the mid-ground rolling hill."""
    return 12.8 - 1.0 * math.sin(x * 0.10 + 2.2) - 0.4 * math.sin(x * 0.21)


def _hill_near_y(x: int) -> float:
    """Height of the foreground sleeping hill."""
    return 15.2 - 0.9 * math.cos(x * 0.085 - 0.4) - 0.3 * math.sin(x * 0.17 + 1.0)


def _star_position(frame: int) -> tuple[float, float, float]:
    """Return (star_x, star_y, glow_intensity) for a given frame.

    Loops smoothly over 160 frames:
    - 0..95: rises from behind the far hill (y=12.5) up to zenith (y=4.0)
    - 95..135: shines steadily at zenith with pulsing rays
    - 135..160: gently sets/fades back down to restart seamlessly
    """
    cycle = frame % 160
    if cycle <= 95:
        t = cycle / 95.0
        # Smooth ease-out rise
        eased = 1.0 - (1.0 - t) ** 2.2
        y = 12.5 - 8.5 * eased
        x = 30.0 + 3.0 * math.sin(t * math.pi * 0.5)
        glow = 0.35 + 0.65 * eased
    elif cycle <= 135:
        t = (cycle - 95) / 40.0
        y = 4.0 + 0.15 * math.sin(t * math.pi * 2.0)
        x = 33.0
        glow = 0.92 + 0.08 * math.sin(t * math.pi * 4.0)
    else:
        t = (cycle - 135) / 25.0
        eased = t * t
        y = 4.0 + 8.5 * eased
        x = 33.0 - 3.0 * eased
        glow = 1.0 - 0.65 * eased
    return x, y, glow


def _draw_sky(canvas: Canvas, frame: int, sx: float, sy: float, glow: float) -> None:
    """Fill sky gradient, starlight halo, and twinkling background stars."""
    for y in range(HEIGHT):
        if y < 4:
            base_bg = BG_SKY_TOP
        elif y < 8:
            base_bg = BG_SKY_MID
        else:
            base_bg = BG_SKY_LOW
        for x in range(WIDTH):
            # Subtle warm halo in sky near the rising star
            dx = (x - sx) * 0.55
            dy = y - sy
            dist = math.hypot(dx, dy)
            bg = base_bg
            if dist < 3.5 * glow and y < 12:
                bg = BG_STAR_GLOW
            canvas.set(x, y, " ", fg=FG_TWINKLE_LO, bg=bg)

    glyphs = ("·", "✧", "✦")
    for x, y, phase, speed, g_idx in STARS:
        # Don't draw background star right on top of the main star core
        if math.hypot((x - sx) * 0.6, y - sy) < 3.2:
            continue
        pulse = math.sin(frame * speed + phase)
        if pulse > 0.55:
            fg = FG_TWINKLE_HI
            ch = glyphs[g_idx]
        elif pulse > -0.1:
            fg = FG_TWINKLE_MD
            ch = "·" if g_idx == 0 else glyphs[g_idx]
        else:
            fg = FG_TWINKLE_LO
            ch = "·"
        canvas.set(x, y, ch, fg=fg)


def _draw_star(canvas: Canvas, frame: int, sx: float, sy: float, glow: float) -> None:
    """Draw the rising Christmas star and its shimmering rays."""
    cx = round(sx)
    cy = round(sy)
    pulse = 0.5 + 0.5 * math.sin(frame * 0.25)

    # Outer diagonal & cardinal rays when risen enough
    if glow > 0.45:
        ray_len = 2 if glow < 0.7 else 3
        for d in range(1, ray_len + 1):
            fg = FG_STAR_GOLD if d == 1 else (FG_STAR_WARM if pulse > 0.4 else FG_STAR_DIM)
            canvas.set(cx, cy - d, "│" if d < ray_len else "╵", fg=fg)
            canvas.set(cx, cy + d, "│" if d < ray_len else "╷", fg=fg)
            canvas.set(cx - d * 2, cy, "─" if d < ray_len else "╴", fg=fg)
            canvas.set(cx + d * 2, cy, "─" if d < ray_len else "╶", fg=fg)

        # Diagonal shimmer rays
        diag_fg = FG_STAR_WARM if pulse > 0.5 else FG_STAR_DIM
        canvas.set(cx - 1, cy - 1, "╲", fg=diag_fg)
        canvas.set(cx + 1, cy - 1, "╱", fg=diag_fg)
        canvas.set(cx - 1, cy + 1, "╱", fg=diag_fg)
        canvas.set(cx + 1, cy + 1, "╲", fg=diag_fg)
        if glow > 0.8:
            canvas.set(cx - 2, cy - 1, "·", fg=FG_STAR_DIM)
            canvas.set(cx + 2, cy - 1, "·", fg=FG_STAR_DIM)
            canvas.set(cx - 2, cy + 1, "·", fg=FG_STAR_DIM)
            canvas.set(cx + 2, cy + 1, "·", fg=FG_STAR_DIM)
            # Soft downward starlight beam toward the hills
            for beam_y in range(cy + 3, min(HEIGHT - 4, cy + 7)):
                if (beam_y + frame // 4) % 2 == 0:
                    canvas.set(cx, beam_y, "┆", fg=FG_STAR_DIM)

    # Inner bright cross & core
    canvas.set(cx - 1, cy, "─", fg=FG_STAR_GOLD)
    canvas.set(cx + 1, cy, "─", fg=FG_STAR_GOLD)
    canvas.set(cx, cy, "✦" if pulse > 0.35 else "★", fg=FG_STAR_CORE)


def _draw_hills(canvas: Canvas, sx: float, sy: float, glow: float) -> None:
    """Draw three layered sleeping hills with starlit snow ridges."""
    for x in range(WIDTH):
        far_y = int(round(_hill_far_y(x)))
        mid_y = int(round(_hill_mid_y(x)))
        near_y = int(round(_hill_near_y(x)))

        # Illumination factor from the star directly above
        star_dist = abs(x - sx)
        lit = max(0.0, 1.0 - star_dist / 16.0) * glow

        # Far hill
        for y in range(max(0, far_y), HEIGHT):
            if y == far_y:
                ridge_fg = FG_STAR_DIM if lit > 0.55 else FG_HILL_FAR
                canvas.set(x, y, "▄", fg=ridge_fg)
            else:
                canvas.set(x, y, " ", fg=FG_HILL_FAR, bg=BG_HILL_FAR)

        # Mid hill
        for y in range(max(0, mid_y), HEIGHT):
            if y == mid_y:
                ridge_fg = FG_SNOW if lit > 0.4 else FG_HILL_MID
                canvas.set(x, y, "▄", fg=ridge_fg, bg=BG_HILL_FAR)
            else:
                canvas.set(x, y, " ", fg=FG_HILL_MID, bg=BG_HILL_MID)

        # Near hill
        for y in range(max(0, near_y), HEIGHT):
            if y == near_y:
                ridge_fg = FG_SNOW if lit > 0.25 else FG_HILL_NEAR
                canvas.set(x, y, "▄", fg=ridge_fg, bg=BG_HILL_MID)
            else:
                canvas.set(x, y, " ", fg=FG_HILL_NEAR, bg=BG_HILL_NEAR)


def _draw_trees_and_cottage(canvas: Canvas, sx: float, glow: float) -> None:
    """Add sleeping pine silhouettes and a tiny quiet cottage on the hills."""
    pine_xs = [4, 9, 46, 51, 56]
    for px in pine_xs:
        base_y = int(round(_hill_near_y(px)))
        lit = abs(px - sx) < 15 and glow > 0.5
        fg = FG_PINE_LIT if lit else FG_PINE
        canvas.set(px, base_y - 2, "▲", fg=fg)
        canvas.set(px - 1, base_y - 1, "╱", fg=fg)
        canvas.set(px, base_y - 1, "▲", fg=fg)
        canvas.set(px + 1, base_y - 1, "╲", fg=fg)

    # Tiny sleeping cottage nestled on the foreground hill
    cx = 20
    cy = int(round(_hill_near_y(cx)))
    canvas.set(cx - 1, cy - 2, "╱", fg=FG_ROOF)
    canvas.set(cx, cy - 2, "─", fg=FG_ROOF)
    canvas.set(cx + 1, cy - 2, "╲", fg=FG_ROOF)
    canvas.set(cx - 1, cy - 1, "│", fg=FG_HILL_FAR)
    canvas.set(cx, cy - 1, "▪", fg=FG_WINDOW)
    canvas.set(cx + 1, cy - 1, "│", fg=FG_HILL_FAR)


def render_frame(frame: int = HERO_FRAME) -> list[str]:
    """Render a single 60x18 frame as a list of ANSI-colored strings."""
    canvas = Canvas(WIDTH, HEIGHT)
    sx, sy, glow = _star_position(frame)

    _draw_sky(canvas, frame, sx, sy, glow)
    # Draw star before hills if it's still peeking from behind the far ridge
    if sy >= _hill_far_y(round(sx)) - 0.5:
        _draw_star(canvas, frame, sx, sy, glow)
        _draw_hills(canvas, sx, sy, glow)
    else:
        _draw_hills(canvas, sx, sy, glow)
        _draw_star(canvas, frame, sx, sy, glow)

    _draw_trees_and_cottage(canvas, sx, glow)
    return canvas.render_lines()


def run_once() -> None:
    """Print one finished picture and exit."""
    lines = render_frame(HERO_FRAME)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 12.0) -> None:
    """Run the endless star-rising animation until Ctrl+C."""
    delay = 1.0 / fps
    frame = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            lines = render_frame(frame)
            sys.stdout.write(HOME_CURSOR + "\n".join(lines))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A star that rises over sleeping hills."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
