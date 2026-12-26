#!/usr/bin/env python3
"""A rabbit knitting the longest scarf in the world."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
INNER_W = WIDTH - 2
INNER_H = HEIGHT - 2

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# Standard 16-color + bright ANSI foreground codes for broad terminal support.
COLORS = {
    "reset": RESET,
    "white": "\x1b[97m",
    "silver": "\x1b[37m",
    "dim": "\x1b[90m",
    "cyan": "\x1b[96m",
    "blue": "\x1b[36m",
    "red": "\x1b[91m",
    "green": "\x1b[92m",
    "yellow": "\x1b[93m",
    "magenta": "\x1b[95m",
    "brown": "\x1b[33m",
}

STRIPE_PALETTE = ("red", "green", "yellow", "cyan", "white")
SNOWFLAKES = (
    (3, 2, "*"),
    (11, 1, "."),
    (19, 3, "+"),
    (27, 1, "*"),
    (35, 2, "."),
    (43, 1, "*"),
    (51, 3, "+"),
    (56, 2, "."),
    (8, 4, "."),
    (23, 4, "*"),
    (39, 4, "."),
    (48, 4, "*"),
)
STARS = (
    (5, 1),
    (15, 2),
    (29, 1),
    (37, 2),
    (46, 1),
    (54, 2),
)


class Canvas:
    """Fixed-size 60x18 character and ANSI-color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" " for _ in range(width)] for _ in range(height)]
        self.colors = [["reset" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "reset") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "reset") -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_color: str | None = None
            for x in range(self.width):
                col = self.colors[y][x]
                if col != current_color:
                    parts.append(COLORS.get(col, RESET))
                    current_color = col
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def scarf_length_meters(frame: int) -> float:
    """Return the ever-growing scarf length in meters."""
    return 4280.4 + frame * 0.3


