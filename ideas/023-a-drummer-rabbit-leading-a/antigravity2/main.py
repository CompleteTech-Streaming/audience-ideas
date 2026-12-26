"""A drummer rabbit leading a parade of toys in a 60x18 terminal."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18
FRAME_DELAY = 0.14

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
CURSOR_HOME = "\033[H"

# Standard ANSI colors (bright & readable on dark or light terminals)
DIM_BLUE = "\033[34m"
CYAN = "\033[96m"
WHITE = "\033[97m"
GRAY = "\033[37m"
YELLOW = "\033[93m"
GOLD = "\033[33m"
RED = "\033[91m"
GREEN = "\033[92m"
MAGENTA = "\033[95m"
BLUE = "\033[94m"
BOLD_WHITE = "\033[1;97m"
BOLD_RED = "\033[1;91m"
BOLD_YELLOW = "\033[1;93m"
BOLD_GREEN = "\033[1;92m"
BOLD_CYAN = "\033[1;96m"

Cell = tuple[str, str]
Canvas = list[list[Cell]]

STAR_POSITIONS: tuple[tuple[int, int, str], ...] = (
    (3, 1, "*"),
    (11, 2, "+"),
    (19, 1, "."),
    (27, 2, "*"),
    (35, 1, "+"),
    (44, 2, "."),
    (52, 1, "*"),
    (57, 2, "+"),
)

SNOW_SEEDS: tuple[tuple[int, int, int], ...] = (
    (5, 0, 1),
    (14, 1, 2),
    (23, 0, 1),
    (31, 2, 2),
    (39, 1, 1),
    (48, 0, 2),
    (55, 2, 1),
)


def make_canvas(width: int = WIDTH, height: int = HEIGHT) -> Canvas:
    """Create a blank canvas filled with spaces."""
    return [[(" ", "") for _ in range(width)] for _ in range(height)]


def put_char(
    canvas: Canvas,
    x: int,
    y: int,
    ch: str,
    color: str = "",
    *,
    wrap_x: bool = False,
) -> None:
    """Place a single character on the canvas if within bounds."""
    height = len(canvas)
    if not (0 <= y < height):
        return
    width = len(canvas[y])
    if wrap_x:
        x %= width
    if 0 <= x < width:
        canvas[y][x] = (ch, color)


def draw_text(
    canvas: Canvas,
    x: int,
    y: int,
    text: str,
    color: str = "",
    *,
    wrap_x: bool = False,
    transparent_space: bool = False,
) -> None:
    """Draw a single-line string onto the canvas."""
    for idx, ch in enumerate(text):
        if transparent_space and ch == " ":
            continue
        put_char(canvas, x + idx, y, ch, color, wrap_x=wrap_x)


def draw_sprite(
    canvas: Canvas,
    x: int,
    y: int,
    rows: Sequence[tuple[str, str]],
    *,
    wrap_x: bool = True,
) -> None:
    """Draw a multi-line colored sprite onto the canvas."""
    for row_idx, (line, color) in enumerate(rows):
        draw_text(
            canvas,
            x,
            y + row_idx,
            line,
            color,
            wrap_x=wrap_x,
            transparent_space=True,
        )


def _teddy_bear_sprite(step: int) -> list[tuple[str, str]]:
    feet = " ▄┘   └▄ " if step == 0 else "  └▄ ▄┘  "
    return [
        (" ╭─╮ ╭─╮ ", GOLD),
        (" │ ╰─╯ │ ", GOLD),
        (" │ •.• │ ", YELLOW),
        (" ╰─┬─┬─╯ ", GOLD),
        (" ╭─┴⋈┴─╮ ", RED),
        (" │ ( ) │ ", GOLD),
        (" └┬───┬┘ ", GOLD),
        (feet, YELLOW),
    ]


def _robot_sprite(step: int, tick: int) -> list[tuple[str, str]]:
    antenna = "    ✦    " if tick % 4 < 2 else "    •    "
    key_top = "╔═" if tick % 2 == 0 else "╠═"
    key_bot = "╚═" if tick % 2 == 0 else "══"
    feet = "  ▄┘ └▄  " if step == 0 else "   └▄▄┘  "
    return [
        (antenna, BOLD_YELLOW),
        ("  ┌───┐  ", CYAN),
        ("  │•.•│  ", BOLD_CYAN),
        (f"{key_top}┤───├─o", BLUE),
        (f"{key_bot}│[♥]│  ", RED),
        ("  └───┘  ", CYAN),
        ("  │   │  ", GRAY),
        (feet, CYAN),
    ]


def _toy_soldier_sprite(step: int) -> list[tuple[str, str]]:
    feet = " ▄┘   └▄ " if step == 0 else "  └▄ ▄┘  "
    return [
        ("  ┌───┐  ", BOLD_YELLOW),
        ("  │███│  ", BLUE),
        (" ┌┴───┴┐ ", GOLD),
        (" │ o o │ ", WHITE),
        (" ├─═══─┤ ", BOLD_RED),
        (" ││ * ││ ", RED),
        (" └┤   ├┘ ", BLUE),
        (feet, GRAY),
    ]


def _drummer_rabbit_sprite(step: int, beat: int) -> list[tuple[str, str]]:
    ears = "  (\\_/)     " if beat == 0 else "  (\\ (\\     "
    stick_top = " ╭┤╭──╮│─/ " if beat == 0 else " ╭┤╭──╮│─\\ "
    drum_mid = " ╰┤│▓▓│├─* " if beat == 0 else " ╰┤│▓▓│├─╯ "
    feet = "  ▄┘  └▄   " if step == 0 else "   └▄ ▄┘   "
    return [
        (ears, BOLD_WHITE),
        ("  ( •.^)   ", WHITE),
        (" ╭┤    ├─╮ ", RED),
        (stick_top, YELLOW),
        (drum_mid, BOLD_YELLOW),
        ("  │╰──╯│   ", WHITE),
        ("  └┐  ┌┘   ", WHITE),
        (feet, WHITE),
    ]


def _draw_sky(canvas: Canvas, tick: int) -> None:
    # Crescent moon in upper right
    draw_text(canvas, 54, 1, "╭╮", BOLD_YELLOW)
    draw_text(canvas, 54, 2, "╰╯", BOLD_YELLOW)

    # Twinkling stars
    for idx, (sx, sy, ch) in enumerate(STAR_POSITIONS):
        phase = (tick + idx) % 6
        color = BOLD_YELLOW if phase < 2 else (YELLOW if phase < 4 else DIM_BLUE)
        put_char(canvas, sx, sy, ch, color)

    # Garland banner across the top
    garland = "─~✦~─" * 12
    draw_text(canvas, 0, 0, garland[:WIDTH], GREEN)
    for col in range(2, WIDTH, 5):
        light_color = RED if ((col + tick) % 2 == 0) else BOLD_YELLOW
        put_char(canvas, col, 0, "✦", light_color)

    # Gentle falling snow
    for sx, base_y, speed in SNOW_SEEDS:
        sy = (base_y + (tick * speed) // 2) % 5 + 1
        drift = (sx + (tick // 3)) % WIDTH
        if canvas[sy][drift][0] == " ":
            put_char(canvas, drift, sy, "·", CYAN)


def _draw_music_notes(canvas: Canvas, rabbit_x: int, tick: int) -> None:
    notes = ("♪", "♫", "♪")
    for idx, note in enumerate(notes):
        nx = (rabbit_x + 9 + idx * 2 + (tick % 2)) % WIDTH
        ny = 5 - idx - (tick % 2)
        if 1 <= ny <= 5:
            color = BOLD_YELLOW if idx % 2 == 0 else MAGENTA
            put_char(canvas, nx, ny, note, color)


def _draw_background_trees(canvas: Canvas) -> None:
    tree = (
        (" ▲ ", GREEN),
        ("/█\\", GREEN),
        ("/█\\", GREEN),
        (" │ ", GOLD),
    )
    for tx in (11, 24, 37, 55):
        draw_sprite(canvas, tx, 10, tree, wrap_x=False)


def _draw_ground_and_banner(canvas: Canvas, tick: int) -> None:
    # Parade road
    road = "─═" * (WIDTH // 2)
    draw_text(canvas, 0, 14, road, GOLD)

    # Snowy curb with blinking fairy lights
    for col in range(WIDTH):
        if col % 6 == 0:
            light = BOLD_RED if (col // 6 + tick) % 2 == 0 else BOLD_GREEN
            put_char(canvas, col, 15, "•", light)
        elif col % 3 == 0:
            put_char(canvas, col, 15, "*", WHITE)
        else:
            put_char(canvas, col, 15, "░", DIM_BLUE)

    # Bottom status banner
    beat_text = "BOOM-TAP!" if (tick // 2) % 2 == 0 else "RAT-A-TAT!"
    draw_text(canvas, 0, 16, " " * WIDTH, BOLD_WHITE)
    draw_text(canvas, 1, 16, "♪", BOLD_YELLOW)
    draw_text(canvas, 3, 16, f"{beat_text:<10}", BOLD_CYAN)
    draw_text(canvas, 15, 16, "Drummer Rabbit's Toy Parade", BOLD_WHITE)
    draw_text(canvas, 50, 16, "[Ctrl+C]", GRAY)
    draw_text(canvas, 0, 17, "─" * WIDTH, GREEN)


def build_frame(tick: int = 0) -> Canvas:
    """Build one 60x18 frame for the given animation tick."""
    canvas = make_canvas(WIDTH, HEIGHT)
    _draw_sky(canvas, tick)
    _draw_background_trees(canvas)

    offset = (tick // 2) % WIDTH
    step = (tick // 2) % 2
    beat = tick % 2

    teddy_x = (2 + offset) % WIDTH
    robot_x = (14 + offset) % WIDTH
    soldier_x = (27 + offset) % WIDTH
    rabbit_x = (40 + offset) % WIDTH

    draw_sprite(canvas, teddy_x, 6, _teddy_bear_sprite(step))
    draw_sprite(canvas, robot_x, 6, _robot_sprite(step, tick))
    draw_sprite(canvas, soldier_x, 6, _toy_soldier_sprite(step))
    draw_sprite(canvas, rabbit_x, 6, _drummer_rabbit_sprite(step, beat))

    _draw_music_notes(canvas, rabbit_x, tick)
    _draw_ground_and_banner(canvas, tick)
    return canvas


def render_canvas(canvas: Canvas) -> str:
    """Convert a canvas into ANSI-colored lines."""
    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        current_color = ""
        for ch, color in row:
            if color != current_color:
                parts.append(color if color else RESET)
                current_color = color
            parts.append(ch)
        if current_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def run_once() -> None:
    """Print one finished 60x18 picture in color and exit."""
    frame = build_frame(tick=0)
    sys.stdout.write(render_canvas(frame) + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the continuous terminal animation until interrupted."""
    stop = False

    def _handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _handle_sigterm)
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    tick = 0
    try:
        while not stop:
            frame = build_frame(tick)
            sys.stdout.write(CURSOR_HOME + render_canvas(frame))
            sys.stdout.flush()
            tick += 1
            time.sleep(FRAME_DELAY)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A drummer rabbit leading a parade of toys."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Program entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
