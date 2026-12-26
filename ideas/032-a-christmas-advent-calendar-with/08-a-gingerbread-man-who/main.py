#!/usr/bin/env python3
"""Advent Door 08: A gingerbread man who runs across the screen."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from typing import Iterable

WIDTH = 60
HEIGHT = 18
FPS = 12

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
HOME_CURSOR = "\033[H"

# ANSI 256-colour palette
C_SKY = "\033[38;5;67m"
C_STAR = "\033[38;5;228m"
C_SNOW = "\033[38;5;255m"
C_SNOW_DIM = "\033[38;5;153m"
C_WOOD = "\033[38;5;137m"
C_GOLD = "\033[38;5;220m"
C_WARM_GLOW = "\033[38;5;222m"
C_PINE = "\033[38;5;34m"
C_PINE_DARK = "\033[38;5;28m"
C_TRUNK = "\033[38;5;94m"
C_RED = "\033[38;5;196m"
C_WHITE = "\033[97m"
C_GINGER = "\033[38;5;173m"
C_GINGER_EDGE = "\033[38;5;130m"
C_ICING = "\033[97m"
C_BUTTON_R = "\033[38;5;196m"
C_BUTTON_G = "\033[38;5;46m"
C_CHEEK = "\033[38;5;210m"
C_GROUND = "\033[38;5;195m"
C_BANNER = "\033[38;5;223m"
C_CRUMB = "\033[38;5;180m"

# 4-frame running gingerbread man sprite (7 rows x 11 cols).
# Legend for colour map:
#   G = gingerbread body, E = darker crust, I = white icing,
#   R = red gumdrop, V = green gumdrop, C = rosy cheek, ' ' = transparent
SPRITE_FRAMES: list[tuple[list[str], list[str]]] = [
    # Frame 0: right leg forward, left leg back, arms wide
    (
        [
            "   ,---.   ",
            "  ( o.o )  ",
            " ~-( ~ )-~ ",
            "   | o |   ",
            "   | o |   ",
            "   /   \\   ",
            "  d     b  ",
        ],
        [
            "   EEEEE   ",
            "  E IGI E  ",
            " IIEIIIEII ",
            "   E R E   ",
            "   E V E   ",
            "   G   G   ",
            "  I     I  ",
        ],
    ),
    # Frame 1: passing stride, arms tucked
    (
        [
            "   ,---.   ",
            "  ( ^.^ )  ",
            "  -( ~ )-  ",
            "   | o |   ",
            "   | o |   ",
            "    | |    ",
            "   d   b   ",
        ],
        [
            "   EEEEE   ",
            "  E IGI E  ",
            "  IEIIIEI  ",
            "   E R E   ",
            "   E V E   ",
            "    G G    ",
            "   I   I   ",
        ],
    ),
    # Frame 2: left leg forward, right leg back, bounce up
    (
        [
            "   ,---.   ",
            "  ( o.o )  ",
            " /-( ~ )-\\ ",
            "   | o |   ",
            "   | o |   ",
            "  /     \\  ",
            " d       b ",
        ],
        [
            "   EEEEE   ",
            "  E IGI E  ",
            " IIEIIIEII ",
            "   E R E   ",
            "   E V E   ",
            "  G     G  ",
            " I       I ",
        ],
    ),
    # Frame 3: mid-air dash
    (
        [
            "   ,---.   ",
            "  ( >.< )  ",
            "  ~( ~ )~  ",
            "   | o |   ",
            "   | o |   ",
            "   /   /   ",
            "  d   b    ",
        ],
        [
            "   EEEEE   ",
            "  E IGI E  ",
            "  IEIIIEI  ",
            "   E R E   ",
            "   E V E   ",
            "   G   G   ",
            "  I   I    ",
        ],
    ),
]

COLOUR_MAP = {
    "G": C_GINGER,
    "E": C_GINGER_EDGE,
    "I": C_ICING,
    "R": C_BUTTON_R,
    "V": C_BUTTON_G,
    "C": C_CHEEK,
}

# Deterministic snowflake positions: (col, start_row, speed, glyph, colour)
SNOWFLAKES = [
    (4, 0, 1, "*", C_SNOW),
    (12, 2, 1, "·", C_SNOW_DIM),
    (19, 1, 2, "+", C_SNOW),
    (27, 0, 1, "·", C_SNOW_DIM),
    (34, 3, 1, "*", C_SNOW),
    (41, 1, 2, "·", C_SNOW_DIM),
    (49, 0, 1, "+", C_SNOW),
    (56, 2, 1, "*", C_SNOW),
    (8, 5, 1, "·", C_SNOW_DIM),
    (23, 6, 2, "*", C_SNOW),
    (38, 4, 1, "·", C_SNOW_DIM),
    (52, 5, 1, "·", C_SNOW_DIM),
]


class Canvas:
    """Fixed-size 60x18 character + colour grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colours: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, colour: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colours[y][x] = colour

    def draw_text(self, x: int, y: int, text: str, colour: str = "") -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, colour)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            last_colour = ""
            for x in range(self.width):
                c = self.colours[y][x]
                ch = self.chars[y][x]
                if c != last_colour:
                    parts.append(c if c else RESET)
                    last_colour = c
                parts.append(ch)
            if last_colour:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _draw_advent_door(canvas: Canvas) -> None:
    """Draw open Advent Door 08 on the left side."""
    # Frame: cols 1..8, rows 7..14
    canvas.draw_text(1, 7, "╭──────╮", C_WOOD)
    for row in range(8, 15):
        canvas.put(1, row, "│", C_WOOD)
        canvas.draw_text(2, row, "░░░░░░", C_WARM_GLOW)
        canvas.put(8, row, "│", C_WOOD)
    # Ajar door panel swung to the left/front
    canvas.draw_text(0, 8, "┌──┐", C_GOLD)
    canvas.draw_text(0, 9, "│08│", C_GOLD)
    canvas.draw_text(0, 10, "│ °│", C_GOLD)
    canvas.draw_text(0, 11, "└──┘", C_GOLD)


