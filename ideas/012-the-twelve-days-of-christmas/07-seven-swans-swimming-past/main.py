"""Seven swans swimming past in the moonlight (60x18 terminal scene)."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes (256-color foregrounds for broad terminal compatibility)
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[H"
CLEAR_SCREEN = "\x1b[2J\x1b[H"

C_STAR_DIM = "\x1b[38;5;60m"
C_STAR_BRIGHT = "\x1b[38;5;229m"
C_MOON_CORE = "\x1b[38;5;229m"
C_MOON_GLOW = "\x1b[38;5;186m"
C_HILL = "\x1b[38;5;23m"
C_WATER_DARK = "\x1b[38;5;24m"
C_WATER_MID = "\x1b[38;5;31m"
C_WATER_MOON = "\x1b[38;5;222m"
C_WATER_SHINE = "\x1b[38;5;230m"
C_SWAN_WHITE = "\x1b[38;5;255m"
C_SWAN_SHADE = "\x1b[38;5;153m"
C_SWAN_BEAK = "\x1b[38;5;214m"
C_SWAN_WAKE = "\x1b[38;5;117m"
C_CAPTION = "\x1b[38;5;189m"

# Fixed starfield: (col, row, phase_offset)
STARS: list[tuple[int, int, int]] = [
    (4, 0, 0),
    (16, 0, 3),
    (29, 0, 5),
    (39, 0, 1),
    (57, 1, 4),
    (9, 2, 2),
    (22, 1, 4),
    (34, 2, 1),
    (13, 4, 3),
    (27, 4, 5),
    (5, 5, 2),
    (38, 4, 0),
    (56, 4, 2),
]

# Full moon centered near col 48, rows 0..4
MOON_ART: list[tuple[int, int, str, str]] = [
    (46, 0, " .---. ", C_MOON_GLOW),
    (45, 1, ".' o   '.", C_MOON_CORE),
    (44, 2, "|   .   o |", C_MOON_CORE),
    (45, 3, "'.     .'", C_MOON_GLOW),
    (46, 4, " '---' ", C_MOON_GLOW),
]

# Distant shoreline / pine silhouette on rows 6 and 7
SHORE_ROW_6 = "     /\\       /\\  /\\           /\\              /\\    /\\     "
SHORE_ROW_7 = "~~~~/**\\~~/\\~/**\\/  \\~~/\\~~~~~/  \\~~~~~~~~~~~~/  \\~~/**\\~~~~"

# Foreground swan (6 cols x 3 rows) and mid-ground swan (5 cols x 2 rows)
FG_SWAN_A = [
    "  __ ",
    " /o> ",
    "~(__)",
]
FG_SWAN_B = [
    "  __ ",
    " (o> ",
    "~(__)",
]

BG_SWAN_A = [
    " _o>",
    "~(_)",
]
BG_SWAN_B = [
    " (o>",
    "~(_)",
]

# 7 swans total: 3 in mid-ground lane (row 9), 4 in foreground lane (rows 12-13)
# Each entry: (initial_x, y, speed_cols_per_frame, is_foreground)
SWAN_SPECS: list[tuple[float, int, float, bool]] = [
    (8.0, 9, 0.35, False),
    (26.0, 9, 0.35, False),
    (44.0, 9, 0.35, False),
    (2.0, 12, 0.55, True),
    (17.0, 13, 0.55, True),
    (32.0, 12, 0.55, True),
    (47.0, 13, 0.55, True),
]


def _make_canvas() -> list[list[tuple[str, str]]]:
    """Create a blank WIDTH x HEIGHT canvas of (char, color) cells."""
    return [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]


def _put(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    ch: str,
    color: str,
) -> None:
    """Place a single character on the canvas if within bounds."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = (ch, color)


def _put_str(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    text: str,
    color: str,
    transparent_space: bool = True,
) -> None:
    """Draw a string onto the canvas starting at (x, y)."""
    for idx, ch in enumerate(text):
        if transparent_space and ch == " ":
            continue
        _put(canvas, x + idx, y, ch, color)


