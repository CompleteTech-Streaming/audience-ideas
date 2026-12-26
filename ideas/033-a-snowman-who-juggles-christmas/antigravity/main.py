"""A snowman who juggles Christmas ornaments in a 60x18 terminal."""

from __future__ import annotations

import argparse
import math
import re
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
CURSOR_HOME = "\x1b[H"

# Standard ANSI colors
DIM_BLUE = "\x1b[34m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
WHITE = "\x1b[37m"
BRIGHT_WHITE = "\x1b[97m"
DIM_GRAY = "\x1b[90m"
RED = "\x1b[31m"
BRIGHT_RED = "\x1b[91m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
BRIGHT_MAGENTA = "\x1b[95m"
ORANGE = "\x1b[38;5;208m"
BROWN = "\x1b[38;5;130m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

SNOWMAN_CX = 30
LEFT_HAND_X = 18
RIGHT_HAND_X = 42
HAND_Y = 10
ARC_HEIGHT = 7.6


class OrnamentSpec(NamedTuple):
    glyph: str
    color: str
    cap_color: str


ORNAMENTS = (
    OrnamentSpec("@", BRIGHT_RED, BRIGHT_YELLOW),
    OrnamentSpec("*", BRIGHT_YELLOW, BRIGHT_WHITE),
    OrnamentSpec("o", BRIGHT_GREEN, BRIGHT_YELLOW),
    OrnamentSpec("#", BRIGHT_MAGENTA, BRIGHT_CYAN),
)

STARS = (
    (4, 2, 0.0),
    (11, 1, 1.3),
    (19, 3, 2.5),
    (25, 1, 0.7),
    (36, 2, 3.1),
    (44, 1, 1.9),
    (51, 3, 0.4),
    (55, 2, 2.2),
    (7, 5, 1.1),
    (53, 6, 2.8),
)

SNOWFLAKES = (
    (3, 1, 0.8, 0.2),
    (9, 4, 1.1, 1.5),
    (15, 2, 0.7, 2.3),
    (22, 6, 1.0, 0.9),
    (34, 3, 0.9, 1.8),
    (41, 5, 1.2, 2.7),
    (48, 2, 0.8, 0.5),
    (56, 4, 1.0, 1.2),
    (13, 9, 0.9, 2.1),
    (46, 8, 1.1, 0.4),
    (6, 7, 0.7, 1.6),
    (54, 10, 0.8, 2.9),
)


Grid = list[list[tuple[str, str]]]


def visible_len(text: str) -> int:
    """Return the visible character length of text, ignoring ANSI escapes."""
    return len(ANSI_RE.sub("", text))


def make_grid(width: int = WIDTH, height: int = HEIGHT) -> Grid:
    """Create a blank character/color grid."""
    return [[(" ", "") for _ in range(width)] for _ in range(height)]


def set_cell(grid: Grid, x: int, y: int, ch: str, color: str = "") -> None:
    """Safely place a single character into the grid if within bounds."""
    if 0 <= y < len(grid) and 0 <= x < len(grid[0]) and ch:
        grid[y][x] = (ch[0], color)


def draw_text(grid: Grid, x: int, y: int, text: str, color: str = "") -> None:
    """Draw a string horizontally starting at (x, y)."""
    for idx, ch in enumerate(text):
        set_cell(grid, x + idx, y, ch, color)


def draw_border(grid: Grid) -> None:
    """Draw the 60x18 winter frame."""
    title = " * JUGGLING SNOWMAN * "
    top_fill = WIDTH - 4 - len(title)
    top = "╭─" + title + ("─" * top_fill) + "─╮"
    draw_text(grid, 0, 0, top, CYAN)
    draw_text(grid, 2, 0, title, BRIGHT_WHITE)

    for y in range(1, HEIGHT - 1):
        set_cell(grid, 0, y, "│", CYAN)
        set_cell(grid, WIDTH - 1, y, "│", CYAN)

    footer = " Ctrl+C: Quit "
    bot_fill = WIDTH - 4 - len(footer)
    bottom = "╰─" + ("─" * bot_fill) + footer + "─╯"
    draw_text(grid, 0, HEIGHT - 1, bottom, CYAN)
    draw_text(grid, WIDTH - 2 - len(footer), HEIGHT - 1, footer, DIM_GRAY)


