#!/usr/bin/env python3
"""Winter Animal Games: A medal ceremony with a frog, a goat, and a pig."""

from __future__ import annotations

import argparse
import re
import sys
import time

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

# Foreground colors
WHITE = "\x1b[97m"
SILVER = "\x1b[37m"
GRAY = "\x1b[90m"
GOLD = "\x1b[93m"
BRONZE = "\x1b[33m"
GREEN = "\x1b[92m"
DARK_GREEN = "\x1b[32m"
PINK = "\x1b[95m"
CYAN = "\x1b[96m"
BLUE = "\x1b[94m"
RED = "\x1b[91m"


def visible_len(text: str) -> int:
    """Return the visible character width of a string without ANSI escapes."""
    return len(ANSI_RE.sub("", text))


def _new_canvas() -> tuple[list[list[str]], list[list[str]]]:
    """Create blank 60x18 character and color-code grids."""
    chars = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]
    colors = [["" for _ in range(WIDTH)] for _ in range(HEIGHT)]
    return chars, colors


def _put_text(
    chars: list[list[str]],
    colors: list[list[str]],
    row: int,
    col: int,
    text: str,
    color: str = "",
) -> None:
    """Place text onto the canvas, clipping safely to WIDTH x HEIGHT."""
    if not (0 <= row < HEIGHT):
        return
    for i, ch in enumerate(text):
        x = col + i
        if 0 <= x < WIDTH and ch != "\n":
            chars[row][x] = ch
            colors[row][x] = color


def _put_sprite(
    chars: list[list[str]],
    colors: list[list[str]],
    top_row: int,
    left_col: int,
    lines: list[tuple[str, str]],
) -> None:
    """Draw a multi-line sprite; spaces are transparent."""
    for r_off, (line, color) in enumerate(lines):
        row = top_row + r_off
        if not (0 <= row < HEIGHT):
            continue
        for c_off, ch in enumerate(line):
            col = left_col + c_off
            if 0 <= col < WIDTH and ch != " ":
                chars[row][col] = ch
                colors[row][col] = color


