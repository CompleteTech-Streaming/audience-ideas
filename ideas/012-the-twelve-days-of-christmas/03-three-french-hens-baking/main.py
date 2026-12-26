#!/usr/bin/env python3
"""Three French hens baking bread - Day 3 of The Twelve Days of Christmas."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from typing import List, Tuple

WIDTH = 60
HEIGHT = 18

# ANSI color helpers
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Foreground colors
BLACK = "\033[30m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[97m"
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_CYAN = "\033[96m"
GRAY = "\033[90m"

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def visible_len(text: str) -> int:
    """Return the printable character width of a string without ANSI codes."""
    return len(ANSI_RE.sub("", text))


class Canvas:
    """A fixed 60x18 character + color canvas."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: List[List[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.colors: List[List[str]] = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a plain string at (x, y) clipped to canvas bounds."""
        if y < 0 or y >= self.height:
            return
        for i, ch in enumerate(text):
            cx = x + i
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def hline(self, x: int, y: int, length: int, ch: str = "─", color: str = "") -> None:
        """Draw a horizontal line."""
        self.put(x, y, ch * max(0, length), color)

    def box(self, x: int, y: int, w: int, h: int, color: str = "", double: bool = False) -> None:
        """Draw a box border."""
        if w < 2 or h < 2:
            return
        tl, tr, bl, br, hz, vt = (
            ("╔", "╗", "╚", "╝", "═", "║") if double else ("╭", "╮", "╰", "╯", "─", "│")
        )
        self.put(x, y, tl + hz * (w - 2) + tr, color)
        for row in range(y + 1, y + h - 1):
            self.put(x, row, vt, color)
            self.put(x + w - 1, row, vt, color)
        self.put(x, y + h - 1, bl + hz * (w - 2) + br, color)

    def render(self) -> str:
        """Render the canvas to an ANSI-colored string with exactly `height` lines."""
        lines: List[str] = []
        for y in range(self.height):
            parts: List[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(self.chars[y][x])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def draw_awning_and_header(canvas: Canvas, tick: int) -> None:
    """Draw the cozy French bakery border, twinkling lights, and title."""
    canvas.box(0, 0, WIDTH, HEIGHT, color=YELLOW, double=True)

    # Festive twinkling lights along top inner row
    lights_y = 1
    for x in range(2, WIDTH - 2):
        if x % 4 == 0:
            phase = (x // 4 + tick) % 3
            col = [BRIGHT_RED, BRIGHT_GREEN, BRIGHT_YELLOW][phase]
            ch = "*" if (tick + x) % 2 == 0 else "o"
            canvas.put(x, lights_y, ch, col + BOLD)
        else:
            canvas.put(x, lights_y, "~", GRAY)

    title = " Day 3: Three French Hens Baking Bread "
    tx = (WIDTH - len(title)) // 2
    canvas.put(tx, 0, title, BRIGHT_YELLOW + BOLD)

    # French bakery sign
    sign = "[ LA BOULANGERIE DES TROIS POULES ]"
    canvas.put((WIDTH - len(sign)) // 2, 2, sign, BRIGHT_CYAN + BOLD)


def draw_wall_shelf(canvas: Canvas) -> None:
    """Draw a cozy bakery wall shelf on the upper left."""
    canvas.put(4, 3, " [FARINE]   \\|/   (MENU) ", WHITE)
    canvas.put(16, 3, "\\|/", BRIGHT_YELLOW)  # wheat sheaf
    canvas.put(22, 3, "(MENU)", BRIGHT_GREEN)
    canvas.put(4, 4, "═════════════════════════", GRAY)


def draw_brick_oven(canvas: Canvas, tick: int) -> None:
    """Draw the warm stone & brick bread oven on the right side (cols 42..57)."""
    ox, oy = 42, 4
    # Chimney
    canvas.put(ox + 6, oy, "║░░║", GRAY)
    canvas.put(ox + 6, oy + 1, "║░░║", GRAY)

    # Smoke/steam rising from chimney
    steam_chars = [("(", ")"), ("~", "~"), ("·", "*")]
    s1, s2 = steam_chars[tick % len(steam_chars)]
    canvas.put(ox + 7, oy - 1, s1 + s2, WHITE + DIM)

    # Oven dome
    canvas.put(ox + 2, oy + 2, "╭──────────╮", RED)
    canvas.put(ox + 1, oy + 3, "╭┴──────────┴╮", RED)
    canvas.put(ox + 1, oy + 4, "│▒▒▒▒▒▒▒▒▒▒▒▒│", RED)

    # Oven mouth (glowing fire inside)
    canvas.put(ox + 1, oy + 5, "│╭──────────╮│", RED)
    fire_frames = [
        " ▲~▲~▲~~▲ ",
        " ~▲~▲~▲~▲ ",
        " ▲~~▲~▲~▲ ",
    ]
    fire_row = fire_frames[tick % len(fire_frames)]
    canvas.put(ox + 1, oy + 6, "││", RED)
    canvas.put(ox + 3, oy + 6, fire_row, BRIGHT_RED + BOLD)
    canvas.put(ox + 13, oy + 6, "││", RED)

    # Bread baking inside oven
    canvas.put(ox + 1, oy + 7, "││", RED)
    canvas.put(ox + 3, oy + 7, " (==)  () ", BRIGHT_YELLOW + BOLD)
    canvas.put(ox + 13, oy + 7, "││", RED)

    # Oven hearth
    canvas.put(ox + 1, oy + 8, "├┴──────────┴┤", GRAY)
    canvas.put(ox + 1, oy + 9, "│▓▓▓▓▓▓▓▓▓▓▓▓│", GRAY)
    canvas.put(ox + 1, oy + 10, "╰────────────╯", GRAY)


def draw_hen(
    canvas: Canvas,
    x: int,
    y: int,
    hat_color: str,
    body_color: str,
    action_offset: int,
    facing_right: bool = True,
) -> None:
    """Draw a French hen wearing a chef toque."""
    # Chef toque
    canvas.put(x + 1, y, "╭─╮", WHITE + BOLD)
    canvas.put(x + 1, y + 1, "╰─╯", hat_color + BOLD)

    # Head & comb & beak
    if facing_right:
        canvas.put(x + 1, y + 2, "w", BRIGHT_RED + BOLD)  # comb
        canvas.put(x + 1, y + 3, "(o", body_color + BOLD)
        canvas.put(x + 3, y + 3, ">", BRIGHT_YELLOW + BOLD)
    else:
        canvas.put(x + 3, y + 2, "w", BRIGHT_RED + BOLD)
        canvas.put(x + 1, y + 3, "<", BRIGHT_YELLOW + BOLD)
        canvas.put(x + 2, y + 3, "o)", body_color + BOLD)

    # Body with apron & wing motion
    wing = "~" if action_offset % 2 == 0 else "="
    if facing_right:
        canvas.put(x, y + 4, f"/{wing}█\\_", body_color)
        canvas.put(x + 1, y + 4, wing, WHITE + BOLD)
        canvas.put(x + 2, y + 4, "█", WHITE)  # white apron
    else:
        canvas.put(x, y + 4, f"_/█{wing}\\", body_color)
        canvas.put(x + 2, y + 4, "█", WHITE)
        canvas.put(x + 3, y + 4, wing, WHITE + BOLD)

    # Feet
    canvas.put(x + 1, y + 5, "┘ └", BRIGHT_YELLOW)


def draw_bakery_counter(canvas: Canvas, tick: int) -> None:
    """Draw the wooden kneading & shaping counter and bread items."""
    # Counter top at row 13, legs down to row 16
    canvas.put(3, 13, "╔═════════════════════════════════════╗", YELLOW)
    canvas.put(3, 14, "║                                     ║", YELLOW)
    canvas.put(3, 15, "╚══╤═══════════════════════════════╤══╝", YELLOW)
    canvas.put(6, 16, "│", YELLOW)
    canvas.put(38, 16, "│", YELLOW)
    canvas.put(10, 16, "·  .", WHITE + DIM)  # spilled flour specks

    # Flour pile & kneading dough (under Hen 1, cols 5..14)
    dough_shapes = [
        " .oOo. ",
        ".(OOO).",
        " (oOo) ",
    ]
    dough = dough_shapes[tick % len(dough_shapes)]
    canvas.put(6, 12, dough, WHITE + BOLD)
    # Flour dust puffs
    if tick % 2 == 0:
        canvas.put(4, 11, "*", WHITE + DIM)
        canvas.put(12, 11, "·", WHITE + DIM)
    else:
        canvas.put(5, 10, "·", WHITE + DIM)
        canvas.put(11, 11, "*", WHITE + DIM)

    # Rolling pin next to dough
    canvas.put(14, 12, "-==-", BRIGHT_YELLOW)

    # Shaped baguettes & boules (under Hen 2, cols 20..30)
    canvas.put(19, 12, "(///)", BRIGHT_YELLOW + BOLD)
    canvas.put(25, 12, "(///)", BRIGHT_YELLOW + BOLD)
    # Aroma curls rising from fresh loaves
    aroma_y = 10 if tick % 2 == 0 else 11
    canvas.put(20, aroma_y, "~", WHITE + DIM)
    canvas.put(27, aroma_y, "~", WHITE + DIM)

    # Finished bread basket on counter (cols 32..39)
    canvas.put(32, 12, "\\(O)(O)/", BRIGHT_YELLOW + BOLD)

    # Labels on counter front
    canvas.put(6, 14, "Flour", GRAY)
    canvas.put(18, 14, "Baguettes", BRIGHT_YELLOW)
    canvas.put(31, 14, "Basket", GREEN)


def draw_three_hens(canvas: Canvas, tick: int) -> None:
    """Draw the three French hens at their baking stations."""
    # Hen 1: Colette - kneading dough on the left (feet at row 10-11, above dough)
    draw_hen(
        canvas,
        x=6,
        y=5 + (tick % 2),
        hat_color=WHITE,
        body_color=BRIGHT_YELLOW,
        action_offset=tick,
        facing_right=True,
    )

    # Hen 2: Babette - shaping baguettes in the middle
    draw_hen(
        canvas,
        x=21,
        y=5 + ((tick + 1) % 2),
        hat_color=BRIGHT_BLUE,
        body_color=WHITE,
        action_offset=tick + 1,
        facing_right=True,
    )

    # Hen 3: Fifine - tending the brick oven with a wooden peel
    peel_extend = tick % 2
    hx = 33 + peel_extend
    draw_hen(
        canvas,
        x=hx,
        y=6,
        hat_color=BRIGHT_RED,
        body_color=YELLOW,
        action_offset=tick,
        facing_right=True,
    )
    # Baker's peel reaching right up to the oven mouth (without overwriting ││ at col 43)
    peel_end = 42
    peel_start = hx + 5
    if peel_end > peel_start:
        canvas.put(peel_start, 10, "─" * (peel_end - peel_start - 1) + "D", BRIGHT_YELLOW)


def draw_footer(canvas: Canvas, tick: int) -> None:
    """Draw the bottom status line with baking stages."""
    stages = [
        "Sifting flour...",
        "Kneading dough...",
        "Shaping baguettes...",
        "Baking in brick oven!",
        "Fresh warm bread!",
    ]
    stage = stages[(tick // 3) % len(stages)]
    footer = f" * {stage} *  [Ctrl+C to exit] "
    fx = (WIDTH - len(footer)) // 2
    canvas.put(fx, HEIGHT - 1, footer, BRIGHT_GREEN + BOLD)


def build_frame(tick: int) -> str:
    """Build a complete 60x18 frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_awning_and_header(canvas, tick)
    draw_wall_shelf(canvas)
    draw_brick_oven(canvas, tick)
    draw_bakery_counter(canvas, tick)
    draw_three_hens(canvas, tick)
    draw_footer(canvas, tick)
    return canvas.render()


def run_once() -> None:
    """Print one finished picture in color and exit."""
    print(build_frame(tick=4))


def run_animation(fps: float = 6.0) -> None:
    """Run the terminal animation until Ctrl+C."""
    delay = 1.0 / max(1.0, fps)
    tick = 0

    def _handle_sigint(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, _handle_sigint)
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while True:
            frame = build_frame(tick)
            sys.stdout.write("\033[H" + frame + "\n")
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h" + RESET + "\n")
        sys.stdout.flush()


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Three French hens baking bread (60x18 terminal scene)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Program entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
