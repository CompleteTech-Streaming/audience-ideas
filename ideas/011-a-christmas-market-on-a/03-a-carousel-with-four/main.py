#!/usr/bin/env python3
"""A Christmas market carousel with four wooden animals in a 60x18 terminal."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# ANSI 256-color helpers for rich warm wood, festive canopy, and snowy night
FG_GOLD = "\x1b[38;5;220m"
FG_BRIGHT_GOLD = "\x1b[38;5;226m"
FG_RED = "\x1b[38;5;160m"
FG_BRIGHT_RED = "\x1b[38;5;196m"
FG_CREAM = "\x1b[38;5;230m"
FG_WHITE = "\x1b[38;5;255m"
FG_SNOW = "\x1b[38;5;195m"
FG_SKY_STAR = "\x1b[38;5;153m"
FG_PINE = "\x1b[38;5;28m"
FG_PINE_LIGHT = "\x1b[38;5;34m"
FG_WOOD_DARK = "\x1b[38;5;94m"
FG_WOOD_MED = "\x1b[38;5;130m"
FG_WOOD_WARM = "\x1b[38;5;172m"
FG_WOOD_LIGHT = "\x1b[38;5;215m"
FG_FOX = "\x1b[38;5;208m"
FG_IVORY = "\x1b[38;5;223m"
FG_BRASS = "\x1b[38;5;178m"
FG_BRASS_DIM = "\x1b[38;5;136m"
FG_SLATE = "\x1b[38;5;242m"
FG_LANTERN = "\x1b[38;5;214m"


@dataclass(frozen=True)
class AnimalSprite:
    """ASCII/Unicode sprite for a carved wooden carousel animal."""

    name: str
    right_rows: tuple[str, str, str]
    left_rows: tuple[str, str, str]
    fg_front: str
    fg_back: str
    accent_char: str | None = None
    accent_fg: str = FG_BRIGHT_RED


ANIMALS: tuple[AnimalSprite, ...] = (
    AnimalSprite(
        name="horse",
        right_rows=(
            r"  ,_n ",
            r" /(_)\~",
            r"  /| | ",
        ),
        left_rows=(
            r" n_,  ",
            r"~/(_)\ ",
            r" | |\  ",
        ),
        fg_front=FG_WOOD_WARM,
        fg_back=FG_WOOD_DARK,
        accent_char="~",
        accent_fg=FG_GOLD,
    ),
    AnimalSprite(
        name="reindeer",
        right_rows=(
            r"  \Y/ ",
            r" /(_)*",
            r"  /| |",
        ),
        left_rows=(
            r" \Y/  ",
            r"*(_)\ ",
            r"| |\  ",
        ),
        fg_front=FG_WOOD_MED,
        fg_back=FG_WOOD_DARK,
        accent_char="*",
        accent_fg=FG_BRIGHT_RED,
    ),
    AnimalSprite(
        name="swan",
        right_rows=(
            r"   ,o ",
            r"  / )>",
            r"(____)",
        ),
        left_rows=(
            r" o,   ",
            r"<( \  ",
            r"(____)",
        ),
        fg_front=FG_IVORY,
        fg_back=FG_SLATE,
        accent_char=">",
        accent_fg=FG_LANTERN,
    ),
    AnimalSprite(
        name="fox",
        right_rows=(
            r"  /\_ ",
            r"~(__)>",
            r"  /| |",
        ),
        left_rows=(
            r" _/\  ",
            r"<(__)~",
            r"| |\  ",
        ),
        fg_front=FG_FOX,
        fg_back=FG_WOOD_DARK,
        accent_char="~",
        accent_fg=FG_CREAM,
    ),
)


class Canvas:
    """Fixed-size 60x18 character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_str(
        self,
        x: int,
        y: int,
        text: str,
        color: str = "",
        transparent_space: bool = True,
    ) -> None:
        """Draw a string starting at (x, y)."""
        for i, ch in enumerate(text):
            if transparent_space and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the canvas into an ANSI-colored string of exact dimensions."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                if col != current_color:
                    if current_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    current_color = col
                parts.append(self.chars[y][x])
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _draw_sky_and_snow(canvas: Canvas, tick: int) -> None:
    """Draw twinkling stars and gently falling snow across the night sky."""
    stars = [
        (3, 1, "·"),
        (8, 2, "✦"),
        (14, 0, "·"),
        (46, 0, "·"),
        (52, 2, "✦"),
        (57, 1, "·"),
        (6, 5, "·"),
        (54, 6, "·"),
    ]
    for idx, (sx, sy, ch) in enumerate(stars):
        twinkle = (tick + idx * 3) % 8
        color = FG_BRIGHT_GOLD if twinkle < 3 else FG_SKY_STAR
        canvas.put(sx, sy, ch, color)

    # Deterministic drifting snowflakes (no random state needed)
    flakes = [
        (2, 0, 1),
        (10, 3, 2),
        (17, 1, 1),
        (22, 2, 3),
        (38, 1, 2),
        (44, 3, 1),
        (50, 0, 2),
        (56, 4, 1),
        (5, 8, 2),
        (12, 11, 1),
        (48, 9, 2),
        (55, 12, 1),
    ]
    for idx, (fx, fy, speed) in enumerate(flakes):
        y = (fy + (tick * speed) // 2) % 15
        sway = int(round(math.sin((tick + idx * 2) * 0.4)))
        x = (fx + sway) % WIDTH
        # Keep snow out of the solid canopy interior (rows 1..4, cols 14..45)
        if 1 <= y <= 4 and 14 <= x <= 45:
            continue
        glyph = "*" if idx % 3 == 0 else "·"
        canvas.put(x, y, glyph, FG_SNOW)


def _draw_side_trees_and_lanterns(canvas: Canvas, tick: int) -> None:
    """Draw snow-dusted pine trees and warm market lanterns framing the carousel."""
    # Left pine tree
    tree_left = [
        (4, 9, "▲", FG_PINE_LIGHT),
        (3, 10, "/❄\\", FG_PINE),
        (2, 11, "/▲▲▲\\", FG_PINE_LIGHT),
        (1, 12, "/❄▲▲▲❄\\", FG_PINE),
        (4, 13, "║", FG_WOOD_DARK),
    ]
    for x, y, txt, col in tree_left:
        canvas.put_str(x, y, txt, col)
    # Warm lantern post on left
    glow = FG_BRIGHT_GOLD if (tick // 2) % 2 == 0 else FG_LANTERN
    canvas.put_str(8, 11, "▄", glow)
    canvas.put_str(8, 12, "│", FG_SLATE)
    canvas.put_str(8, 13, "┴", FG_SLATE)

    # Right pine tree
    tree_right = [
        (54, 9, "▲", FG_PINE_LIGHT),
        (53, 10, "/❄\\", FG_PINE),
        (52, 11, "/▲▲▲\\", FG_PINE_LIGHT),
        (51, 12, "/❄▲▲▲❄\\", FG_PINE),
        (54, 13, "║", FG_WOOD_DARK),
    ]
    for x, y, txt, col in tree_right:
        canvas.put_str(x, y, txt, col)
    # Warm lantern post on right
    canvas.put_str(50, 11, "▄", glow)
    canvas.put_str(50, 12, "│", FG_SLATE)
    canvas.put_str(50, 13, "┴", FG_SLATE)


def _draw_canopy(canvas: Canvas, tick: int) -> None:
    """Draw the striped festive carousel roof with twinkling fairy lights."""
    cx = 30
    # Finial star
    star_col = FG_BRIGHT_GOLD if tick % 4 < 2 else FG_GOLD
    canvas.put(cx, 0, "★", star_col)

    # Peak (row 1)
    row1 = "/▓▒▓▒▓\\"
    x1 = cx - len(row1) // 2
    for i, ch in enumerate(row1):
        col = FG_RED if ch == "▓" else FG_CREAM if ch == "▒" else FG_GOLD
        canvas.put(x1 + i, 1, ch, col)

    # Upper roof (row 2): alternating red and cream stripes
    row2 = "/▓▓▒▒▓▓▒▒▓▓▒▒▓▓▒▒▓\\"
    x2 = cx - len(row2) // 2
    for i, ch in enumerate(row2):
        col = FG_RED if ch == "▓" else FG_CREAM if ch == "▒" else FG_GOLD
        canvas.put(x2 + i, 2, ch, col)

    # Lower roof (row 3)
    row3 = "/▓▓▒▒▓▓▒▒▓▓▒▒▓▓▒▒▓▓▒▒▓▓▒▒▓▓▒▒\\"
    x3 = cx - len(row3) // 2
    for i, ch in enumerate(row3):
        col = FG_RED if ch == "▓" else FG_CREAM if ch == "▒" else FG_GOLD
        canvas.put(x3 + i, 3, ch, col)

    # Scalloped trim with chasing fairy lights (row 4)
    light_colors = (FG_BRIGHT_GOLD, FG_BRIGHT_RED, FG_PINE_LIGHT, FG_SNOW)
    trim_start = cx - 15
    trim_end = cx + 15
    for idx, x in enumerate(range(trim_start, trim_end + 1)):
        if idx % 2 == 0:
            c_idx = (idx // 2 + tick // 2) % len(light_colors)
            canvas.put(x, 4, "●", light_colors[c_idx])
        else:
            canvas.put(x, 4, "▼", FG_GOLD)


def _draw_center_pole(canvas: Canvas) -> None:
    """Draw the ornate central wooden/brass column."""
    cx = 30
    for y in range(5, 13):
        ch = "┃" if y % 2 == 0 else "║"
        col = FG_GOLD if y % 2 == 0 else FG_WOOD_WARM
        canvas.put(cx, y, ch, col)


def _draw_animal_entry(
    canvas: Canvas,
    sprite: AnimalSprite,
    x_center: int,
    y_top: int,
    facing_right: bool,
    is_front: bool,
) -> None:
    """Draw a single pole and its carved wooden animal."""
    pole_col = FG_BRASS if is_front else FG_BRASS_DIM
    for py in range(5, 13):
        canvas.put(x_center, py, "│", pole_col)

    rows = sprite.right_rows if facing_right else sprite.left_rows
    base_col = sprite.fg_front if is_front else sprite.fg_back
    start_x = x_center - len(rows[0]) // 2

    for dy, row in enumerate(rows):
        y = y_top + dy
        for dx, ch in enumerate(row):
            if ch == " ":
                continue
            col = base_col
            if is_front and sprite.accent_char and ch == sprite.accent_char:
                col = sprite.accent_fg
            canvas.put(start_x + dx, y, ch, col)


def _draw_platform_and_ground(canvas: Canvas, tick: int) -> None:
    """Draw the carved wooden carousel platform and snowy market ground."""
    cx = 30
    # Platform rim (row 13)
    rim = "╔" + "═" * 30 + "╗"
    canvas.put_str(cx - 15, 13, rim, FG_GOLD)

    # Carved wooden base panels (row 14)
    base_left = "║"
    canvas.put(cx - 15, 14, base_left, FG_WOOD_DARK)
    canvas.put(cx + 15, 14, base_left, FG_WOOD_DARK)
    for i in range(-14, 15):
        x = cx + i
        if i % 4 == 0:
            canvas.put(x, 14, "◆", FG_BRIGHT_GOLD)
        else:
            canvas.put(x, 14, "▓", FG_WOOD_MED)

    # Lower step & snowdrifts (row 15)
    canvas.put_str(cx - 16, 15, "▄" + "▀" * 32 + "▄", FG_WOOD_DARK)
    canvas.put_str(0, 15, "░░░░░░░░░░░░░░", FG_SNOW)
    canvas.put_str(48, 15, "░░░░░░░░░░░░", FG_SNOW)

    # Snowy evening market ground (rows 16-17)
    canvas.put_str(0, 16, "░" * WIDTH, FG_SNOW)
    for x in range(2, WIDTH, 9):
        sparkle = "*" if (x + tick) % 5 == 0 else "·"
        canvas.put(x, 16, sparkle, FG_WHITE)
    canvas.put_str(0, 17, "▒" * WIDTH, FG_SKY_STAR)
    canvas.put_str(20, 17, "❄  Christmas Market  ❄", FG_CREAM, transparent_space=False)


def render_frame(tick: int = 0) -> str:
    """Render one complete 60x18 frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    cx = 30
    rx = 13.5

    _draw_sky_and_snow(canvas, tick)
    _draw_side_trees_and_lanterns(canvas, tick)

    # Compute 4 animals' 3D positions on the carousel circle
    base_angle = tick * 0.22
    entries: list[tuple[float, int, int, bool, AnimalSprite]] = []
    for idx, sprite in enumerate(ANIMALS):
        angle = base_angle + idx * (math.pi / 2.0)
        x = int(round(cx + rx * math.cos(angle)))
        z = math.sin(angle)  # +1 = front, -1 = back
        bob = int(round(math.sin(tick * 0.45 + idx * 1.4)))
        y_top = 8 + bob
        # Derivative of cos(angle) is -sin(angle): moving right when z < 0, left when z >= 0
        facing_right = z < 0
        entries.append((z, x, y_top, facing_right, sprite))

    # Painter's algorithm: draw back half (z < 0), then center pole, then front half (z >= 0)
    entries.sort(key=lambda item: item[0])
    for z, x, y_top, facing_right, sprite in entries:
        if z < 0:
            _draw_animal_entry(canvas, sprite, x, y_top, facing_right, is_front=False)

    _draw_center_pole(canvas)

    for z, x, y_top, facing_right, sprite in entries:
        if z >= 0:
            _draw_animal_entry(canvas, sprite, x, y_top, facing_right, is_front=True)

    _draw_canopy(canvas, tick)
    _draw_platform_and_ground(canvas, tick)
    return canvas.render()


def run_animation(fps: float = 8.0) -> int:
    """Run the continuous carousel animation until interrupted with Ctrl+C."""
    delay = 1.0 / fps
    tick = 0
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    previous_handler = signal.signal(signal.SIGINT, _handle_sigint)
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        while not stop:
            frame = render_frame(tick)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the Christmas market carousel."""
    parser = argparse.ArgumentParser(
        description="A Christmas market carousel with four wooden animals."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        # Tick 2 places all 4 animals nicely spaced around the front & back
        sys.stdout.write(render_frame(tick=2) + "\n")
        sys.stdout.flush()
        return 0

    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