def _draw_pine_and_candy_cane(canvas: Canvas) -> None:
    """Draw a snow-dusted pine tree and candy cane on the right."""
    # Pine tree around cols 45..53, rows 7..14
    canvas.draw_text(49, 7, "*", C_GOLD)
    canvas.draw_text(48, 8, "/^\\", C_SNOW)
    canvas.draw_text(47, 9, "/~~~\\", C_PINE)
    canvas.draw_text(46, 10, "/~*~~~\\", C_PINE_DARK)
    canvas.draw_text(45, 11, "/~~~~*~~\\", C_PINE)
    canvas.draw_text(45, 12, "/~~*~~~~\\", C_PINE_DARK)
    canvas.draw_text(48, 13, "|||", C_TRUNK)
    canvas.draw_text(48, 14, "|||", C_TRUNK)

    # Candy cane at cols 56..58, rows 10..14
    canvas.draw_text(56, 10, "╭─╮", C_RED)
    canvas.put(56, 11, "│", C_WHITE)
    canvas.put(58, 11, "│", C_RED)
    canvas.draw_text(56, 12, "│", C_RED)
    canvas.draw_text(56, 13, "│", C_WHITE)
    canvas.draw_text(56, 14, "│", C_RED)


def _draw_sky_and_ground(canvas: Canvas, tick: int) -> None:
    """Draw stars, falling snow, snowy ground, and footer."""
    # Twinkling stars in top rows
    stars = [(7, 1), (16, 2), (29, 1), (44, 2), (54, 1)]
    for idx, (sx, sy) in enumerate(stars):
        glyph = "✦" if (tick + idx) % 6 < 3 else "·"
        canvas.put(sx, sy, glyph, C_STAR)

    # Crescent moon
    canvas.put(36, 1, "☽", C_GOLD)

    # Falling snowflakes (stay above ground row 15)
    for col, start_row, speed, glyph, colour in SNOWFLAKES:
        y = (start_row + (tick * speed) // 3) % 14
        x = (col + ((tick // 4) % 2)) % WIDTH
        if canvas.chars[y][x] == " ":
            canvas.put(x, y, glyph, colour)

    # Snowy ground (rows 15-16)
    drift = "~^~~^~~~^~~^~~~^~~^~~~^~~^~~~^~~^~~~^~~^~~~^~~^~~~^~~^~~~^~"
    canvas.draw_text(0, 15, drift[:WIDTH], C_GROUND)
    canvas.draw_text(0, 16, "░" * WIDTH, C_SNOW_DIM)

    # Footer caption on row 17
    footer = "  [08] Advent Calendar · Run, run, as fast as you can!    "
    canvas.draw_text(0, 17, footer[:WIDTH], C_BANNER)


def _draw_crumbs(canvas: Canvas, ginger_x: int, tick: int) -> None:
    """Draw motion lines and a trail of frosting puffs behind the runner."""
    motion = [(-1, 9, "="), (-2, 10, "~"), (-1, 11, "-")]
    for dx, row, ch in motion:
        mx = ginger_x + dx
        if 9 <= mx < WIDTH - 1:
            canvas.put(mx, row, ch, C_ICING)

    trail_offsets = [(-3, 13, "~"), (-5, 14, "·"), (-7, 13, "°"), (-10, 14, ".")]
    for dx, row, ch in trail_offsets:
        cx = ginger_x + dx
        if 9 <= cx < WIDTH - 1:
            if (tick + dx) % 3 != 0:
                canvas.put(cx, row, ch, C_CRUMB)


def _draw_gingerbread_man(canvas: Canvas, x: int, y: int, frame_idx: int) -> None:
    """Draw the running gingerbread man sprite at (x, y)."""
    glyphs, colours = SPRITE_FRAMES[frame_idx % len(SPRITE_FRAMES)]
    for row_off, (g_row, c_row) in enumerate(zip(glyphs, colours)):
        for col_off, (ch, col_code) in enumerate(zip(g_row, c_row)):
            if ch != " ":
                canvas.put(x + col_off, y + row_off, ch, COLOUR_MAP.get(col_code, C_GINGER))


def build_frame(tick: int = 0, once: bool = False) -> str:
    """Build one 60x18 ANSI-coloured frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_ground(canvas, tick)
    _draw_advent_door(canvas)
    _draw_pine_and_candy_cane(canvas)

    if once:
        ginger_x = 24
        frame_idx = 0
        bounce_y = 8
    else:
        # Run from x=6 (emerging from door 08) across to x=58, then loop
        span = WIDTH + 12
        ginger_x = ((tick * 2) % span) - 2
        frame_idx = tick % len(SPRITE_FRAMES)
        bounce_y = 8 if frame_idx in (0, 2) else 7

    _draw_crumbs(canvas, ginger_x, tick)
    _draw_gingerbread_man(canvas, ginger_x, bounce_y, frame_idx)
    return canvas.render()


def run_animation(max_frames: int | None = None, delay: float = 1.0 / FPS) -> int:
    """Run the terminal animation until Ctrl+C (or max_frames)."""
    stop = False

    def _handle_sigint(signum: int, frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    tick = 0
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while not stop:
            sys.stdout.write(HOME_CURSOR + build_frame(tick=tick, once=False))
            sys.stdout.flush()
            tick += 1
            if max_frames is not None and tick >= max_frames:
                break
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Advent Door 08: A gingerbread man who runs across the screen."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(build_frame(tick=4, once=True) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