def draw_sky_and_snow(grid: Grid, t: float) -> None:
    """Draw twinkling stars and gently falling snowflakes."""
    for sx, sy, phase in STARS:
        twinkle = math.sin(t * 2.5 + phase)
        if twinkle > 0.45:
            set_cell(grid, sx, sy, "*", BRIGHT_YELLOW)
        elif twinkle > -0.2:
            set_cell(grid, sx, sy, "+", BRIGHT_WHITE)
        else:
            set_cell(grid, sx, sy, ".", DIM_GRAY)

    inner_h = HEIGHT - 3
    for base_x, base_y, speed, phase in SNOWFLAKES:
        y = 1 + int((base_y + t * speed * 2.2) % inner_h)
        sway = round(math.sin(t * 1.6 + phase))
        x = max(1, min(WIDTH - 2, base_x + sway))
        ch = "·" if (base_x + int(t)) % 2 == 0 else "°"
        color = BRIGHT_WHITE if speed >= 1.0 else BRIGHT_CYAN
        set_cell(grid, x, y, ch, color)


def draw_ground_and_decor(grid: Grid, t: float) -> None:
    """Draw snowy ground, a decorated pine tree on the left, and gifts on the right."""
    ground_y = HEIGHT - 2
    for x in range(1, WIDTH - 1):
        ch = "~" if (x % 4 in (0, 1)) else "^" if x % 7 == 0 else " "
        color = BRIGHT_WHITE if ch != " " else ""
        set_cell(grid, x, ground_y, ch, color)

    # Small decorated Christmas tree on the left (x=3..11, y=10..15)
    tree_cx = 7
    star_color = BRIGHT_YELLOW if math.sin(t * 4.0) > -0.3 else YELLOW
    set_cell(grid, tree_cx, 10, "*", star_color)

    tree_rows = (
        (11, "/\\"),
        (12, "/~~\\"),
        (13, "/~~~~\\"),
        (14, "/~~~~~~\\"),
    )
    for row_y, shape in tree_rows:
        start_x = tree_cx - len(shape) // 2
        draw_text(grid, start_x, row_y, shape, GREEN)

    # Twinkling lights on the tree
    lights = (
        (tree_cx, 12, BRIGHT_RED, 0.0),
        (tree_cx - 1, 13, BRIGHT_CYAN, 1.4),
        (tree_cx + 1, 13, BRIGHT_YELLOW, 2.2),
        (tree_cx - 2, 14, BRIGHT_MAGENTA, 0.8),
        (tree_cx + 2, 14, BRIGHT_RED, 3.0),
    )
    for lx, ly, lcolor, phase in lights:
        ch = "o" if math.sin(t * 3.2 + phase) > -0.4 else "."
        set_cell(grid, lx, ly, ch, lcolor)

    draw_text(grid, tree_cx - 1, 15, "| |", BROWN)

    # Wrapped Christmas gifts on the right (x=48..57, y=13..15)
    # Gift 1
    draw_text(grid, 48, 13, "v+v", BRIGHT_YELLOW)
    draw_text(grid, 48, 14, "[|]", BRIGHT_RED)
    draw_text(grid, 48, 15, "[_]", BRIGHT_RED)
    set_cell(grid, 49, 14, "|", BRIGHT_YELLOW)

    # Gift 2
    draw_text(grid, 53, 14, "v+v", BRIGHT_RED)
    draw_text(grid, 53, 15, "[|]", BRIGHT_GREEN)
    set_cell(grid, 54, 15, "|", BRIGHT_RED)


