#!/usr/bin/env python3
"""A flock of geese pulling a tiny sleigh across a winter night sky."""

from __future__ import annotations

import argparse
import math
import re
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME = "\033[H"
CLEAR = "\033[2J"

# ANSI foreground colours
C_NIGHT_STAR = "\033[93m"   # bright yellow
C_DIM_STAR = "\033[90m"     # dim grey
C_MOON = "\033[93m"         # bright yellow
C_SNOW = "\033[97m"         # bright white
C_PINE = "\033[32m"         # green
C_PINE_TOP = "\033[92m"     # bright green
C_HILL = "\033[36m"         # cyan-tinted snow shadow
C_SLEIGH_RED = "\033[91m"   # bright red
C_SLEIGH_DARK = "\033[31m"  # red
C_GOLD = "\033[93m"         # bright gold/yellow
C_HARNESS = "\033[33m"      # warm gold/amber
C_GIFT_G = "\033[92m"       # bright green
C_GIFT_B = "\033[94m"       # bright blue
C_GOOSE_BODY = "\033[97m"   # bright white
C_GOOSE_WING = "\033[37m"   # silver/white
C_GOOSE_HEAD = "\033[90m"   # dark slate (Canada goose neck/head)
C_BEAK = "\033[93m"         # orange-yellow beak
C_LANTERN = "\033[93m"      # warm lantern glow

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

# Fixed starfield: (col, row, char, phase)
STARS = [
    (3, 1, "✦", 0),
    (11, 0, "·", 2),
    (18, 2, "*", 4),
    (25, 0, "·", 1),
    (34, 1, "✦", 3),
    (43, 0, "·", 5),
    (56, 4, "*", 2),
    (6, 4, "·", 3),
    (22, 4, "·", 0),
    (57, 9, "·", 4),
    (2, 11, "*", 1),
]

# Snowflake seeds: (start_col, start_row, speed_x, speed_y, char)
SNOWFLAKES = [
    (5, 1, -1, 1, "·"),
    (15, 3, -1, 1, "*"),
    (27, 2, -1, 1, "·"),
    (39, 1, -1, 1, "*"),
    (48, 5, -1, 1, "·"),
    (55, 2, -1, 1, "·"),
    (12, 8, -1, 1, "·"),
    (31, 9, -1, 1, "*"),
    (45, 11, -1, 1, "·"),
    (20, 12, -1, 1, "·"),
]

# Goose positions in V-formation: (base_x, base_y, wing_phase_offset)
# Lead goose at front-right, 4 wing geese trailing in a V.
FLOCK_LAYOUT = [
    (47, 7, 0),   # Lead goose
    (38, 4, 1),   # Upper inner
    (29, 2, 0),   # Upper outer
    (38, 10, 3),  # Lower inner
    (29, 12, 2),  # Lower outer
]

# Wing frames for a goose (2 rows tall, 8 cols wide)
# Row 0: flapping wing + raised head/beak
# Row 1: tail, plump body, curved neck
GOOSE_FRAMES = [
    # 0: wings high up
    (
        " \\\\  ╭o>",
        "~=(___╯ ",
    ),
    # 1: wings mid-down
    (
        " _\\_ ╭o>",
        "~=(___╯ ",
    ),
    # 2: wings down
    (
        "     ╭o>",
        "~=(_\\_╯ ",
    ),
    # 3: wings mid-up
    (
        "  /_ ╭o>",
        "~=(___╯ ",
    ),
]


def strip_ansi(text: str) -> str:
    """Return text with all ANSI escape sequences removed."""
    return ANSI_RE.sub("", text)


def make_canvas(width: int = WIDTH, height: int = HEIGHT) -> list[list[tuple[str, str]]]:
    """Create a blank 2D canvas of (char, color_code) cells."""
    return [[(" ", "") for _ in range(width)] for _ in range(height)]


def put_char(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    ch: str,
    color: str = "",
) -> None:
    """Place a single character on the canvas if within bounds."""
    if 0 <= y < len(canvas) and 0 <= x < len(canvas[0]) and ch != " ":
        canvas[y][x] = (ch, color)


def put_text(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    text: str,
    color: str = "",
) -> None:
    """Draw a string onto the canvas, skipping spaces so background shows through."""
    for i, ch in enumerate(text):
        if ch != " ":
            put_char(canvas, x + i, y, ch, color)