def draw_frame_border(canvas: Canvas, frame: int) -> None:
    """Draw the outer 60x18 rounded frame with title and live meter counter."""
    for x in range(1, WIDTH - 1):
        canvas.put(x, 0, "─", "cyan")
        canvas.put(x, HEIGHT - 1, "─", "cyan")
    for y in range(1, HEIGHT - 1):
        canvas.put(0, y, "│", "cyan")
        canvas.put(WIDTH - 1, y, "│", "cyan")

    canvas.put(0, 0, "╭", "cyan")
    canvas.put(WIDTH - 1, 0, "╮", "cyan")
    canvas.put(0, HEIGHT - 1, "╰", "cyan")
    canvas.put(WIDTH - 1, HEIGHT - 1, "╯", "cyan")

    title = " * Rabbit Knitting the Longest Scarf * "
    canvas.text(2, 0, title, "yellow")

    meters = f" {scarf_length_meters(frame):,.1f} m "
    canvas.text(WIDTH - 2 - len(meters), 0, meters, "green")

    footer = " World Record in Progress  |  Ctrl+C to stop "
    canvas.text((WIDTH - len(footer)) // 2, HEIGHT - 1, footer, "silver")


def draw_sky_and_hills(canvas: Canvas, frame: int) -> None:
    """Draw twinkling stars, crescent moon, distant hills, and falling snow."""
    # Twinkling stars
    for idx, (sx, sy) in enumerate(STARS):
        ch = "✦" if (frame + idx) % 6 < 3 else "·"
        col = "yellow" if (frame + idx) % 4 == 0 else "silver"
        canvas.put(sx, sy, ch, col)

    # Distant snowy hills on the right half
    hill_profile = [
        (29, 6, "/"),
        (30, 5, "/"),
        (31, 5, "‾"),
        (32, 5, "‾"),
        (33, 5, "\\"),
        (34, 6, "\\"),
        (43, 6, "/"),
        (44, 5, "/"),
        (45, 4, "/"),
        (46, 4, "‾"),
        (47, 4, "‾"),
        (48, 4, "\\"),
        (49, 5, "\\"),
        (50, 6, "\\"),
    ]
    for hx, hy, hch in hill_profile:
        canvas.put(hx, hy, hch, "blue")

    # Distant scarf looping across the horizon hills
    for hx in range(25, WIDTH - 1):
        hy = 5 if (30 <= hx <= 33 or 44 <= hx <= 49) else 6
        stripe_idx = ((hx - frame) // 2) % len(STRIPE_PALETTE)
        canvas.put(hx, hy, "≈", STRIPE_PALETTE[stripe_idx])

    # Falling snow (drawn before moon so moon stays crisp)
    for idx, (bx, by, ch) in enumerate(SNOWFLAKES):
        y = 1 + ((by + (frame + idx) // 2) % 6)
        sway = int(round(math.sin((frame + idx * 3) * 0.35)))
        x = 1 + ((bx + sway) % (INNER_W - 1))
        if canvas.chars[y][x] == " ":
            canvas.put(x, y, ch, "white" if ch == "*" else "silver")

    # Crescent moon
    canvas.text(53, 2, ",-.", "yellow")
    canvas.text(53, 3, "`-'", "yellow")


def draw_ground_and_tree(canvas: Canvas, frame: int) -> None:
    """Draw snowy ground and a small festive pine tree on the far right."""
    for x in range(1, WIDTH - 1):
        canvas.put(x, 15, "▁", "silver")
        canvas.put(x, 16, "░" if (x + frame // 4) % 3 == 0 else " ", "white")

    # Small pine tree on the right
    tree_x = 53
    canvas.put(tree_x + 2, 8, "*", "yellow" if frame % 2 == 0 else "white")
    canvas.text(tree_x + 1, 9, "/^\\", "green")
    canvas.text(tree_x, 10, "/o *\\", "green")
    canvas.put(tree_x + 1, 10, "o", "red")
    canvas.put(tree_x + 3, 10, "*", "yellow")
    canvas.text(tree_x - 1, 11, "/ * o \\", "green")
    canvas.put(tree_x + 1, 11, "*", "cyan")
    canvas.put(tree_x + 3, 11, "o", "red")
    canvas.text(tree_x + 1, 12, "| |", "brown")
    canvas.text(tree_x + 1, 13, "| |", "brown")
    canvas.text(tree_x + 1, 14, "| |", "brown")


def draw_signpost(canvas: Canvas) -> None:
    """Draw a wooden milestone signpost behind/above the scarf."""
    canvas.text(39, 7, "┌─────────┐", "brown")
    canvas.text(39, 8, "│ WORLD   │", "brown")
    canvas.text(41, 8, "WORLD", "yellow")
    canvas.text(39, 9, "│ RECORD! │", "brown")
    canvas.text(41, 9, "RECORD!", "yellow")
    canvas.text(39, 10, "└────┬────┘", "brown")
    for py in range(11, 15):
        canvas.put(44, py, "│", "brown")


def draw_yarn_basket(canvas: Canvas, frame: int) -> None:
    """Draw a yarn ball and thread feeding the knitting needles."""
    # Cozy yarn ball on the left
    canvas.text(2, 12, "╭───╮", "magenta")
    spin = "≈~≈" if (frame // 2) % 2 == 0 else "~≈~"
    canvas.text(2, 13, f"({spin})", "magenta")
    canvas.text(2, 14, "╰───╯", "magenta")

    # Unspooling yarn thread across to the needles
    thread = [(7, 13, "~"), (8, 13, "~"), (18, 12, "~"), (19, 12, "~")]
    for tx, ty, tch in thread:
        canvas.put(tx, ty, tch, "magenta")


def draw_rabbit_and_needles(canvas: Canvas, frame: int) -> None:
    """Draw the knitting rabbit with animated ears, eyes, and needles."""
    ear_shift = 1 if frame % 8 == 7 else 0
    blinking = frame % 16 == 15

    # Ears
    if ear_shift:
        canvas.text(10, 7, "(\\ /)", "white")
        canvas.text(10, 8, "( \\ \\", "white")
    else:
        canvas.text(10, 7, "(\\ (\\", "white")
        canvas.text(10, 8, "( \\ \\", "white")

    # Head & face
    eyes = "-.-" if blinking else "^.^"
    canvas.text(10, 9, f"( {eyes})", "white")
    canvas.put(13, 9, ".", "red")  # cute pink/red nose

    # Body & paws
    canvas.text(9, 10, "/(  w )\\", "white")
    canvas.text(8, 11, "( \\═══/ )", "white")
    canvas.text(10, 11, "\\═══/", "red")
    canvas.text(9, 12, "\\     /", "white")
    canvas.text(9, 13, "/     \\", "white")
    canvas.text(8, 14, "(___)(___)", "white")

    # Animated knitting needles + click/clack sparkle
    click_phase = (frame // 2) % 2
    if click_phase == 0:
        canvas.text(18, 9, "*click*", "yellow")
        canvas.text(19, 10, "╱╲", "silver")
        canvas.text(18, 11, "╱  ╲", "silver")
        canvas.put(22, 10, "✦", "yellow")
    else:
        canvas.text(18, 9, "*clack*", "cyan")
        canvas.text(19, 10, "╲╱", "silver")
        canvas.text(18, 11, "╱  ╲", "silver")
        canvas.put(22, 10, "•", "cyan")


def draw_scarf(canvas: Canvas, frame: int) -> None:
    """Draw the endless colorful striped scarf flowing from the needles."""
    for x in range(21, WIDTH - 1):
        wave = round(math.sin((x - 21) * 0.25) * 0.8)
        y = max(12, min(13, 12 + wave))

        stripe_idx = ((x - frame) // 3) % len(STRIPE_PALETTE)
        color = STRIPE_PALETTE[stripe_idx]

        stitch_top = "▓" if (x + frame) % 2 == 0 else "▒"
        stitch_bot = "▒" if (x + frame) % 2 == 0 else "▓"

        canvas.put(x, y, stitch_top, color)
        canvas.put(x, y + 1, stitch_bot, color)

    # Fringe trailing off the right edge of the frame to suggest infinite length
    canvas.put(WIDTH - 2, 12, "═", "red")
    canvas.put(WIDTH - 2, 13, "═", "green")


def render_scene(frame: int = 0) -> str:
    """Render a complete 60x18 frame as an ANSI-colored string."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_hills(canvas, frame)
    draw_signpost(canvas)
    draw_ground_and_tree(canvas, frame)
    draw_yarn_basket(canvas, frame)
    draw_scarf(canvas, frame)
    draw_rabbit_and_needles(canvas, frame)
    draw_frame_border(canvas, frame)
    return canvas.render()


def run_animation(fps: float = 6.0) -> int:
    """Run the endless terminal animation until interrupted with Ctrl+C."""
    interval = 1.0 / fps
    frame = 0

    def _handle_sigint(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    previous_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        while True:
            sys.stdout.write(HOME + render_scene(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(SHOW_CURSOR + RESET + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A rabbit knitting the longest scarf in the world."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_scene(frame=24) + "\n")
        sys.stdout.flush()
        return 0

    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