def draw_snowman(
    grid: Grid,
    t: float,
    left_arm_up: bool,
    right_arm_up: bool,
) -> None:
    """Draw the cheerful snowman centered at SNOWMAN_CX."""
    cx = SNOWMAN_CX

    # Top hat (y=4..6)
    draw_text(grid, cx - 2, 4, ".---.", DIM_GRAY)
    draw_text(grid, cx - 2, 5, "|===|", BRIGHT_RED)
    set_cell(grid, cx - 2, 5, "|", DIM_GRAY)
    set_cell(grid, cx + 2, 5, "|", DIM_GRAY)
    set_cell(grid, cx, 5, "#", BRIGHT_YELLOW)
    draw_text(grid, cx - 4, 6, "__|___|__", DIM_GRAY)

    # Head (y=7..8)
    draw_text(grid, cx - 4, 7, "(       )", BRIGHT_WHITE)
    draw_text(grid, cx - 4, 8, "(       )", BRIGHT_WHITE)

    # Eyes (blink briefly every few seconds)
    blink = (t % 4.0) > 3.85
    eye_ch = "-" if blink else "o"
    set_cell(grid, cx - 2, 7, eye_ch, DIM_GRAY)
    set_cell(grid, cx + 2, 7, eye_ch, DIM_GRAY)
    # Carrot nose
    set_cell(grid, cx, 7, ">", ORANGE)
    # Smile
    draw_text(grid, cx - 2, 8, "\\___/", RED)

    # Scarf (y=9) with fluttering tail
    draw_text(grid, cx - 3, 9, "~=====~", BRIGHT_RED)
    set_cell(grid, cx - 1, 9, "=", BRIGHT_GREEN)
    set_cell(grid, cx + 1, 9, "=", BRIGHT_GREEN)
    tail_wave = int(round(math.sin(t * 4.5)))
    if tail_wave >= 0:
        draw_text(grid, cx + 4, 9, "~~", BRIGHT_RED)
        set_cell(grid, cx + 5, 10, "~", BRIGHT_GREEN)
    else:
        set_cell(grid, cx + 4, 10, "\\", BRIGHT_RED)
        set_cell(grid, cx + 5, 11, "~", BRIGHT_GREEN)

    # Middle snowball (y=10..12)
    draw_text(grid, cx - 4, 10, "(   *   )", BRIGHT_WHITE)
    set_cell(grid, cx, 10, "*", DIM_GRAY)
    draw_text(grid, cx - 4, 11, "(   *   )", BRIGHT_WHITE)
    set_cell(grid, cx, 11, "*", DIM_GRAY)
    draw_text(grid, cx - 4, 12, "(   *   )", BRIGHT_WHITE)
    set_cell(grid, cx, 12, "*", DIM_GRAY)

    # Lower snowball (y=13..15)
    draw_text(grid, cx - 5, 13, "(         )", BRIGHT_WHITE)
    draw_text(grid, cx - 5, 14, "(    *    )", BRIGHT_WHITE)
    set_cell(grid, cx, 14, "*", DIM_GRAY)
    draw_text(grid, cx - 5, 15, "(_________)", BRIGHT_WHITE)

    # Stick arms reaching toward LEFT_HAND_X (18) and RIGHT_HAND_X (42)
    if left_arm_up:
        set_cell(grid, LEFT_HAND_X, 10, "\\", BROWN)
        draw_text(grid, LEFT_HAND_X + 1, 11, "\\______", BROWN)
    else:
        draw_text(grid, LEFT_HAND_X + 2, 11, "______", BROWN)
        set_cell(grid, LEFT_HAND_X + 1, 12, "/", BROWN)

    if right_arm_up:
        set_cell(grid, RIGHT_HAND_X, 10, "/", BROWN)
        draw_text(grid, cx + 5, 11, "______/", BROWN)
    else:
        draw_text(grid, cx + 5, 11, "______", BROWN)
        set_cell(grid, RIGHT_HAND_X - 1, 12, "\\", BROWN)