def draw_sky(canvas: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw twinkling stars, crescent moon, and drifting snowflakes."""
    for col, row, ch, phase in STARS:
        twinkle = (frame + phase) % 6
        if twinkle == 0:
            color = C_DIM_STAR
            draw_ch = "·"
        elif twinkle == 3:
            color = C_NIGHT_STAR
            draw_ch = ch
        else:
            color = C_SNOW if ch == "*" else C_NIGHT_STAR
            draw_ch = ch
        put_char(canvas, col, row, draw_ch, color)

    # Drifting snow (keep clear of the moon in top-right)
    for sx, sy, vx, vy, ch in SNOWFLAKES:
        x = (sx + frame * vx) % WIDTH
        y = (sy + (frame // 2) * vy) % (HEIGHT - 4)
        if 52 <= x <= 57 and 1 <= y <= 3:
            continue
        put_char(canvas, x, y, ch, C_SNOW)

    # Crescent moon in top-right corner
    moon_lines = [
        " ▄▀▀",
        "█   ",
        " ▀▄▄",
    ]
    for dy, line in enumerate(moon_lines):
        put_text(canvas, 53, 1 + dy, line, C_MOON)


def draw_ground(canvas: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw scrolling snowy hills and pine trees along the bottom rows."""
    # Gentle rolling snow hill on rows 16..17
    for x in range(WIDTH):
        world_x = x + frame
        hill_h = 1 if (math.sin(world_x * 0.16) > 0.35) else 0
        top_row = 16 - hill_h
        put_char(canvas, x, top_row, "▄" if hill_h == 0 else "▀", C_SNOW)
        for r in range(top_row + 1, HEIGHT):
            put_char(canvas, x, r, "█", C_SNOW if r == 16 else C_HILL)

    # Pine trees scrolling left, sitting on the snow
    tree_spacing = 15
    offset = frame % tree_spacing
    for base in range(-offset, WIDTH + tree_spacing, tree_spacing):
        tree_idx = (base + frame) // tree_spacing
        if tree_idx % 2 == 0:
            put_text(canvas, base, 13, " ▲ ", C_PINE_TOP)
            put_text(canvas, base, 14, "▲█▲", C_PINE)
            put_text(canvas, base, 15, "▀█▀", C_PINE)
        else:
            put_text(canvas, base + 1, 14, "▲", C_PINE_TOP)
            put_text(canvas, base, 15, "▲█▲", C_PINE)


def _draw_trace(
    canvas: list[list[tuple[str, str]]],
    x0: int,
    y0: int,
    x1: int,
    y1: int,
) -> None:
    """Draw a clean single-pixel-thick harness trace between two points."""
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    prev_y = y0
    for s in range(0, steps + 1):
        px = round(x0 + (x1 - x0) * (s / steps))
        py = round(y0 + (y1 - y0) * (s / steps))
        if py == prev_y:
            ch = "─"
        elif py < prev_y:
            ch = "╱"
        else:
            ch = "╲"
        put_char(canvas, px, py, ch, C_HARNESS)
        prev_y = py


def draw_harness(
    canvas: list[list[tuple[str, str]]],
    sleigh_x: int,
    sleigh_y: int,
    geese_coords: list[tuple[int, int]],
) -> None:
    """Draw a clean branching golden harness from the sleigh hitch to the V-flock."""
    hitch_x = sleigh_x + 11
    hitch_y = sleigh_y + 2
    bridle_x = hitch_x + 6
    bridle_y = hitch_y

    # Main tow line from sleigh hitch to central bridle
    _draw_trace(canvas, hitch_x, hitch_y, bridle_x, bridle_y)

    # Branch to lead goose (index 0)
    lead_x, lead_y = geese_coords[0]
    _draw_trace(canvas, bridle_x, bridle_y, lead_x - 1, lead_y + 1)

    # Upper wing: bridle -> upper outer (2), with a clean spur to upper inner (1)
    u_in_x, u_in_y = geese_coords[1]
    u_out_x, u_out_y = geese_coords[2]
    _draw_trace(canvas, bridle_x, bridle_y, u_out_x - 1, u_out_y + 1)
    _draw_trace(canvas, bridle_x + 2, bridle_y - 2, u_in_x - 1, u_in_y + 1)

    # Lower wing: bridle -> lower outer (4), with a clean spur to lower inner (3)
    l_in_x, l_in_y = geese_coords[3]
    l_out_x, l_out_y = geese_coords[4]
    _draw_trace(canvas, bridle_x, bridle_y, l_out_x - 1, l_out_y + 1)
    _draw_trace(canvas, bridle_x + 2, bridle_y + 1, l_in_x - 1, l_in_y + 1)


def draw_sleigh(canvas: list[list[tuple[str, str]]], x: int, y: int, frame: int) -> None:
    """Draw a tiny festive sleigh with wrapped gifts and golden runners."""
    # Sparkle trail behind sleigh
    trail_chars = ["·", "*", "·"]
    for i, ch in enumerate(trail_chars):
        tx = x - 2 - i * 2 - (frame % 2)
        ty = y + 3 - (i % 2)
        if 0 <= tx < WIDTH:
            put_char(canvas, tx, ty, ch, C_GOLD if i == 1 else C_SNOW)

    # Tiny presents & lantern
    put_text(canvas, x + 2, y, "▄", C_GIFT_G)
    put_text(canvas, x + 3, y, "█", C_GOLD)
    put_text(canvas, x + 4, y, "▄", C_GIFT_B)
    put_text(canvas, x + 8, y, "✦", C_LANTERN if frame % 2 == 0 else C_GOLD)

    # Sleigh seat & body
    put_text(canvas, x + 1, y + 1, "╭┴─┴╮", C_SLEIGH_RED)
    put_text(canvas, x + 8, y + 1, "│", C_GOLD)
    put_text(canvas, x, y + 2, "╭┴─────┴─╮", C_SLEIGH_RED)
    put_text(canvas, x + 10, y + 2, "─", C_GOLD)

    # Curved golden runners
    put_text(canvas, x, y + 3, "╰═╦════╦═╯", C_GOLD)


def draw_goose(canvas: list[list[tuple[str, str]]], x: int, y: int, wing_phase: int) -> None:
    """Draw a single flapping goose facing right."""
    wing_row, body_row = GOOSE_FRAMES[wing_phase % len(GOOSE_FRAMES)]

    # Row 0: wing tip + raised head/beak (" \\\\  ╭o>")
    for i, ch in enumerate(wing_row):
        if ch == " ":
            continue
        if ch == ">":
            color = C_BEAK
        elif ch in ("╭", "o"):
            color = C_GOOSE_HEAD
        else:
            color = C_GOOSE_WING
        put_char(canvas, x + i, y, ch, color)

    # Row 1: tail, body, neck ("~=(___╯ ")
    for i, ch in enumerate(body_row):
        if ch == " ":
            continue
        if ch == "╯":
            color = C_GOOSE_HEAD
        elif ch in ("\\", "/"):
            color = C_GOOSE_WING
        else:
            color = C_GOOSE_BODY
        put_char(canvas, x + i, y + 1, ch, color)


def render_frame(frame: int) -> str:
    """Render a single 60x18 ANSI-coloured frame as a string."""
    canvas = make_canvas(WIDTH, HEIGHT)

    # Subtle vertical bobbing for the sleigh and flock
    bob = round(math.sin(frame * 0.45) * 0.7)
    sleigh_x = 6
    sleigh_y = 7 + bob

    draw_sky(canvas, frame)
    draw_ground(canvas, frame)

    geese_coords: list[tuple[int, int]] = []
    for idx, (gx, gy, phase_off) in enumerate(FLOCK_LAYOUT):
        # Each goose bobs slightly out of phase for a natural flight wave
        g_bob = round(math.sin((frame + idx) * 0.45) * 0.7)
        geese_coords.append((gx, gy + g_bob))

    draw_harness(canvas, sleigh_x, sleigh_y, geese_coords)
    draw_sleigh(canvas, sleigh_x, sleigh_y, frame)

    for idx, (gx, gy) in enumerate(geese_coords):
        wing_phase = (frame + FLOCK_LAYOUT[idx][2]) % len(GOOSE_FRAMES)
        draw_goose(canvas, gx, gy, wing_phase)

    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        last_color = ""
        for ch, color in row:
            if color != last_color:
                if last_color:
                    parts.append(RESET)
                if color:
                    parts.append(color)
                last_color = color
            parts.append(ch)
        if last_color:
            parts.append(RESET)
        lines.append("".join(parts))

    return "\n".join(lines)


def run_once() -> None:
    """Print one finished frame in colour and exit."""
    print(render_frame(frame=0))


def run_animation(fps: float = 8.0) -> None:
    """Run the looping terminal animation until Ctrl+C."""
    delay = 1.0 / fps
    frame = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR)
    sys.stdout.flush()
    try:
        while True:
            output = render_frame(frame)
            sys.stdout.write(HOME + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="A flock of geese pulling a tiny sleigh across a winter night sky."
    )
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
