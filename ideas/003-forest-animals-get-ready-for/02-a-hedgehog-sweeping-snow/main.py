#!/usr/bin/env python3
"""A hedgehog sweeping snow off a doorstep for Christmas."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

WHITE = "\033[97m"
CYAN = "\033[96m"
BLUE = "\033[34m"
DARK_BLUE = "\033[34;2m"
YELLOW = "\033[93m"
GOLD = "\033[33m"
RED = "\033[91m"
DARK_RED = "\033[31m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[92m"
BROWN = "\033[33m"
GRAY = "\033[90m"
LIGHT_GRAY = "\033[37m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Deterministic snowflake positions (x, y, char, speed)
SNOWFLAKES = [
    (3, 1, "*", 1),
    (10, 3, "·", 1),
    (16, 0, "+", 2),
    (22, 5, "*", 1),
    (28, 2, "·", 1),
    (33, 6, "*", 2),
    (6, 7, "·", 1),
    (14, 9, "*", 1),
    (25, 8, "+", 1),
    (31, 1, "·", 2),
    (19, 11, "*", 1),
    (4, 12, "·", 1),
    (56, 2, "*", 1),
    (58, 6, "·", 1),
    (55, 10, "+", 1),
]


def visible_len(text: str) -> int:
    """Return the printable character length of text, ignoring ANSI escapes."""
    return len(ANSI_RE.sub("", text))


def make_canvas() -> list[list[tuple[str, str]]]:
    """Create a blank WIDTH x HEIGHT canvas of (char, color) cells."""
    return [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]


def put_text(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    text: str,
    color: str = "",
) -> None:
    """Draw text onto canvas at (x, y), clipping to canvas bounds."""
    if not (0 <= y < HEIGHT):
        return
    for i, ch in enumerate(text):
        cx = x + i
        if 0 <= cx < WIDTH:
            canvas[y][cx] = (ch, color)


def render_canvas(canvas: list[list[tuple[str, str]]]) -> list[str]:
    """Convert canvas cells into ANSI-colored strings, one per row."""
    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        current_color = ""
        for ch, color in row:
            if color != current_color:
                if current_color:
                    parts.append(RESET)
                if color:
                    parts.append(color)
                current_color = color
            parts.append(ch)
        if current_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return lines


def draw_sky_and_trees(canvas: list[list[tuple[str, str]]], tick: int) -> None:
    """Draw winter night sky, crescent moon, stars, and snow-dusted pines."""
    # Crescent moon and twinkling stars
    put_text(canvas, 4, 1, "☾", YELLOW + BOLD)
    stars = [(9, 1), (18, 2), (27, 1), (36, 0), (52, 1)]
    for idx, (sx, sy) in enumerate(stars):
        ch = "✦" if (tick + idx) % 4 < 2 else "·"
        col = YELLOW if ch == "✦" else WHITE + DIM
        put_text(canvas, sx, sy, ch, col)

    # Falling snowflakes in the open sky area
    for idx, (fx, fy, ch, speed) in enumerate(SNOWFLAKES):
        y = (fy + (tick * speed) // 2) % 14
        x = (fx + ((tick + idx) // 3) % 2) % WIDTH
        if canvas[y][x][0] == " ":
            put_text(canvas, x, y, ch, WHITE)

    # Left-side snow-dusted pine tree
    tree_x = 2
    put_text(canvas, tree_x + 3, 5, "★", YELLOW + BOLD)
    put_text(canvas, tree_x + 2, 6, "/^\\", WHITE)
    put_text(canvas, tree_x + 1, 7, "/^*^\\", GREEN)
    put_text(canvas, tree_x + 3, 7, "*", RED + BOLD)
    put_text(canvas, tree_x + 0, 8, "/~*~*~\\", BRIGHT_GREEN)
    put_text(canvas, tree_x + 1, 8, "~", WHITE)
    put_text(canvas, tree_x + 5, 8, "~", WHITE)
    put_text(canvas, tree_x - 1, 9, "/o~*~*~o\\", GREEN)
    put_text(canvas, tree_x, 9, "o", RED + BOLD)
    put_text(canvas, tree_x + 6, 9, "o", YELLOW + BOLD)
    put_text(canvas, tree_x + 2, 10, "│ │", BROWN)
    put_text(canvas, tree_x + 2, 11, "│ │", BROWN)

    # Small background pine
    put_text(canvas, 12, 9, "/\\", WHITE)
    put_text(canvas, 11, 10, "/**\\", GREEN)
    put_text(canvas, 10, 11, "/~**~\\", GREEN)
    put_text(canvas, 12, 12, "││", BROWN)


def draw_cottage(canvas: list[list[tuple[str, str]]], tick: int) -> None:
    """Draw the cozy forest cottage with chimney smoke, warm window, and wreath."""
    # Chimney and rising smoke
    put_text(canvas, 50, 3, "▄▄", DARK_RED)
    put_text(canvas, 50, 4, "██", DARK_RED)
    smoke_chars = ["~", "o", "·"]
    for i in range(3):
        sy = 2 - i
        sx = 50 + ((tick // 2 + i) % 3) - 1
        if 0 <= sy < 3:
            put_text(canvas, sx, sy, smoke_chars[(tick + i) % 3], LIGHT_GRAY + DIM)

    # Snow-covered pitched roof
    put_text(canvas, 42, 4, "▄█████████████▄", WHITE + BOLD)
    put_text(canvas, 40, 5, "▄██", WHITE + BOLD)
    put_text(canvas, 43, 5, "░░░░░░░░░░░░░", DARK_RED)
    put_text(canvas, 56, 5, "██▄", WHITE + BOLD)
    put_text(canvas, 38, 6, "▄██", WHITE + BOLD)
    put_text(canvas, 41, 6, "═════════════════", GOLD)
    put_text(canvas, 58, 6, "██", WHITE + BOLD)

    # Cottage walls (rows 7..13, cols 40..57)
    for row in range(7, 14):
        put_text(canvas, 40, row, "│", GOLD)
        put_text(canvas, 41, row, "                ", GOLD)
        put_text(canvas, 57, row, "│", GOLD)

    # Warm glowing window on the right
    put_text(canvas, 50, 8, "┌───┐", BROWN)
    put_text(canvas, 50, 9, "│", BROWN)
    put_text(canvas, 51, 9, "▓┼▓", YELLOW + BOLD)
    put_text(canvas, 54, 9, "│", BROWN)
    put_text(canvas, 50, 10, "│", BROWN)
    put_text(canvas, 51, 10, "▓┼▓", YELLOW + BOLD)
    put_text(canvas, 54, 10, "│", BROWN)
    put_text(canvas, 50, 11, "└───┘", BROWN)

    # Front door with Christmas wreath
    put_text(canvas, 42, 8, "┌────┐", BROWN)
    put_text(canvas, 42, 9, "│", BROWN)
    put_text(canvas, 43, 9, "╭", BRIGHT_GREEN)
    put_text(canvas, 44, 9, "o", RED + BOLD)
    put_text(canvas, 45, 9, "o", YELLOW + BOLD)
    put_text(canvas, 46, 9, "╮", BRIGHT_GREEN)
    put_text(canvas, 47, 9, "│", BROWN)

    put_text(canvas, 42, 10, "│", BROWN)
    put_text(canvas, 43, 10, "╰─", BRIGHT_GREEN)
    put_text(canvas, 45, 10, "*╯", BRIGHT_GREEN)
    put_text(canvas, 47, 10, "│", BROWN)
    put_text(canvas, 45, 10, "*", RED + BOLD)

    put_text(canvas, 42, 11, "│", BROWN)
    put_text(canvas, 46, 11, "●", YELLOW)
    put_text(canvas, 47, 11, "│", BROWN)
    put_text(canvas, 42, 12, "│", BROWN)
    put_text(canvas, 47, 12, "│", BROWN)
    put_text(canvas, 42, 13, "└────┘", BROWN)


def draw_doorstep_and_ground(
    canvas: list[list[tuple[str, str]]],
    snow_amount: int,
) -> None:
    """Draw the wooden doorstep, snow remaining on it, and snowy ground."""
    # Doorstep spans x=25..40 outside the cottage wall at row 14, base at row 15
    put_text(canvas, 25, 14, "▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀", GOLD)
    put_text(canvas, 26, 15, "▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓", BROWN)

    # Cozy red doormat near the door (x=35..40)
    if snow_amount <= 4:
        put_text(canvas, 35, 14, "══════", RED + BOLD)

    # Snow remaining on the left side of the doorstep (from x=25 up to 25 + snow_amount)
    if snow_amount > 0:
        clamped = min(snow_amount, 14)
        snow_str = "▄" * clamped
        put_text(canvas, 25, 13, snow_str, WHITE + BOLD)
        for i in range(0, clamped, 3):
            put_text(canvas, 26 + i, 12, "*", WHITE)

    # Snowy forest floor
    put_text(canvas, 0, 15, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", WHITE)
    put_text(canvas, 41, 15, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", WHITE)
    put_text(canvas, 0, 16, "░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░", WHITE + DIM)

    # Swept snowbank pile on the left of the doorstep (x=14..23)
    put_text(canvas, 16, 14, "▄█████▄", WHITE + BOLD)
    put_text(canvas, 14, 15, "██████████", WHITE + BOLD)


def draw_hedgehog(
    canvas: list[list[tuple[str, str]]],
    hx: int,
    hy: int,
    broom_phase: int,
    happy: bool = False,
) -> None:
    """Draw the hedgehog wearing a Santa hat and sweeping snow to the left.

    broom_phase:
      0 = broom raised/back
      1 = broom sweeping left (sending snow puffs off the doorstep)
      2 = resting proudly
    """
    # Santa hat
    put_text(canvas, hx + 6, hy - 1, "*", WHITE + BOLD)
    put_text(canvas, hx + 4, hy - 1, "▲▲", RED + BOLD)
    put_text(canvas, hx + 3, hy, "▄▄▄", WHITE + BOLD)

    # Hedgehog cute face (facing left) & spiky body
    put_text(canvas, hx + 2, hy + 1, "<", RED)          # nose
    put_text(canvas, hx + 3, hy + 1, "o", WHITE + BOLD) # eye
    put_text(canvas, hx + 4, hy + 1, "^^", GOLD)
    put_text(canvas, hx + 6, hy + 1, "/\\/\\", BROWN)    # spikes

    # Lower body & paw
    put_text(canvas, hx + 4, hy + 2, "u", GOLD)         # paw
    put_text(canvas, hx + 5, hy + 2, "▄", LIGHT_GRAY)
    put_text(canvas, hx + 6, hy + 2, "\\▄▄/", BROWN)

    # Broom held by paw, sweeping left off the doorstep
    if broom_phase == 0:
        put_text(canvas, hx + 3, hy + 1, "\\", GOLD)
        put_text(canvas, hx + 2, hy + 2, "\\", GOLD)
        put_text(canvas, hx + 1, hy + 3, "╨", YELLOW)
    elif broom_phase == 1:
        put_text(canvas, hx + 2, hy + 2, "──", GOLD)
        put_text(canvas, hx, hy + 2, "═╡", YELLOW)
        # Flying snow puffs!
        put_text(canvas, hx - 3, hy + 1, "· *", WHITE + BOLD)
        put_text(canvas, hx - 3, hy + 2, "*~", WHITE)
    else:
        # Resting broom upright
        put_text(canvas, hx + 2, hy, "|", GOLD)
        put_text(canvas, hx + 2, hy + 1, "|", GOLD)
        put_text(canvas, hx + 2, hy + 2, "|", GOLD)
        put_text(canvas, hx + 1, hy + 3, "═╩", YELLOW)

    if happy:
        put_text(canvas, hx + 5, hy - 2, "♪", BRIGHT_GREEN + BOLD)


def get_scene_state(frame: int) -> tuple[int, int, int, bool]:
    """Compute (hedgehog_x, snow_amount, broom_phase, happy) for a frame index."""
    cycle = frame % 28
    if cycle < 18:
        # Hedgehog stands on the doorstep (x=28..32) sweeping snow off to the left
        hx = 31 - (cycle // 6)
        snow_amount = max(0, 14 - (cycle * 14) // 17)
        broom_phase = cycle % 2
        happy = False
    elif cycle < 24:
        # Admiring the clean doorstep!
        hx = 29
        snow_amount = 0
        broom_phase = 2
        happy = True
    else:
        # Fresh snow gently settles before next sweep
        hx = 31
        snow_amount = (cycle - 23) * 3
        broom_phase = 0
        happy = False
    return hx, snow_amount, broom_phase, happy


def render_frame(frame: int) -> list[str]:
    """Render a single 60x18 frame of the hedgehog sweeping snow."""
    canvas = make_canvas()
    draw_sky_and_trees(canvas, frame)
    draw_cottage(canvas, frame)

    hx, snow_amount, broom_phase, happy = get_scene_state(frame)
    draw_doorstep_and_ground(canvas, snow_amount)
    draw_hedgehog(canvas, hx, 11, broom_phase, happy=happy)

    # Bottom caption row (row 17)
    if happy:
        caption = "  * A tidy doorstep, ready for Christmas! *  "
    else:
        caption = "  Sweep, sweep... clearing snow off the doorstep  "
    put_text(canvas, (WIDTH - len(caption)) // 2, 17, caption, CYAN)

    return render_canvas(canvas)


def run_once() -> None:
    """Print one finished picture in color (at most 60x18) and exit."""
    # Frame 13 shows active sweeping with snow puffs and a little snow left on the step
    lines = render_frame(13)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(delay: float = 0.16) -> None:
    """Run the continuous terminal animation until Ctrl+C."""
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    frame = 0
    try:
        while True:
            lines = render_frame(frame)
            sys.stdout.write("\033[H" + "\n".join(lines))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A hedgehog sweeping snow off a doorstep."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the terminal scene."""
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0

    def _handle_sigterm(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _handle_sigterm)
    try:
        run_animation()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