def ornament_state(index: int, count: int, t: float) -> tuple[float, float, str, bool]:
    """Compute (x, y, hand_side, is_glint) for an ornament in a cascade pattern.

    Returns hand_side in {"L", "R", ""} indicating if the ornament is currently
    held/scooped in a hand, and is_glint when near the apex of its arc.
    """
    cycle = (t * 0.55 + index / count) % 1.0
    going_right = cycle < 0.5
    u = (cycle * 2.0) if going_right else ((cycle - 0.5) * 2.0)

    x_from = LEFT_HAND_X if going_right else RIGHT_HAND_X
    x_to = RIGHT_HAND_X if going_right else LEFT_HAND_X
    hand_side = "L" if going_right else "R"

    dwell = 0.18
    if u < dwell:
        # Scoop down slightly in the throwing hand before release
        du = u / dwell
        scoop_x = x_from + (1.0 if going_right else -1.0) * math.sin(du * math.pi)
        scoop_y = HAND_Y + 0.9 * math.sin(du * math.pi)
        return scoop_x, scoop_y, hand_side, False

    air_u = (u - dwell) / (1.0 - dwell)
    x = x_from + (x_to - x_from) * air_u
    y = HAND_Y - ARC_HEIGHT * 4.0 * air_u * (1.0 - air_u)
    is_glint = 0.38 <= air_u <= 0.62
    return x, y, "", is_glint


def draw_ornament(
    grid: Grid,
    x: float,
    y: float,
    spec: OrnamentSpec,
    is_glint: bool,
) -> None:
    """Draw a 3x2 Christmas ornament centered at (round(x), round(y))."""
    ox = int(round(x))
    oy = int(round(y))

    # Clamp within inner frame
    ox = max(2, min(WIDTH - 3, ox))
    oy = max(2, min(HEIGHT - 3, oy))

    # Ornament hook/cap
    set_cell(grid, ox, oy - 1, "┬", spec.cap_color)
    # Ornament body
    set_cell(grid, ox - 1, oy, "(", spec.color)
    set_cell(grid, ox, oy, spec.glyph, BRIGHT_WHITE if is_glint else spec.color)
    set_cell(grid, ox + 1, oy, ")", spec.color)


def build_frame(t: float) -> Grid:
    """Build the full 60x18 character/color grid for time t."""
    grid = make_grid(WIDTH, HEIGHT)
    draw_sky_and_snow(grid, t)
    draw_ground_and_decor(grid, t)

    # Compute ornament positions first so snowman's arms react to catches/throws
    states = [ornament_state(i, len(ORNAMENTS), t) for i in range(len(ORNAMENTS))]
    left_arm_up = any(side == "L" for _, _, side, _ in states)
    right_arm_up = any(side == "R" for _, _, side, _ in states)

    draw_snowman(grid, t, left_arm_up=left_arm_up, right_arm_up=right_arm_up)

    for spec, (ox, oy, _, is_glint) in zip(ORNAMENTS, states):
        draw_ornament(grid, ox, oy, spec, is_glint)

    draw_border(grid)
    return grid


def render_grid(grid: Grid) -> str:
    """Serialize a Grid into an ANSI-colored string of HEIGHT lines."""
    lines: list[str] = []
    for row in grid:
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


def render_frame(t: float) -> str:
    """Render a complete 60x18 ANSI-colored frame for time t."""
    return render_grid(build_frame(t))


def run_once(t: float = 0.14) -> None:
    """Print one finished frame and return."""
    sys.stdout.write(render_frame(t) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 15.0) -> None:
    """Run the endless juggling animation until interrupted."""
    stop = False

    def handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    previous_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGTERM, handle_sigterm)

    frame_delay = 1.0 / fps
    start = time.monotonic()

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()

    try:
        while not stop:
            t = time.monotonic() - start
            frame = render_frame(t)
            sys.stdout.write(CURSOR_HOME + frame)
            sys.stdout.flush()
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, previous_sigterm)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A snowman who juggles Christmas ornaments."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Program entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
