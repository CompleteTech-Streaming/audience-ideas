"""An otter sliding down a frozen river — terminal animation."""

from __future__ import annotations

import argparse
import math
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI foreground colour codes (256-colour palette for crisp winter tones)
RESET = "\033[0m"
COL_STAR = "\033[93m"       # bright yellow
COL_MOON = "\033[38;5;229m" # pale warm moon
COL_MTN = "\033[38;5;110m"  # icy slate blue
COL_SNOW = "\033[97m"       # bright white
COL_PINE = "\033[38;5;29m"  # deep winter pine
COL_PINE_LT = "\033[38;5;35m"
COL_TRUNK = "\033[38;5;94m" # brown trunk
COL_BANK = "\033[38;5;153m" # frosty bank
COL_ICE = "\033[38;5;117m"  # icy cyan
COL_ICE_DK = "\033[38;5;39m" # deeper river blue
COL_GLINT = "\033[38;5;195m" # bright ice glint
COL_OTTER = "\033[38;5;130m" # warm otter brown
COL_BELLY = "\033[38;5;223m" # cream/tan face & belly
COL_NOSE = "\033[38;5;52m"   # dark nose
COL_SCARF = "\033[38;5;196m" # festive red scarf
COL_RAMP = "\033[38;5;159m"  # pale ice ramp

# Deterministic star positions: (x, y, phase)
STARS = [
    (4, 1, 0),
    (11, 0, 2),
    (18, 2, 4),
    (25, 1, 1),
    (33, 0, 3),
    (41, 2, 5),
    (56, 1, 2),
]

# Deterministic snowflake seeds: (x0, y0, speed_y, drift)
SNOWFLAKES = [
    (3, 0, 0.35, 1),
    (12, 3, 0.28, -1),
    (20, 1, 0.40, 0),
    (29, 4, 0.32, 1),
    (37, 2, 0.38, -1),
    (45, 0, 0.30, 1),
    (54, 3, 0.36, -1),
    (8, 6, 0.25, 0),
    (49, 5, 0.34, 1),
]


class Canvas:
    """Fixed-size 2D character/colour grid for flicker-free composition."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI colour if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch != "":
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "", transparent: str = " ") -> None:
        """Draw a string starting at (x, y), skipping `transparent` chars."""
        for i, ch in enumerate(s):
            if ch != transparent:
                self.put(x + i, y, ch, color)

    def render_lines(self) -> list[str]:
        """Encode each row with minimal ANSI colour transitions."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_col = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != cur_col:
                    if cur_col:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_col = col
                parts.append(ch)
            if cur_col:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def river_slope_offset(x: int) -> int:
    """Gentle downhill slope from left to right, stepping cleanly away from the otter."""
    if x < 16:
        return 0
    if x < 44:
        return 1
    return 2


def is_jumping(tick: int) -> tuple[bool, int]:
    """Return (jumping, y_lift) for the otter's periodic ice-ramp hop."""
    cycle = tick % 40
    if 14 <= cycle <= 22:
        # Parabolic arc: 0 -> 2 -> 0
        t = (cycle - 18) / 4.0
        lift = round(2.2 * (1.0 - t * t))
        return True, max(0, lift)
    return False, 0


def _draw_sky(canvas: Canvas, tick: int) -> None:
    """Draw twinkling stars and crescent moon."""
    for sx, sy, phase in STARS:
        twinkle = (tick + phase) % 12
        ch = "*" if twinkle < 3 else ("·" if twinkle < 8 else ".")
        canvas.put(sx, sy, ch, COL_STAR)

    # Crescent moon in upper right
    canvas.text(49, 1, "_.._", COL_MOON)
    canvas.text(48, 2, "(   ", COL_MOON)
    canvas.text(49, 3, "`--'", COL_MOON)


def _draw_mountains(canvas: Canvas, tick: int) -> None:
    """Draw slow-scrolling snow-capped mountains on the horizon."""
    scroll = tick // 4
    peaks = [
        (6, 5, 3),
        (18, 6, 3),
        (31, 5, 3),
        (45, 6, 2),
        (58, 5, 3),
    ]
    span = 66
    for base_x, base_y, h in peaks:
        px = (base_x - scroll) % span - 6
        for row in range(h):
            y = base_y - (h - 1 - row)
            left = px - row
            right = px + row
            # Keep clear of the crescent moon in the upper right (x >= 47, y <= 3)
            col = COL_SNOW if row <= 1 else COL_MTN
            if not (left >= 47 and y <= 3):
                canvas.put(left, y, "/", col)
            if not (right >= 47 and y <= 3):
                canvas.put(right, y, "\\", col)
            if row == 1 and not (px >= 47 and y <= 3):
                canvas.put(px, y, "^", COL_SNOW)


def _draw_pine_trees(canvas: Canvas, tick: int) -> None:
    """Draw medium-speed scrolling pine trees along the upper riverbank."""
    scroll = tick // 2
    tree_x_positions = [5, 14, 24, 35, 44, 55]
    span = 64
    for base_x in tree_x_positions:
        tx = (base_x - scroll) % span - 2
        slope = river_slope_offset(max(0, min(WIDTH - 1, tx)))
        ground_y = 6 + slope
        canvas.put(tx, ground_y - 3, "^", COL_SNOW)
        canvas.text(tx - 1, ground_y - 2, "/_\\", COL_PINE_LT)
        canvas.text(tx - 2, ground_y - 1, "/___\\", COL_PINE)
        canvas.put(tx, ground_y, "|", COL_TRUNK)