def _draw_snow_and_confetti(
    chars: list[list[str]],
    colors: list[list[str]],
    tick: int,
) -> None:
    """Draw falling winter snow and festive sparkles in empty sky cells."""
    protected_boxes = [
        (7, 11, 24, 35),   # Frog
        (8, 12, 7, 16),    # Goat
        (9, 13, 43, 52),   # Pig
        (13, 16, 5, 18),   # 2nd podium
        (12, 16, 23, 36),  # 1st podium
        (14, 16, 41, 54),  # 3rd podium
    ]

    def _in_protected(r: int, c: int) -> bool:
        return any(r0 <= r <= r1 and c0 <= c <= c1 for r0, r1, c0, c1 in protected_boxes)

    snow_glyphs = ["*", ".", "+", "°"]
    snow_cols = [2, 6, 11, 16, 20, 25, 31, 37, 42, 47, 52, 57]
    for idx, col in enumerate(snow_cols):
        row = (tick + idx * 3) % (HEIGHT - 1)
        if chars[row][col] == " " and not _in_protected(row, col):
            glyph = snow_glyphs[(idx + tick // 2) % len(snow_glyphs)]
            color = CYAN if idx % 2 == 0 else WHITE
            _put_text(chars, colors, row, col, glyph, color)

    # Festive winter fireworks / confetti bursts in upper corners
    burst_colors = [GOLD, PINK, CYAN, GREEN]
    burst_glyph = "*" if tick % 2 == 0 else "+"
    left_burst = [(4, 3), (3, 5), (5, 5), (4, 7)]
    right_burst = [(4, 52), (3, 54), (5, 54), (4, 56)]
    for i, (r, c) in enumerate(left_burst + right_burst):
        if chars[r][c] == " " and not _in_protected(r, c):
            color = burst_colors[(i + tick) % len(burst_colors)]
            _put_text(chars, colors, r, c, burst_glyph, BOLD + color)


def _draw_banner(
    chars: list[list[str]],
    colors: list[list[str]],
    tick: int,
) -> None:
    """Draw the Winter Animal Games ceremony banner at the top."""
    star = "*" if tick % 2 == 0 else "+"
    top = "╔" + "═" * 41 + "╗"
    mid = f"║ {star} WINTER ANIMAL GAMES: MEDAL CEREMONY {star} ║"
    bot = "╚" + "═" * 41 + "╝"
    left = (WIDTH - len(top)) // 2  # 8
    _put_text(chars, colors, 0, left, top, BOLD + CYAN)
    _put_text(chars, colors, 1, left, mid, BOLD + GOLD)
    _put_text(chars, colors, 2, left, bot, BOLD + CYAN)


def _draw_podiums(
    chars: list[list[str]],
    colors: list[list[str]],
) -> None:
    """Draw the 3-step podium (2nd left, 1st center, 3rd right) and snowy ground."""
    # 2nd Place (Left, cols 5..18, rows 13..16)
    _put_text(chars, colors, 13, 5, "┌────────────┐", BOLD + SILVER)
    _put_text(chars, colors, 14, 5, "│ 2nd SILVER │", BOLD + SILVER)
    _put_text(chars, colors, 15, 5, "│    GOAT    │", WHITE)
    _put_text(chars, colors, 16, 5, "│   [ == ]   │", SILVER)

    # 1st Place (Center, cols 23..36, rows 12..16)
    _put_text(chars, colors, 12, 23, "┌────────────┐", BOLD + GOLD)
    _put_text(chars, colors, 13, 23, "│  1st GOLD  │", BOLD + GOLD)
    _put_text(chars, colors, 14, 23, "│   FROGGY   │", BOLD + GREEN)
    _put_text(chars, colors, 15, 23, "│  * ╔══╗ *  │", GOLD)
    _put_text(chars, colors, 16, 23, "│    ╚══╝    │", GOLD)

    # 3rd Place (Right, cols 41..54, rows 14..16)
    _put_text(chars, colors, 14, 41, "┌────────────┐", BOLD + BRONZE)
    _put_text(chars, colors, 15, 41, "│ 3rd BRONZE │", BOLD + BRONZE)
    _put_text(chars, colors, 16, 41, "│    PIG     │", PINK)

    # Snowy ground (Row 17)
    ground = "▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓"
    _put_text(chars, colors, 17, 0, ground, WHITE)
    _put_text(chars, colors, 17, 20, " * WINTER CHAMPIONS * ", BOLD + CYAN)


def _draw_animals(
    chars: list[list[str]],
    colors: list[list[str]],
    tick: int,
    once: bool,
) -> None:
    """Draw the frog, goat, and pig on their podiums with medals."""
    shimmer = "*" if (tick % 2 == 0 or once) else "o"
    blink = tick % 7 == 0 and not once

    # 1. Frog (1st place, center, standing on row 12 -> rows 7..11)
    frog_hop = -1 if (tick % 4 == 1 and not once) else 0
    eyes = "(-)_(-)" if blink else "(o)_(o)"
    arms = "\\ " if (tick % 2 == 0 or once) else " -"
    arms_r = " /" if (tick % 2 == 0 or once) else "- "
    frog_sprite = [
        (f"{arms[0]} {eyes} {arms_r[1]}", BOLD + GREEN),
        (f" {arms[1]}(  ..  ){arms_r[0]} ", GREEN),
        ("  ( \\__/ )  ", DARK_GREEN),
        (f"   -({shimmer})-    ", BOLD + GOLD),
        ("  _/\"  \"\\_  ", GREEN),
    ]
    _put_sprite(chars, colors, 7 + frog_hop, 24, frog_sprite)

    # 2. Goat (2nd place, left, standing on row 13 -> rows 8..12)
    goat_eyes = "(--)" if blink else "(oo)"
    goat_sprite = [
        ("  \\    /  ", SILVER),
        (f"  /{goat_eyes}\\  ", WHITE),
        (" =( .. )= ", WHITE),
        ("   \\vv/   ", SILVER),
        (f"  /({shimmer})\\   ", BOLD + SILVER),
    ]
    _put_sprite(chars, colors, 8, 7, goat_sprite)

    # 3. Pig (3rd place, right, standing on row 14 -> rows 9..13)
    pig_eyes = "- -" if blink else "o o"
    tail = "~" if (tick % 2 == 0 or once) else "^"
    pig_sprite = [
        (" /\\___/\\  ", PINK),
        (f"(  {pig_eyes}  ) ", PINK),
        (f"(  (oo) ){tail}", BOLD + PINK),
        (" \\_____/  ", PINK),
        (f"  /({shimmer})\\   ", BOLD + BRONZE),
    ]
    _put_sprite(chars, colors, 9, 43, pig_sprite)

    # Speech bubbles
    if once or tick % 6 in (0, 1):
        _put_text(chars, colors, 5, 25, "\"RIBBIT!\"", BOLD + GREEN)
    if once or tick % 6 in (2, 3):
        _put_text(chars, colors, 6, 9, "\"BAA!\"", BOLD + WHITE)
    if once or tick % 6 in (4, 5):
        _put_text(chars, colors, 7, 44, "\"OINK!\"", BOLD + PINK)


def render_frame(tick: int = 0, once: bool = False) -> list[str]:
    """Render one 60x18 frame as a list of ANSI-colored lines."""
    chars, colors = _new_canvas()
    _draw_banner(chars, colors, tick)
    _draw_podiums(chars, colors)
    _draw_animals(chars, colors, tick, once=once)
    _draw_snow_and_confetti(chars, colors, tick)

    lines: list[str] = []
    for r in range(HEIGHT):
        parts: list[str] = []
        active_color = ""
        for c in range(WIDTH):
            col_code = colors[r][c]
            if col_code != active_color:
                if active_color:
                    parts.append(RESET)
                if col_code:
                    parts.append(col_code)
                active_color = col_code
            parts.append(chars[r][c])
        if active_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return lines


def run_once() -> None:
    """Print one finished color frame (at most 60x18) and exit."""
    for line in render_frame(tick=0, once=True):
        sys.stdout.write(line + "\n")
    sys.stdout.flush()


def run_animation(frame_delay: float = 0.25) -> None:
    """Run the live ceremony animation until Ctrl+C."""
    tick = 0
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(tick=tick, once=False)
            sys.stdout.write("\x1b[H" + "\n".join(frame))
            sys.stdout.flush()
            tick += 1
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h" + RESET + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Winter Animal Games: A medal ceremony with a frog, a goat, and a pig."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the medal ceremony program."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
