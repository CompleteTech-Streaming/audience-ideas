#!/usr/bin/env python3
"""A rocket made of wrapping paper launching past the moon."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

# ANSI foreground colors
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

BLACK = "\x1b[30m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
CYAN = "\x1b[36m"
WHITE = "\x1b[37m"

BRIGHT_RED = "\x1b[91m"
BRIGHT_GREEN = "\x1b[92m"
BRIGHT_YELLOW = "\x1b[93m"
BRIGHT_BLUE = "\x1b[94m"
BRIGHT_MAGENTA = "\x1b[95m"
BRIGHT_CYAN = "\x1b[96m"
BRIGHT_WHITE = "\x1b[97m"

# Subtle dark night background for wrapping paper contrast
BG_RED = "\x1b[41m"
BG_GREEN = "\x1b[42m"
BG_YELLOW = "\x1b[43m"


class Star(NamedTuple):
    x: int
    y: int
    ch: str
    phase: int
    color: str


STARS: tuple[Star, ...] = (
    Star(2, 1, "✦", 0, BRIGHT_YELLOW),
    Star(19, 1, "·", 2, WHITE),
    Star(27, 2, "*", 4, BRIGHT_CYAN),
    Star(50, 1, "✦", 1, BRIGHT_YELLOW),
    Star(57, 2, "·", 3, BRIGHT_WHITE),
    Star(22, 4, "+", 5, BRIGHT_CYAN),
    Star(54, 4, "*", 2, BRIGHT_WHITE),
    Star(3, 9, "·", 1, WHITE),
    Star(14, 10, "*", 3, BRIGHT_YELLOW),
    Star(21, 8, "·", 0, BRIGHT_CYAN),
    Star(51, 8, "+", 4, BRIGHT_YELLOW),
    Star(57, 10, "✦", 2, BRIGHT_CYAN),
    Star(5, 13, "*", 0, BRIGHT_WHITE),
    Star(17, 14, "·", 2, BRIGHT_YELLOW),
    Star(52, 13, "·", 1, WHITE),
    Star(56, 15, "*", 3, BRIGHT_YELLOW),
    Star(8, 16, "✦", 5, BRIGHT_CYAN),
    Star(23, 15, "+", 1, BRIGHT_WHITE),
    Star(48, 16, "·", 4, BRIGHT_YELLOW),
)

MOON_ART: tuple[str, ...] = (
    "    _..---.._    ",
    "  .'  o   .  '.  ",
    " /  O   ░   o  \\ ",
    "|  ░  .-.  ▒   | ",
    "|    (   )  o  | ",
    " \\  o '-'  ░  /  ",
    "  '.  ▒   . .'   ",
    "    ''---''      ",
)

# Wrapping-paper rocket sprite: each row is (plain_text, colorized_segments)
# Width of rocket sprite is 17 chars; center is index 8.
ROCKET_ROWS: tuple[tuple[str, str], ...] = (
    ("       /\\        ", f"       {BRIGHT_YELLOW}/\\{RESET}        "),
    ("      /\\/\\       ", f"      {BRIGHT_RED}/{BRIGHT_YELLOW}\\/{BRIGHT_RED}\\{RESET}       "),
    ("     /★**★\\      ", f"     {BRIGHT_RED}/{BRIGHT_YELLOW}★{BRIGHT_GREEN}**{BRIGHT_YELLOW}★{BRIGHT_RED}\\{RESET}      "),
    ("    |//║\\\\|      ", f"    {BRIGHT_RED}|{BRIGHT_GREEN}//{BRIGHT_YELLOW}║{BRIGHT_GREEN}\\\\{BRIGHT_RED}|{RESET}      "),
    ("    |♦♦╬♦♦|      ", f"    {BRIGHT_RED}|{BRIGHT_YELLOW}♦♦{BRIGHT_YELLOW}╬{BRIGHT_YELLOW}♦♦{BRIGHT_RED}|{RESET}      "),
    ("   ╔╣≈≈║≈≈╠╗     ", f"   {BRIGHT_CYAN}╔{BRIGHT_RED}╣{BRIGHT_GREEN}≈≈{BRIGHT_YELLOW}║{BRIGHT_GREEN}≈≈{BRIGHT_RED}╠{BRIGHT_CYAN}╗{RESET}     "),
    ("   ║|==║==|║     ", f"   {BRIGHT_CYAN}║{BRIGHT_RED}|{BRIGHT_WHITE}=={BRIGHT_YELLOW}║{BRIGHT_WHITE}=={BRIGHT_RED}|{BRIGHT_CYAN}║{RESET}     "),
    ("  /|\\**║**/|\\    ", f"  {BRIGHT_GREEN}/|{BRIGHT_RED}\\{BRIGHT_GREEN}**{BRIGHT_YELLOW}║{BRIGHT_GREEN}**{BRIGHT_RED}/{BRIGHT_GREEN}|\\{RESET}    "),
    (" /_|_\\/\\/\\_|_\\   ", f" {BRIGHT_GREEN}/_|_{BRIGHT_RED}\\/\\/\\{BRIGHT_GREEN}_|_\\{RESET}   "),
    ("   '──════──'    ", f"   {BRIGHT_YELLOW}'──════──'{RESET}    "),
)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return the printable character width of a string."""
    return len(strip_ansi(text))