def _draw_frozen_river(canvas: Canvas, tick: int) -> None:
    """Draw the sloped frozen river, snowy banks, ice cracks, and glints."""
    for x in range(WIDTH):
        slope = river_slope_offset(x)
        top_bank = 7 + slope
        bot_bank = 14 + slope

        # Upper snowy bank
        snow_wave = "~" if (x + tick // 2) % 7 == 0 else "▄"
        canvas.put(x, top_bank, snow_wave, COL_SNOW)

        # Ice surface rows
        for y in range(top_bank + 1, bot_bank):
            # Subtle horizontal ice streaks scrolling left
            streak_pos = (x + tick * 2 + y * 9) % 19
            if streak_pos == 0:
                canvas.put(x, y, "/", COL_GLINT)
            elif streak_pos in (5, 6):
                canvas.put(x, y, "-", COL_ICE)
            elif (x + tick + y * 5) % 23 == 0:
                canvas.put(x, y, "·", COL_SNOW)
            else:
                canvas.put(x, y, "░" if y == top_bank + 1 else " ", COL_ICE_DK)

        # Lower snowy foreground bank
        canvas.put(x, bot_bank, "▀", COL_BANK)
        for y in range(bot_bank + 1, HEIGHT):
            if (x * 3 + y * 7) % 17 == 0:
                canvas.put(x, y, "*", COL_SNOW)
            elif y == HEIGHT - 1 and (x + tick) % 11 == 0:
                canvas.put(x, y, "~", COL_BANK)

    # Occasional scrolling ice ramp on the river (just behind the otter at peak jump)
    cycle = tick % 40
    ramp_x = 15 + (18 - cycle) * 2
    if 0 <= ramp_x < WIDTH - 3:
        ry = 12 + river_slope_offset(ramp_x)
        canvas.text(ramp_x, ry, "_/^", COL_RAMP)


def _draw_otter(canvas: Canvas, tick: int) -> None:
    """Draw the otter belly-sliding down the frozen river with a red scarf."""
    ox = 20
    slope = river_slope_offset(ox + 6)
    jumping, lift = is_jumping(tick)
    oy = 10 + slope - lift

    # Shadow on the ice when jumping
    if lift > 0:
        shadow_y = 13 + slope
        canvas.text(ox + 2, shadow_y, "~~~~~~~~", COL_ICE_DK)

    # Scarf wave alternates every 3 ticks
    scarf = "~==~" if (tick // 3) % 2 == 0 else "-==-"
    eyes = "^.^" if jumping else "o.o"

    # Row 0: Head top
    canvas.text(ox + 8, oy, ".---.", COL_OTTER)
    # Row 1: Scarf + face
    canvas.text(ox + 1, oy + 1, scarf, COL_SCARF)
    canvas.put(ox + 6, oy + 1, "/", COL_OTTER)
    canvas.text(ox + 7, oy + 1, eyes, COL_BELLY)
    canvas.put(ox + 10, oy + 1, "\\", COL_OTTER)
    # Row 2: Sleek body + cute snout/whiskers
    canvas.text(ox, oy + 2, "(_____/", COL_OTTER)
    canvas.text(ox + 7, oy + 2, " _w_ ", COL_BELLY)
    canvas.put(ox + 12, oy + 2, ")", COL_OTTER)
    # Dark little nose dot
    canvas.put(ox + 9, oy + 2, "v", COL_NOSE)
    # Row 3: Tucked paws
    canvas.text(ox + 2, oy + 3, "`--'", COL_OTTER)
    canvas.text(ox + 8, oy + 3, "`---'", COL_BELLY)

    # Ice spray / speed particles behind the otter
    spray_y = oy + 3
    if not jumping:
        p1 = "*" if tick % 2 == 0 else "·"
        p2 = "·" if tick % 2 == 0 else "*"
        canvas.put(ox - 2, spray_y, p1, COL_SNOW)
        canvas.put(ox - 4, spray_y - (tick % 2), p2, COL_GLINT)
        canvas.put(ox - 6, spray_y, ".", COL_ICE)
    else:
        # Happy "wheee!" sparkles when airborne
        canvas.put(ox + 14, oy, "*", COL_STAR)
        canvas.put(ox + 15, oy + 1, "·", COL_SNOW)


def _draw_snowfall(canvas: Canvas, tick: int) -> None:
    """Overlay gentle falling snow across the scene."""
    for x0, y0, speed_y, drift in SNOWFLAKES:
        sy = int(y0 + tick * speed_y) % (HEIGHT - 2)
        sx = int(x0 + tick * drift * 0.4 + math.sin(tick * 0.2 + y0)) % WIDTH
        ch = "*" if (x0 + y0) % 2 == 0 else "·"
        canvas.put(sx, sy, ch, COL_SNOW)


def render_frame(tick: int, width: int = WIDTH, height: int = HEIGHT) -> list[str]:
    """Build one complete 60x18 ANSI-coloured frame for the given tick."""
    canvas = Canvas(width, height)
    _draw_sky(canvas, tick)
    _draw_mountains(canvas, tick)
    _draw_pine_trees(canvas, tick)
    _draw_frozen_river(canvas, tick)
    _draw_snowfall(canvas, tick)
    _draw_otter(canvas, tick)
    return canvas.render_lines()


def run_once(tick: int = 18) -> None:
    """Print one finished colour frame and exit."""
    for line in render_frame(tick):
        print(line)


def run_animation(fps: float = 15.0) -> None:
    """Run the endless river-sliding animation until Ctrl+C."""
    delay = 1.0 / fps
    tick = 0
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while True:
            frame = "\n".join(render_frame(tick))
            sys.stdout.write("\033[H" + frame + "\n")
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h" + RESET + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="An otter sliding down a frozen river.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
