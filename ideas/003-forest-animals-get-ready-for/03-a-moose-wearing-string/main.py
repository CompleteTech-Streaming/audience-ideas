"""A moose wearing twinkling Christmas string lights on its antlers."""

from __future__ import annotations

import argparse
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
HOME_CURSOR = "\033[H"

# ANSI foreground colors
CYAN = "\033[36m"
BRIGHT_CYAN = "\033[96m"
WHITE = "\033[97m"
GRAY = "\033[90m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[92m"
BROWN = "\033[33m"
DARK_BROWN = "\033[38;5;94m"
TAN = "\033[38;5;180m"
WARM_YELLOW = "\033[93m"
BRIGHT_RED = "\033[91m"
BRIGHT_MAGENTA = "\033[95m"

LIGHT_COLORS = [
    BRIGHT_RED,
    WARM_YELLOW,
    BRIGHT_GREEN,
    BRIGHT_CYAN,
    BRIGHT_MAGENTA,
]

# Side-profile moose placed at col 15..44, rows 2..15.
# Antlers span rows 2..5; head & big moose snout rows 5..8; body rows 9..15.
MOOSE_OFFSET_X = 15
MOOSE_LINES: list[tuple[int, str]] = [
    (2,  r"          \  |  /   \  |  /   "),
    (3,  r"         \_\_|/_/   \_\_|/_/  "),
    (4,  r"          \____/     \____/   "),
    (5,  r"            \___\___/___/     "),
    (6,  r"           <_  (  o  )___     "),
    (7,  r"             /           \    "),
    (8,  r"            |          o  )   "),
    (9,  r"             \     \_____/    "),
    (10, r"        ______\___/( )        "),
    (11, r"       /              \__     "),
    (12, r"      |   __________     \~   "),
    (13, r"      |  /          \    |    "),
    (14, r"      | |            |   |    "),
    (15, r"      ^ ^            ^   ^    "),
]

# String light bulbs (row, col, color_index) placed along the antlers & wire.
# None of these overlap the eyes (row 6, col 33) or snout (row 8, col 38).
LIGHT_BULBS: list[tuple[int, int, int]] = [
    (2, 24, 0),
    (2, 28, 1),
    (2, 32, 2),
    (2, 34, 3),
    (2, 38, 4),
    (2, 42, 0),
    (3, 23, 2),
    (3, 30, 4),
    (3, 34, 1),
    (3, 41, 3),
    (4, 25, 1),
    (4, 31, 0),
    (4, 36, 2),
    (4, 40, 4),
    (5, 28, 3),
    (5, 33, 1),
    (5, 38, 0),
]

# Decorative pine trees framing the clearing
LEFT_TREE: list[tuple[int, int, str]] = [
    (8, 4, "▲"),
    (9, 3, "/▲\\"),
    (10, 2, "/▲▲▲\\"),
    (11, 1, "/▲▲▲▲▲\\"),
    (12, 0, "/▲▲▲▲▲▲▲\\"),
    (13, 4, "|"),
    (14, 4, "|"),
]

RIGHT_TREE: list[tuple[int, int, str]] = [
    (7, 53, "▲"),
    (8, 52, "/▲\\"),
    (9, 51, "/▲▲▲\\"),
    (10, 50, "/▲▲▲▲▲\\"),
    (11, 49, "/▲▲▲▲▲▲▲\\"),
    (12, 53, "|"),
    (13, 53, "|"),
]

SNOWFLAKE_SEEDS: list[tuple[int, int, int]] = [
    (2, 0, 1),
    (8, 1, 2),
    (14, 0, 1),
    (21, 1, 1),
    (47, 0, 2),
    (56, 1, 1),
    (5, 4, 1),
    (52, 3, 1),
    (11, 6, 2),
    (48, 6, 1),
    (10, 11, 1),
    (47, 13, 2),
]


def _make_canvas() -> list[list[tuple[str, str]]]:
    """Create a blank WIDTH x HEIGHT canvas of (char, color) cells."""
    return [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]


def _put_str(
    canvas: list[list[tuple[str, str]]],
    row: int,
    col: int,
    text: str,
    color: str,
) -> None:
    """Draw a string onto the canvas, clipping safely to bounds."""
    if not (0 <= row < HEIGHT):
        return
    for offset, ch in enumerate(text):
        x = col + offset
        if 0 <= x < WIDTH and ch != " ":
            canvas[row][x] = (ch, color)