def _draw_sky_and_moon(canvas: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw twinkling stars, full moon, and distant pine shoreline."""
    for sx, sy, phase in STARS:
        cycle = (frame + phase) % 12
        if cycle < 3:
            ch, col = "✦", C_STAR_BRIGHT
        elif cycle < 7:
            ch, col = "·", C_STAR_DIM
        else:
            ch, col = "*", C_STAR_DIM
        _put(canvas, sx, sy, ch, col)

    for mx, my, line, color in MOON_ART:
        _put_str(canvas, mx, my, line, color, transparent_space=False)

    _put_str(canvas, 0, 6, SHORE_ROW_6[:WIDTH], C_HILL)
    _put_str(canvas, 0, 7, SHORE_ROW_7[:WIDTH], C_HILL)


def _draw_water(canvas: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw moonlit water ripples with a shimmering reflection column below the moon."""
    moon_center = 49
    for y in range(8, HEIGHT - 1):
        half_width = 2 + (y - 8) // 2
        for x in range(WIDTH):
            dist_from_moon = abs(x - moon_center)
            h = (x * 17 + y * 31 + frame * 5) % 19
            if dist_from_moon <= half_width:
                if (x + frame * 2 + y) % 5 == 0:
                    _put(canvas, x, y, "≈", C_WATER_SHINE)
                elif (x - frame + y * 2) % 3 == 0:
                    _put(canvas, x, y, "~", C_WATER_MOON)
                elif h < 3:
                    _put(canvas, x, y, "-", C_WATER_MOON)
            else:
                if h in (0, 1):
                    _put(canvas, x, y, "~", C_WATER_MID)
                elif h == 9 and (y % 2 == 0):
                    _put(canvas, x, y, "-", C_WATER_DARK)


def _draw_swan(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    is_fg: bool,
    frame: int,
    index: int,
) -> None:
    """Draw a single swan with a clean margin, colored beak, wake, and gentle bobbing."""
    bob = int(round(0.4 * math.sin((frame + index * 2) * 0.45)))
    sy = y + bob
    sprite = (
        (FG_SWAN_A if (frame + index) % 6 < 3 else FG_SWAN_B)
        if is_fg
        else (BG_SWAN_A if (frame + index) % 6 < 3 else BG_SWAN_B)
    )
    sprite_w = len(sprite[0])
    # Clear 1-cell horizontal padding around swan rows so ripples don't touch it
    for row_idx in range(len(sprite)):
        cy = sy + row_idx
        for pad_col in (-1, sprite_w):
            _put(canvas, (x + pad_col) % WIDTH, cy, " ", "")

    for row_idx, line in enumerate(sprite):
        for col_idx, ch in enumerate(line):
            cx = (x + col_idx) % WIDTH
            cy = sy + row_idx
            if ch == " ":
                _put(canvas, cx, cy, " ", "")
                continue
            if ch == ">":
                color = C_SWAN_BEAK
            elif ch == "~":
                color = C_SWAN_WAKE
            elif row_idx == len(sprite) - 1 and ch in ("(", ")", "_"):
                color = C_SWAN_SHADE if col_idx == len(line) - 1 else C_SWAN_WHITE
            else:
                color = C_SWAN_WHITE
            _put(canvas, cx, cy, ch, color)


def render_frame(frame: int = 0) -> str:
    """Render one complete 60x18 frame as an ANSI-colored string."""
    canvas = _make_canvas()
    _draw_sky_and_moon(canvas, frame)
    _draw_water(canvas, frame)

    for idx, (init_x, y, speed, is_fg) in enumerate(SWAN_SPECS):
        pos_x = int(round(init_x + frame * speed)) % WIDTH
        _draw_swan(canvas, pos_x, y, is_fg, frame, idx)

    caption = "~ Seven swans a-swimming in the moonlight ~"
    cap_x = (WIDTH - len(caption)) // 2
    _put_str(canvas, cap_x, HEIGHT - 1, caption, C_CAPTION, transparent_space=False)

    lines: list[str] = []
    for row in canvas:
        out: list[str] = []
        active_color = ""
        for ch, color in row:
            if color != active_color:
                if active_color:
                    out.append(RESET)
                if color:
                    out.append(color)
                active_color = color
            out.append(ch)
        if active_color:
            out.append(RESET)
        lines.append("".join(out))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the seven swans animation or print a single frame with --once."""
    parser = argparse.ArgumentParser(
        description="Seven swans swimming past in the moonlight."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(render_frame(0))
        return 0

    running = True

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        frame = 0
        while running:
            sys.stdout.write(CLEAR_HOME + render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.14)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