def make_canvas(width: int = WIDTH, height: int = HEIGHT) -> list[list[tuple[str, str]]]:
    """Create a blank canvas of (char, ansi_prefix) cells."""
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
    """Place plain text on the canvas, skipping spaces."""
    for dx, ch in enumerate(text):
        if ch != " ":
            put_char(canvas, x + dx, y, ch, color)


def draw_stars(canvas: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw twinkling stars across the night sky."""
    for star in STARS:
        tick = (frame + star.phase) % 12
        if tick == 0:
            ch = "·"
            col = DIM + star.color
        elif tick in (5, 6):
            ch = "✦" if star.ch in ("*", "✦") else "+"
            col = BOLD + star.color
        else:
            ch = star.ch
            col = star.color
        put_char(canvas, star.x, star.y, ch, col)


def draw_moon(canvas: list[list[tuple[str, str]]], moon_x: int, moon_y: int) -> None:
    """Draw a cratered moon in warm yellow."""
    for dy, row in enumerate(MOON_ART):
        for dx, ch in enumerate(row):
            if ch == " ":
                continue
            if ch in ("o", "O", "░", "▒", "(", ")", "-", "."):
                col = YELLOW if ch in ("░", "▒", "o", "O") else BRIGHT_YELLOW
            else:
                col = BOLD + BRIGHT_YELLOW
            put_char(canvas, moon_x + dx, moon_y + dy, ch, col)


def draw_rocket(
    canvas: list[list[tuple[str, str]]],
    rx: int,
    ry: int,
    frame: int,
) -> None:
    """Draw the wrapping-paper rocket with bow, tape seam, and festive stripes."""
    # Rocket body styled with wrapping paper patterns:
    # - Gold ribbon & bow at top
    # - Diagonal red/green candy-cane & star wrapping paper
    # - Translucent tape strips holding the paper seams
    # - Folded paper fins
    # Note: let's render cell-by-cell so it clips cleanly at screen edges.
    sprite: tuple[tuple[str, tuple[tuple[int, int, str], ...]], ...] = (
        # (plain, ((start, end, color), ...))
        ("       /\\        ", ((7, 9, BOLD + BRIGHT_YELLOW),)),
        ("      /\\/\\       ", ((6, 7, BRIGHT_RED), (7, 9, BOLD + BRIGHT_YELLOW), (9, 10, BRIGHT_RED))),
        ("     /★**★\\      ", ((5, 6, BRIGHT_RED), (6, 7, BOLD + BRIGHT_YELLOW), (7, 9, BRIGHT_GREEN), (9, 10, BOLD + BRIGHT_YELLOW), (10, 11, BRIGHT_RED))),
        ("    |//║\\\\|      ", ((4, 5, BRIGHT_RED), (5, 7, BRIGHT_GREEN), (7, 8, BOLD + BRIGHT_YELLOW), (8, 10, BRIGHT_GREEN), (10, 11, BRIGHT_RED))),
        ("   >♦♦╬♦♦<       ", ((3, 4, BOLD + BRIGHT_YELLOW), (4, 6, BRIGHT_RED), (6, 8, BOLD + BRIGHT_YELLOW), (8, 10, BRIGHT_RED), (10, 11, BOLD + BRIGHT_YELLOW))),
        ("   [=≈≈║≈≈=]     ", ((3, 5, BRIGHT_CYAN), (5, 7, BRIGHT_RED), (7, 8, BOLD + BRIGHT_YELLOW), (8, 10, BRIGHT_RED), (10, 12, BRIGHT_CYAN))),
        ("   |///║\\\\\\|─[★] ", ((3, 4, BRIGHT_GREEN), (4, 7, BRIGHT_RED), (7, 8, BOLD + BRIGHT_YELLOW), (8, 11, BRIGHT_RED), (11, 12, BRIGHT_GREEN), (12, 13, BRIGHT_YELLOW), (13, 16, BOLD + BRIGHT_WHITE))),
        ("  /|\\**║**/|\\    ", ((2, 4, BRIGHT_GREEN), (4, 5, BRIGHT_RED), (5, 7, BRIGHT_GREEN), (7, 8, BOLD + BRIGHT_YELLOW), (8, 10, BRIGHT_GREEN), (10, 11, BRIGHT_RED), (11, 13, BRIGHT_GREEN))),
        (" /_|_\\/\\/\\_|_\\   ", ((1, 5, BRIGHT_GREEN), (5, 10, BRIGHT_RED), (10, 14, BRIGHT_GREEN))),
        ("   '──════──'    ", ((3, 13, BRIGHT_YELLOW),)),
    )

    for dy, (row_text, spans) in enumerate(sprite):
        for dx, ch in enumerate(row_text):
            if ch == " ":
                continue
            col = BRIGHT_WHITE
            for start, end, span_col in spans:
                if start <= dx < end:
                    col = span_col
                    break
            put_char(canvas, rx + dx, ry + dy, ch, col)

    # Ribbon bow tails fluttering on the sides of the gift-wrapped waist
    bow_ch = "~" if (frame // 2) % 2 == 0 else "≈"
    put_char(canvas, rx + 11, ry + 4, bow_ch, BRIGHT_YELLOW)
    put_char(canvas, rx + 2, ry + 4, bow_ch, BRIGHT_YELLOW)


def draw_exhaust(
    canvas: list[list[tuple[str, str]]],
    rx: int,
    ry: int,
    frame: int,
) -> None:
    """Draw rocket exhaust flames plus festive confetti and curling ribbons."""
    base_y = ry + 10
    center_x = rx + 7
    flicker = frame % 3

    flame_rows = (
        ("  ▲▓█▓▲  ", (BRIGHT_YELLOW, BOLD + BRIGHT_YELLOW, BRIGHT_RED)),
        ("  ▼▒▓▒▼  ", (BRIGHT_RED, BRIGHT_YELLOW, BRIGHT_RED)),
        ("   ░▒░   ", (BRIGHT_RED, BRIGHT_YELLOW, BRIGHT_RED)),
    )
    for dy, (pattern, _) in enumerate(flame_rows):
        for dx, ch in enumerate(pattern):
            if ch == " ":
                continue
            px = center_x - 4 + dx
            py = base_y + dy
            if dy == 0:
                col = BOLD + BRIGHT_YELLOW if flicker != 2 else BRIGHT_RED
            elif dy == 1:
                col = BRIGHT_RED if flicker == 0 else BRIGHT_YELLOW
            else:
                col = DIM + BRIGHT_RED if flicker == 1 else YELLOW
            put_char(canvas, px, py, ch, col)

    # Festive confetti & curling wrapping-ribbon sparks trailing behind
    confetti = (
        (-4, 1, "*", BRIGHT_GREEN),
        (5, 1, "✦", BRIGHT_CYAN),
        (-3, 2, "~", BRIGHT_YELLOW),
        (4, 2, "≈", BRIGHT_MAGENTA),
        (-5, 3, "·", BRIGHT_RED),
        (6, 3, "*", BRIGHT_GREEN),
        (-1, 3, "✦", BRIGHT_YELLOW),
        (2, 4, "~", BRIGHT_CYAN),
        (-3, 4, "♦", BRIGHT_RED),
        (0, 5, "·", BRIGHT_WHITE),
    )
    for dx, dy, ch, col in confetti:
        wobble = ((frame + dy) % 3) - 1
        put_char(canvas, center_x + dx + wobble, base_y + dy, ch, col)


def render_frame(frame: int, width: int = WIDTH, height: int = HEIGHT) -> list[str]:
    """Render a single animation frame as a list of ANSI-colored lines."""
    canvas = make_canvas(width, height)

    # 64-frame seamless launch cycle
    cycle = frame % 64

    # Moon drifts gently downward as the rocket climbs past it
    moon_y = 2 + (cycle // 16)
    if moon_y > 5:
        moon_y = 5 - (moon_y - 5)
    moon_x = 3

    # Rocket rises from bottom-right/center past the moon
    # At cycle == 28 (our hero --once frame), rocket is at ry = 1, soaring past the moon
    # with its full flame, curling ribbon, and confetti plume visible below.
    if cycle < 48:
        ry = 15 - (cycle * 24) // 48
    else:
        # Smooth wrap-in from bottom
        ry = 18 - ((cycle - 48) * 3) // 16

    rx = 31 + ((frame // 6) % 2)  # subtle horizontal shimmer

    draw_stars(canvas, frame)
    draw_moon(canvas, moon_x, moon_y)
    draw_exhaust(canvas, rx, ry, frame)
    draw_rocket(canvas, rx, ry, frame)

    # Subtle bottom-left festive label on the horizon edge
    label = "✦ WRAPPING PAPER EXPRESS ✦"
    put_text(canvas, 2, height - 1, label, DIM + BRIGHT_CYAN)

    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        current_color = ""
        for ch, col in row:
            if col != current_color:
                if current_color:
                    parts.append(RESET)
                if col:
                    parts.append(col)
                current_color = col
            parts.append(ch)
        if current_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return lines


def render_once(width: int = WIDTH, height: int = HEIGHT) -> str:
    """Return the finished --once picture as a single string."""
    # Frame 28 places the rocket soaring past the moon with full flame & confetti plume.
    return "\n".join(render_frame(28, width=width, height=height))


def run_animation(fps: float = 12.0) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    delay = 1.0 / fps
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    previous_handler = signal.signal(signal.SIGINT, handle_sigint)
    try:
        sys.stdout.write("\x1b[2J\x1b[?25l")
        sys.stdout.flush()
        frame = 0
        while not stop:
            output = "\x1b[H" + "\n".join(render_frame(frame))
            sys.stdout.write(output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A rocket made of wrapping paper launching past the moon."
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
        print(render_once())
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