def _draw_sky_and_snow(
    canvas: list[list[tuple[str, str]]],
    tick: int,
) -> None:
    """Draw twinkling stars, falling snowflakes, and snowy ground."""
    stars = [(3, 1, "✦"), (18, 0, "·"), (30, 0, "*"), (45, 0, "·"), (55, 1, "✦")]
    for sx, sy, glyph in stars:
        color = WARM_YELLOW if (tick + sx) % 6 < 4 else GRAY
        _put_str(canvas, sy, sx, glyph, color)

    for seed_x, seed_y, speed in SNOWFLAKE_SEEDS:
        y = (seed_y + tick * speed) % (HEIGHT - 3)
        x = (seed_x + (tick // 3) * (1 if speed == 1 else -1)) % WIDTH
        glyph = "*" if speed == 1 else "·"
        _put_str(canvas, y, x, glyph, WHITE)

    # Snowy ground on bottom 2 rows
    _put_str(canvas, 16, 0, "_" * WIDTH, BRIGHT_CYAN)
    mound = "~  *   ~    ~  *   ~   ~    *   ~  *   ~   ~   *   ~  "
    _put_str(canvas, 17, 2, mound[: WIDTH - 4], CYAN)


def _draw_trees(canvas: list[list[tuple[str, str]]]) -> None:
    """Draw snow-dusted pine trees framing the clearing."""
    for row, col, text in LEFT_TREE + RIGHT_TREE:
        color = DARK_BROWN if text == "|" else GREEN
        _put_str(canvas, row, col, text, color)


def _draw_moose(canvas: list[list[tuple[str, str]]], tick: int) -> None:
    """Draw the moose, with blinking eye, festive scarf, and cold-air breath."""
    for row, line in MOOSE_LINES:
        for i, ch in enumerate(line):
            if ch == " ":
                continue
            x = MOOSE_OFFSET_X + i
            if not (0 <= x < WIDTH):
                continue
            if row <= 5:
                color = TAN
            elif row == 6 and ch == "o":
                if tick % 20 == 19:
                    ch = "-"
                color = WHITE
            elif row == 8 and ch == "o":
                color = DARK_BROWN
            elif row == 15:
                color = DARK_BROWN
            else:
                color = BROWN
            canvas[row][x] = (ch, color)

    # Cozy red & green scarf around the moose's neck
    _put_str(canvas, 10, 30, "====", BRIGHT_RED)
    _put_str(canvas, 11, 31, "||", BRIGHT_GREEN)

    # Warm breath puff in the cold night air
    breath_phase = tick % 8
    if breath_phase in (1, 2):
        _put_str(canvas, 8, 45, "°", BRIGHT_CYAN)
    elif breath_phase in (3, 4):
        _put_str(canvas, 7, 47, "o", CYAN)


def _draw_string_lights(canvas: list[list[tuple[str, str]]], tick: int) -> None:
    """Draw the wire and twinkling bulbs across the antlers."""
    # Wire draped between the two antlers
    _put_str(canvas, 4, 31, "~.~", GRAY)

    for idx, (row, col, color_idx) in enumerate(LIGHT_BULBS):
        if not (0 <= row < HEIGHT and 0 <= col < WIDTH):
            continue
        # On tick 0 (--once), light up all bulbs brightly; otherwise twinkle
        is_lit = tick == 0 or ((tick + idx) % 4) != 0
        if is_lit:
            color = LIGHT_COLORS[(color_idx + tick // 3) % len(LIGHT_COLORS)]
            glyph = "●" if (tick + idx) % 2 == 0 else "✦"
        else:
            color = GRAY
            glyph = "o"
        canvas[row][col] = (glyph, color)


def _draw_banner(canvas: list[list[tuple[str, str]]], tick: int) -> None:
    """Draw a short festive caption on the bottom snow line."""
    msg = " * Moose's Antler Lights * "
    col = (WIDTH - len(msg)) // 2
    color = WARM_YELLOW if (tick // 3) % 2 == 0 else BRIGHT_GREEN
    _put_str(canvas, 17, col, msg, color)


def render_frame(tick: int = 0) -> str:
    """Render one complete 60x18 frame with ANSI color codes."""
    canvas = _make_canvas()
    _draw_sky_and_snow(canvas, tick)
    _draw_trees(canvas)
    _draw_moose(canvas, tick)
    _draw_string_lights(canvas, tick)
    _draw_banner(canvas, tick)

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
    return "\n".join(lines)


def run_animation(fps: float = 8.0) -> None:
    """Run the looping terminal animation until interrupted with Ctrl+C."""
    delay = 1.0 / fps
    tick = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(tick)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the moose string lights scene."""
    parser = argparse.ArgumentParser(
        description="A moose wearing twinkling string lights on its antlers."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one frame and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_frame(tick=0) + "\n")
        sys.stdout.flush()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
