#!/usr/bin/env python3
"""Terminal animation of a husky pulling a sled past pine trees."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from typing import List, Sequence, Tuple

WIDTH = 60
HEIGHT = 18
FPS = 12

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_HOME = "\033[H\033[2J"
HOME = "\033[H"

# ANSI foreground colors
FG_BLUE = "\033[34m"
FG_CYAN = "\033[36m"
FG_B_CYAN = "\033[96m"
FG_GREEN = "\033[32m"
FG_B_GREEN = "\033[92m"
FG_YELLOW = "\033[33m"
FG_B_YELLOW = "\033[93m"
FG_RED = "\033[31m"
FG_B_RED = "\033[91m"
FG_MAGENTA = "\033[95m"
FG_WHITE = "\033[37m"
FG_B_WHITE = "\033[97m"
FG_DIM_WHITE = "\033[2;37m"


class Canvas:
    """Fixed-size 2D character and color grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: List[List[str]] = [[" "] * width for _ in range(height)]
        self.colors: List[List[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch != " ":
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def put_text(
        self,
        x: int,
        y: int,
        text: str,
        color: str = "",
        transparent: str = " ",
    ) -> None:
        """Draw a string horizontally starting at (x, y)."""
        if not (0 <= y < self.height):
            return
        for i, ch in enumerate(text):
            if ch != transparent:
                self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the canvas into ANSI-colored lines."""
        lines: List[str] = []
        for y in range(self.height):
            row_parts: List[str] = []
            current_color = ""
            for x in range(self.width):
                color = self.colors[y][x]
                ch = self.chars[y][x]
                if color != current_color:
                    if current_color:
                        row_parts.append(RESET)
                    if color:
                        row_parts.append(color)
                    current_color = color
                row_parts.append(ch)
            if current_color:
                row_parts.append(RESET)
            lines.append("".join(row_parts))
        return "\n".join(lines)


PINE_TALL: Sequence[str] = (
    "   ^   ",
    "  /*\\  ",
    " /___\\ ",
    "  /*\\  ",
    " / * \\ ",
    "/_____\\",
    "  |||  ",
)

PINE_MEDIUM: Sequence[str] = (
    "  ^  ",
    " /*\\ ",
    "/___\\",
    "/ * \\",
    " ||| ",
)

PINE_SMALL: Sequence[str] = (
    "  ^  ",
    " /.\\ ",
    "/___\\",
    "  |  ",
)

TREE_SPECS: Sequence[Tuple[int, Sequence[str], str]] = (
    (3, PINE_MEDIUM, FG_GREEN),
    (12, PINE_TALL, FG_B_GREEN),
    (22, PINE_SMALL, FG_GREEN),
    (31, PINE_TALL, FG_GREEN),
    (41, PINE_MEDIUM, FG_B_GREEN),
    (52, PINE_TALL, FG_GREEN),
    (63, PINE_SMALL, FG_B_GREEN),
    (73, PINE_MEDIUM, FG_GREEN),
)

TREE_WRAP = 82

STARS: Sequence[Tuple[int, int, str]] = (
    (4, 0, "*"),
    (13, 1, "."),
    (21, 0, "+"),
    (30, 1, "."),
    (38, 0, "*"),
    (46, 1, "."),
    (57, 0, "+"),
)

SNOWFLAKES: Sequence[Tuple[int, int, int, str]] = (
    (2, 1, 1, "*"),
    (9, 4, 2, "."),
    (16, 2, 1, "*"),
    (24, 6, 2, "·"),
    (31, 3, 1, "."),
    (39, 5, 2, "*"),
    (45, 1, 1, "·"),
    (51, 4, 2, "."),
    (58, 2, 1, "*"),
    (7, 8, 2, "·"),
    (27, 8, 1, "."),
    (48, 7, 2, "*"),
)

HUSKY_FRAMES: Sequence[Sequence[str]] = (
    # Frame 0: extended stride
    (
        "  ,_         /\\_  ",
        "  ) \\_______/ o \\_",
        "  \\   _____  | __>",
        "   | /     \\ |/   ",
        "  /_/       \\/\\_  ",
    ),
    # Frame 1: mid-gather
    (
        "   _         /\\_  ",
        "  ( \\_______/ o \\_",
        "  \\   _____  | __>",
        "   \\ |     | /    ",
        "    \\/     \\/     ",
    ),
    # Frame 2: push-off
    (
        "  ,_         /\\_  ",
        "  ) \\_______/ o \\_",
        "  \\   _____  | __>",
        "   / |     \\ \\    ",
        "  /_\\       \\_\\   ",
    ),
    # Frame 3: float/glide
    (
        "   _         /\\_  ",
        "  ( \\_______/ o \\_",
        "  \\   _____  | __>",
        "   \\ \\     / /    ",
        "    \\_\\   /_/     ",
    ),
)

SLED_ART: Sequence[str] = (
    "  |\\   [##] (*)   ",
    "  | \\__[__]_/\\    ",
    "  |  \\________\\   ",
    "  \\___\\________\\__",
    "  ════╧════════╧═╯",
)


def _draw_sky(canvas: Canvas, frame: int) -> None:
    """Draw twinkling stars, crescent moon, and distant snowy hills."""
    for idx, (x, y, ch) in enumerate(STARS):
        twinkle = (frame + idx * 3) % 10
        color = FG_B_YELLOW if twinkle < 3 else FG_B_WHITE if twinkle < 7 else FG_DIM_WHITE
        canvas.put(x, y, ch, color)

    # Crescent moon
    canvas.put_text(51, 0, " _.", FG_B_YELLOW)
    canvas.put_text(51, 1, "(_/", FG_B_YELLOW)

    # Distant rolling mountain ridge scrolling slowly
    ridge_pattern = "  /\\    /^^\\      /\\      /\\_/\\     "
    offset = (frame // 3) % len(ridge_pattern)
    for x in range(WIDTH):
        ch = ridge_pattern[(x + offset) % len(ridge_pattern)]
        if ch != " ":
            color = FG_B_WHITE if ch == "^" else FG_BLUE
            canvas.put(x, 2, ch, color)


def _draw_pine_trees(canvas: Canvas, frame: int) -> None:
    """Draw scrolling snow-dusted pine trees along the upper ridge."""
    ridge_y = 9
    scroll = frame
    for base_x, template, bough_color in TREE_SPECS:
        x = ((base_x - scroll) % TREE_WRAP) - 8
        top_y = ridge_y - len(template)
        for row_idx, line in enumerate(template):
            y = top_y + row_idx
            for col_idx, ch in enumerate(line):
                if ch == " ":
                    continue
                if ch in ("^", "*"):
                    color = FG_B_WHITE
                elif ch == "|":
                    color = FG_YELLOW
                else:
                    color = bough_color
                canvas.put(x + col_idx, y, ch, color)

    # Snowy ridge horizon behind the trail
    ridge_snow = "~~  ───  ~~   ───   ~~  ───   "
    offset = frame % len(ridge_snow)
    for x in range(WIDTH):
        ch = ridge_snow[(x + offset) % len(ridge_snow)]
        if ch != " ":
            canvas.put(x, ridge_y, ch, FG_CYAN if ch == "─" else FG_B_WHITE)


def _draw_sled_and_husky(canvas: Canvas, frame: int) -> None:
    """Draw the wooden sled, presents, lantern, harness, and animated husky."""
    sled_x = 4
    sled_y = 10
    bob = 1 if (frame % 4 == 2) else 0

    for row_idx, line in enumerate(SLED_ART):
        y = sled_y + row_idx
        for col_idx, ch in enumerate(line):
            if ch == " ":
                continue
            if row_idx == 0 and col_idx in (7, 8, 9, 10):
                color = FG_B_RED if col_idx in (7, 10) else FG_MAGENTA
            elif row_idx == 0 and col_idx in (12, 13, 14):
                color = FG_B_YELLOW
            elif row_idx == 1 and col_idx in (7, 8, 9, 10):
                color = FG_B_RED
            elif row_idx == 4:
                color = FG_B_CYAN
            else:
                color = FG_YELLOW
            canvas.put(sled_x + col_idx, y, ch, color)

    # Harness rope connecting sled front to husky chest
    harness_y = 12 + (bob if frame % 2 == 0 else 0)
    canvas.put_text(22, harness_y, "──────────", FG_WHITE)

    # Husky
    husky_x = 30
    husky_y = 10 + bob
    husky = HUSKY_FRAMES[frame % len(HUSKY_FRAMES)]
    for row_idx, line in enumerate(husky):
        y = husky_y + row_idx
        for col_idx, ch in enumerate(line):
            if ch == " ":
                continue
            if ch == "o":
                color = FG_B_CYAN
            elif ch == ">":
                color = FG_DIM_WHITE
            elif row_idx in (2, 3) and col_idx == 13:
                color = FG_B_RED
            elif row_idx in (0, 1) and col_idx >= 11:
                color = FG_B_WHITE
            else:
                color = FG_WHITE
            canvas.put(husky_x + col_idx, y, ch, color)

    # Cold breath puff in front of husky's nose
    puff_phase = frame % 4
    if puff_phase < 3:
        puff_x = husky_x + 18 + puff_phase
        puff_y = husky_y + 1 - (1 if puff_phase == 2 else 0)
        puff_ch = "o" if puff_phase == 0 else "°" if puff_phase == 1 else "·"
        canvas.put(puff_x, puff_y, puff_ch, FG_B_WHITE)


def _draw_snow_and_trail(canvas: Canvas, frame: int) -> None:
    """Draw snowy ground, sled tracks, kicked-up snow, and falling snowflakes."""
    drift_row15 = "  ~     .   ~~      *     ~     .   "
    drift_row16 = " ░▒▓▒░     ~   ░▒▓▒░    .    ░▒▓▒░  "
    drift_row17 = "░░░░   *   ░░░░░   ~   ░░░░   .     "

    off15 = frame % len(drift_row15)
    off16 = (frame * 2) % len(drift_row16)
    off17 = (frame * 2) % len(drift_row17)

    for x in range(WIDTH):
        c15 = drift_row15[(x + off15) % len(drift_row15)]
        c16 = drift_row16[(x + off16) % len(drift_row16)]
        c17 = drift_row17[(x + off17) % len(drift_row17)]
        canvas.put(x, 15, c15, FG_B_WHITE)
        canvas.put(x, 16, c16, FG_CYAN if c16 in "░▒▓" else FG_B_WHITE)
        canvas.put(x, 17, c17, FG_BLUE if c17 == "░" else FG_B_WHITE)

    # Sled runner tracks trailing behind the sled
    for x in range(0, 6):
        ch = "=" if (x + frame) % 2 == 0 else "-"
        canvas.put(x, 14, ch, FG_CYAN)

    # Kicked-up snow spray behind sled and husky
    spray_x1 = 2 + (frame % 3)
    canvas.put(spray_x1, 13, "*" if frame % 2 == 0 else ".", FG_B_WHITE)
    spray_x2 = 27 + (frame % 3)
    canvas.put(spray_x2, 14, "." if frame % 2 == 0 else ",", FG_B_WHITE)

    # Falling snowflakes in open sky/tree space
    for base_x, base_y, speed, ch in SNOWFLAKES:
        sx = (base_x - frame * speed) % WIDTH
        sy = (base_y + frame // 2) % 14
        if canvas.chars[sy][sx] == " ":
            canvas.put(sx, sy, ch, FG_B_WHITE)


def render_frame(frame: int = 0) -> str:
    """Build and render a single 60x18 frame of the winter scene."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky(canvas, frame)
    _draw_pine_trees(canvas, frame)
    _draw_sled_and_husky(canvas, frame)
    _draw_snow_and_trail(canvas, frame)
    return canvas.render()


def run_animation(max_frames: int | None = None, delay: float = 1.0 / FPS) -> None:
    """Run the terminal animation loop until interrupted or max_frames reached."""
    running = True

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    frame = 0
    try:
        while running and (max_frames is None or frame < max_frames):
            output = render_frame(frame)
            sys.stdout.write(HOME + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A husky pulling a sled past pine trees."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Program entry point."""
    args = parse_args(argv)
    if args.once:
        print(render_frame(0))
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
