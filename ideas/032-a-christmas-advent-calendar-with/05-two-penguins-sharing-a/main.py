#!/usr/bin/env python3
"""Advent Calendar Door 05: Two penguins sharing a scarf."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from typing import List, Tuple

WIDTH = 60
HEIGHT = 18

# ANSI color helpers
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_WHITE = "\x1b[97m"
FG_SILVER = "\x1b[37m"
FG_BLUE = "\x1b[34m"
FG_CYAN = "\x1b[96m"
FG_ICE = "\x1b[38;5;153m"
FG_NAVY = "\x1b[38;5;24m"
FG_PENGUIN = "\x1b[38;5;236m"
FG_ORANGE = "\x1b[38;5;208m"
FG_RED = "\x1b[91m"
FG_GREEN = "\x1b[92m"
FG_GOLD = "\x1b[93m"
FG_PINK = "\x1b[95m"
FG_TREE = "\x1b[38;5;28m"
FG_TRUNK = "\x1b[38;5;94m"


def make_canvas() -> Tuple[List[List[str]], List[List[str]]]:
    """Create a 60x18 character grid and parallel color grid."""
    chars = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]
    colors = [["" for _ in range(WIDTH)] for _ in range(HEIGHT)]
    return chars, colors


def put(
    chars: List[List[str]],
    colors: List[List[str]],
    row: int,
    col: int,
    text: str,
    color: str = "",
) -> None:
    """Place a string onto the canvas, clipping safely to bounds."""
    if not (0 <= row < HEIGHT):
        return
    for i, ch in enumerate(text):
        c = col + i
        if 0 <= c < WIDTH:
            chars[row][c] = ch
            colors[row][c] = color


def draw_border(chars: List[List[str]], colors: List[List[str]]) -> None:
    """Draw the advent calendar door frame."""
    top = "╭─[ 05 ]" + "─" * (WIDTH - 9) + "╮"
    bot = "╰" + "─" * 18 + " Two Penguins, One Scarf " + "─" * 15 + "╯"
    put(chars, colors, 0, 0, top, FG_ICE)
    put(chars, colors, 0, 2, "[ 05 ]", BOLD + FG_GOLD)
    for r in range(1, HEIGHT - 1):
        put(chars, colors, r, 0, "│", FG_ICE)
        put(chars, colors, r, WIDTH - 1, "│", FG_ICE)
    put(chars, colors, HEIGHT - 1, 0, bot, FG_ICE)
    put(chars, colors, HEIGHT - 1, 20, "Two Penguins, One Scarf", BOLD + FG_WHITE)


def draw_sky(chars: List[List[str]], colors: List[List[str]], tick: int) -> None:
    """Draw twinkling stars, crescent moon, and drifting snowflakes."""
    stars = [
        (2, 6),
        (3, 14),
        (2, 24),
        (4, 33),
        (2, 41),
        (3, 52),
        (5, 9),
        (5, 47),
    ]
    for idx, (r, c) in enumerate(stars):
        phase = (tick + idx * 2) % 6
        if phase < 2:
            put(chars, colors, r, c, "✦", BOLD + FG_GOLD)
        elif phase < 4:
            put(chars, colors, r, c, "*", FG_SILVER)
        else:
            put(chars, colors, r, c, "·", DIM + FG_SILVER)

    # Crescent moon in upper right
    put(chars, colors, 2, 54, "▄▀▀", BOLD + FG_GOLD)
    put(chars, colors, 3, 53, "█", BOLD + FG_GOLD)
    put(chars, colors, 4, 54, "▀▄▄", BOLD + FG_GOLD)

    # Falling snowflakes (deterministic paths)
    flakes = [
        (4, 0),
        (11, 3),
        (15, 1),
        (29, 4),
        (45, 2),
        (48, 5),
        (51, 1),
        (13, 6),
        (47, 3),
    ]
    for idx, (base_c, offset) in enumerate(flakes):
        r = 1 + ((tick // 2 + offset + idx * 2) % 13)
        sway = ((tick // 3 + idx) % 3) - 1
        c = 2 + ((base_c + sway) % (WIDTH - 4))
        if chars[r][c] == " ":
            glyph = "*" if idx % 2 == 0 else "·"
            put(chars, colors, r, c, glyph, FG_WHITE)


def draw_trees_and_snow(chars: List[List[str]], colors: List[List[str]]) -> None:
    """Draw snowy ground, snowdrifts, and a festive pine tree."""
    # Snow ground
    put(chars, colors, 15, 1, "▁" * (WIDTH - 2), FG_WHITE)
    put(chars, colors, 16, 1, "░" * (WIDTH - 2), FG_ICE)
    # Soft snowdrifts on the right
    put(chars, colors, 14, 48, "▄█████▄", FG_WHITE)
    put(chars, colors, 13, 50, "▄██▄", FG_ICE)

    # Small snow-dusted pine tree on the left
    put(chars, colors, 7, 7, "*", BOLD + FG_GOLD)
    put(chars, colors, 8, 6, "/^\\", FG_TREE)
    put(chars, colors, 9, 5, "/o^\\", FG_TREE)
    put(chars, colors, 9, 6, "o", BOLD + FG_RED)
    put(chars, colors, 10, 4, "/^*^\\", FG_TREE)
    put(chars, colors, 10, 6, "*", BOLD + FG_GOLD)
    put(chars, colors, 11, 3, "/^o^*^\\", FG_TREE)
    put(chars, colors, 11, 5, "o", BOLD + FG_CYAN)
    put(chars, colors, 11, 7, "*", BOLD + FG_RED)
    put(chars, colors, 12, 2, "/^^^^^^^\\", FG_TREE)
    put(chars, colors, 13, 6, "██", FG_TRUNK)
    put(chars, colors, 14, 4, "▄████▄", FG_WHITE)


def draw_penguins_and_scarf(
    chars: List[List[str]], colors: List[List[str]], tick: int
) -> None:
    """Draw two penguins huddled together sharing one long striped scarf."""
    blink = (tick % 16) in (14, 15)
    wing_up = (tick // 4) % 2 == 1
    flutter = (tick // 3) % 2

    # Warm little heart floating between them
    heart_row = 5 if (tick // 4) % 2 == 0 else 6
    put(chars, colors, heart_row, 29, "♥", BOLD + FG_PINK)

    # Left Penguin (cols 18..27, rows 6..15)
    put(chars, colors, 6, 20, "▄████▄", FG_PENGUIN)
    if blink:
        put(chars, colors, 7, 19, "██-██-██", FG_PENGUIN)
        put(chars, colors, 7, 21, "-", BOLD + FG_WHITE)
        put(chars, colors, 7, 24, "-", BOLD + FG_WHITE)
    else:
        put(chars, colors, 7, 19, "██•██•██", FG_PENGUIN)
        put(chars, colors, 7, 21, "•", BOLD + FG_WHITE)
        put(chars, colors, 7, 24, "•", BOLD + FG_WHITE)

    # Beak facing slightly right toward friend
    put(chars, colors, 8, 19, "███", FG_PENGUIN)
    put(chars, colors, 8, 22, "▼>", BOLD + FG_ORANGE)
    put(chars, colors, 8, 24, "███", FG_PENGUIN)

    # Left penguin body + white belly
    put(chars, colors, 10, 18, "▐██" if not wing_up else "╱██", FG_PENGUIN)
    put(chars, colors, 10, 21, "░░░░", FG_WHITE)
    put(chars, colors, 10, 25, "██▌", FG_PENGUIN)

    put(chars, colors, 11, 18, "▐█", FG_PENGUIN)
    put(chars, colors, 11, 20, "░░░░░░", FG_WHITE)
    put(chars, colors, 11, 26, "█▌", FG_PENGUIN)

    put(chars, colors, 12, 18, "▐█", FG_PENGUIN)
    put(chars, colors, 12, 20, "░░░░░░", FG_WHITE)
    put(chars, colors, 12, 26, "█▌", FG_PENGUIN)

    put(chars, colors, 13, 19, "▀█", FG_PENGUIN)
    put(chars, colors, 13, 21, "░░░░", FG_WHITE)
    put(chars, colors, 13, 25, "█▀", FG_PENGUIN)

    # Left penguin feet
    put(chars, colors, 14, 19, "▄▀", BOLD + FG_ORANGE)
    put(chars, colors, 14, 24, "▀▄", BOLD + FG_ORANGE)

    # Right Penguin (cols 32..41, rows 7..15 - slightly smaller, cozy)
    put(chars, colors, 7, 34, "▄████▄", FG_PENGUIN)
    if blink:
        put(chars, colors, 8, 33, "██-██-██", FG_PENGUIN)
        put(chars, colors, 8, 35, "-", BOLD + FG_WHITE)
        put(chars, colors, 8, 38, "-", BOLD + FG_WHITE)
    else:
        put(chars, colors, 8, 33, "██•██•██", FG_PENGUIN)
        put(chars, colors, 8, 35, "•", BOLD + FG_WHITE)
        put(chars, colors, 8, 38, "•", BOLD + FG_WHITE)

    # Beak facing slightly left toward friend
    put(chars, colors, 9, 33, "███", FG_PENGUIN)
    put(chars, colors, 9, 36, "<▼", BOLD + FG_ORANGE)
    put(chars, colors, 9, 38, "███", FG_PENGUIN)

    # Right penguin body + white belly
    put(chars, colors, 11, 32, "▐██", FG_PENGUIN)
    put(chars, colors, 11, 35, "░░░░", FG_WHITE)
    put(chars, colors, 11, 39, "██▌" if not wing_up else "██╲", FG_PENGUIN)

    put(chars, colors, 12, 32, "▐█", FG_PENGUIN)
    put(chars, colors, 12, 34, "░░░░░░", FG_WHITE)
    put(chars, colors, 12, 40, "█▌", FG_PENGUIN)

    put(chars, colors, 13, 33, "▀█", FG_PENGUIN)
    put(chars, colors, 13, 35, "░░░░", FG_WHITE)
    put(chars, colors, 13, 39, "█▀", FG_PENGUIN)

    # Right penguin feet
    put(chars, colors, 14, 33, "▄▀", BOLD + FG_ORANGE)
    put(chars, colors, 14, 38, "▀▄", BOLD + FG_ORANGE)

    # Shared festive striped scarf!
    # Wraps around left penguin's neck (row 9), bridges across (row 9-10),
    # wraps around right penguin's neck (row 10), and flutters to the right.
    scarf_segments = [
        (9, 19, "▓", BOLD + FG_RED),
        (9, 20, "▓", BOLD + FG_GREEN),
        (9, 21, "▓", BOLD + FG_RED),
        (9, 22, "▓", BOLD + FG_GOLD),
        (9, 23, "▓", BOLD + FG_RED),
        (9, 24, "▓", BOLD + FG_GREEN),
        (9, 25, "▓", BOLD + FG_RED),
        (9, 26, "▓", BOLD + FG_GOLD),
        # Bridge between the two penguins
        (9, 27, "▄", BOLD + FG_RED),
        (10, 27, "▀", BOLD + FG_GREEN),
        (10, 28, "▓", BOLD + FG_RED),
        (10, 29, "▓", BOLD + FG_GOLD),
        (10, 30, "▓", BOLD + FG_RED),
        (10, 31, "▓", BOLD + FG_GREEN),
        (10, 32, "▓", BOLD + FG_RED),
        # Around right penguin's neck
        (10, 33, "▓", BOLD + FG_GOLD),
        (10, 34, "▓", BOLD + FG_RED),
        (10, 35, "▓", BOLD + FG_GREEN),
        (10, 36, "▓", BOLD + FG_RED),
        (10, 37, "▓", BOLD + FG_GOLD),
        (10, 38, "▓", BOLD + FG_RED),
        (10, 39, "▓", BOLD + FG_GREEN),
        (10, 40, "▓", BOLD + FG_RED),
    ]
    for r, c, ch, col in scarf_segments:
        put(chars, colors, r, c, ch, col)

    # Fluttering scarf tail on the right (continuous, no gap)
    if flutter == 0:
        put(chars, colors, 10, 41, "▓", BOLD + FG_GOLD)
        put(chars, colors, 11, 41, "▀", BOLD + FG_GOLD)
        put(chars, colors, 11, 42, "▓", BOLD + FG_RED)
        put(chars, colors, 11, 43, "▓", BOLD + FG_GREEN)
        put(chars, colors, 11, 44, "═", BOLD + FG_GOLD)
    else:
        put(chars, colors, 10, 41, "▓", BOLD + FG_GOLD)
        put(chars, colors, 10, 42, "▓", BOLD + FG_RED)
        put(chars, colors, 10, 43, "▄", BOLD + FG_GREEN)
        put(chars, colors, 11, 43, "▀", BOLD + FG_GREEN)
        put(chars, colors, 11, 44, "~", BOLD + FG_GOLD)


def render_frame(tick: int = 0) -> str:
    """Render a single 60x18 frame as an ANSI-colored string."""
    chars, colors = make_canvas()
    draw_border(chars, colors)
    draw_sky(chars, colors, tick)
    draw_trees_and_snow(chars, colors)
    draw_penguins_and_scarf(chars, colors, tick)

    lines: List[str] = []
    for r in range(HEIGHT):
        row_parts: List[str] = []
        last_color = ""
        for c in range(WIDTH):
            col = colors[r][c]
            if col != last_color:
                if col:
                    row_parts.append(RESET + col)
                else:
                    row_parts.append(RESET)
                last_color = col
            row_parts.append(chars[r][c])
        if last_color:
            row_parts.append(RESET)
        lines.append("".join(row_parts))
    return "\n".join(lines)


def run_animation(fps: float = 8.0) -> None:
    """Run the endless terminal animation until interrupted."""
    delay = 1.0 / fps
    tick = 0

    def _handle_sigterm(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _handle_sigterm)

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(tick)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Advent Calendar Door 05: Two penguins sharing a scarf."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_frame(0) + "\n")
        sys.stdout.flush()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
