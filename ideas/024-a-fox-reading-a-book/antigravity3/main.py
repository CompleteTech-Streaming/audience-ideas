#!/usr/bin/env python3
"""A fox reading a book by a frozen waterfall."""

from __future__ import annotations

import argparse
import dataclasses
import math
import random
import signal
import sys
import time
from typing import Iterable

WIDTH = 60
HEIGHT = 18

# ANSI helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME_CURSOR = "\x1b[H"

# 256-color palette
C_NIGHT_STAR = "\x1b[38;5;229m"
C_DIM_STAR = "\x1b[38;5;244m"
C_MOON = "\x1b[38;5;230m"
C_SNOW = "\x1b[38;5;255m"
C_SNOW_DIM = "\x1b[38;5;250m"
C_PINE = "\x1b[38;5;29m"
C_PINE_DARK = "\x1b[38;5;22m"
C_CLIFF = "\x1b[38;5;240m"
C_CLIFF_DARK = "\x1b[38;5;236m"
C_ICE_DEEP = "\x1b[38;5;39m"
C_ICE_MID = "\x1b[38;5;81m"
C_ICE_LIGHT = "\x1b[38;5;159m"
C_ICE_GLINT = "\x1b[38;5;231m"
C_FOX_ORANGE = "\x1b[38;5;208m"
C_FOX_DARK = "\x1b[38;5;166m"
C_FOX_WHITE = "\x1b[38;5;255m"
C_FOX_EYE = "\x1b[38;5;232m"
C_FOX_NOSE = "\x1b[38;5;233m"
C_BOOK_COVER = "\x1b[38;5;124m"
C_BOOK_PAGE = "\x1b[38;5;230m"
C_BOOK_INK = "\x1b[38;5;240m"
C_WOOD = "\x1b[38;5;94m"
C_WOOD_DARK = "\x1b[38;5;58m"
C_LANTERN_FRAME = "\x1b[38;5;243m"
C_LANTERN_WARM = "\x1b[38;5;220m"
C_LANTERN_BRIGHT = "\x1b[38;5;226m"
C_MUG = "\x1b[38;5;167m"
C_STEAM = "\x1b[38;5;252m"


@dataclasses.dataclass
class Cell:
    ch: str = " "
    color: str = ""


@dataclasses.dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    drift: float
    glyph: str


class Canvas:
    """Fixed 60x18 character-and-color grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.grid[y][x] = Cell(ch[0], color)

    def put_str(
        self,
        x: int,
        y: int,
        text: str,
        color: str = "",
        skip_spaces: bool = False,
    ) -> None:
        for i, ch in enumerate(text):
            if skip_spaces and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def get(self, x: int, y: int) -> Cell:
        return self.grid[y][x]

    def render(self, use_color: bool = True) -> str:
        lines: list[str] = []
        for row in self.grid:
            if not use_color:
                lines.append("".join(cell.ch for cell in row))
                continue
            parts: list[str] = []
            current_color = ""
            for cell in row:
                if cell.color != current_color:
                    if cell.color:
                        parts.append(cell.color)
                    else:
                        parts.append(RESET)
                    current_color = cell.color
                parts.append(cell.ch)
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def make_snowflakes(seed: int = 42, count: int = 24) -> list[Snowflake]:
    rng = random.Random(seed)
    glyphs = ["*", "·", ".", "❄", "·", "."]
    flakes: list[Snowflake] = []
    for _ in range(count):
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 3),
                speed=rng.uniform(0.22, 0.55),
                drift=rng.uniform(-0.18, 0.18),
                glyph=rng.choice(glyphs),
            )
        )
    return flakes


def draw_sky(canvas: Canvas, frame: int) -> None:
    # Crescent moon in upper left
    canvas.put_str(7, 1, "_.._", C_MOON)
    canvas.put_str(6, 2, "/  .'", C_MOON)
    canvas.put_str(6, 3, "\\  `.", C_MOON)
    canvas.put_str(7, 4, "`''", C_MOON)

    stars = [
        (2, 1, 0),
        (16, 0, 3),
        (23, 2, 7),
        (29, 1, 11),
        (35, 0, 5),
        (43, 1, 14),
        (55, 0, 9),
        (14, 4, 2),
        (26, 4, 8),
        (4, 5, 13),
    ]
    for sx, sy, phase in stars:
        twinkle = (frame + phase) % 16
        if twinkle in (0, 1):
            canvas.put(sx, sy, "✦", C_NIGHT_STAR)
        elif twinkle in (2, 3, 14, 15):
            canvas.put(sx, sy, "*", C_NIGHT_STAR)
        else:
            canvas.put(sx, sy, "·", C_DIM_STAR)


def draw_pines(canvas: Canvas) -> None:
    # Two snow-dusted pine trees in the mid-ground
    tree1 = [
        (30, 4, "^", C_SNOW),
        (29, 5, "/^\\", C_PINE),
        (28, 6, "/^^^\\", C_PINE),
        (27, 7, "/^^^^^\\", C_PINE_DARK),
        (26, 8, "/^^^^^^^\\", C_PINE),
        (29, 9, "||", C_WOOD),
    ]
    for x, y, s, col in tree1:
        canvas.put_str(x, y, s, col)
    canvas.put(29, 6, "*", C_SNOW)
    canvas.put(32, 8, "*", C_SNOW)

    tree2 = [
        (23, 5, "^", C_SNOW),
        (22, 6, "/^\\", C_PINE_DARK),
        (21, 7, "/^^^\\", C_PINE),
        (20, 8, "/^^^^^\\", C_PINE_DARK),
        (22, 9, "||", C_WOOD_DARK),
    ]
    for x, y, s, col in tree2:
        canvas.put_str(x, y, s, col)
    canvas.put(22, 7, "*", C_SNOW)


def draw_frozen_waterfall(canvas: Canvas, frame: int) -> None:
    # Rocky cliff framing the waterfall on the right (cols 35..59, rows 2..13)
    cliff_top = [
        (36, 2, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", C_SNOW),
        (35, 3, "█▓▓▒░░░░░░░░░░░░░░▒▓▓██", C_CLIFF),
    ]
    for x, y, s, col in cliff_top:
        canvas.put_str(x, y, s, col)

    # Waterfall columns: x from 41 to 52, y from 3 to 12
    wf_x0 = 41
    wf_w = 12
    wf_rows = range(3, 13)

    # Side cliff walls
    for y in range(4, 13):
        canvas.put_str(35, y, "█▓▒", C_CLIFF)
        canvas.put_str(38, y, "░", C_CLIFF_DARK)
        canvas.put_str(39, y, "▓", C_CLIFF)
        canvas.put_str(40, y, "█", C_CLIFF_DARK)
        canvas.put_str(53, y, "█▓▒", C_CLIFF)
        canvas.put_str(56, y, "▓█", C_CLIFF_DARK)
        if y < 10:
            canvas.put_str(58, y, "▄", C_CLIFF)

    # Frozen waterfall texture with icicles and shimmering highlights
    pattern = [
        "▽│║░▒║│║░▒║▽",
        "│║▓▒░║│║▓▒░│",
        "║░▒│║▓▒║░▒│║",
        "│▒░║│░▓║▒░║│",
        "║▓▒│║▒░│▓▒║║",
        "│░▓║│▓▒║░▓│║",
        "║▒░│║░▓│▒░║│",
        "│▓▒║│▒░║▓▒│║",
        "▼░▒│▼▓▒│░▒▼▼",
        " ▽ ▽ ▽ ▽ ▽  ",
    ]

    for idx, y in enumerate(wf_rows):
        row_str = pattern[idx]
        for dx, ch in enumerate(row_str):
            x = wf_x0 + dx
            if ch == " ":
                continue
            # Shimmer wave moving down diagonally
            wave = (frame + idx * 2 + dx) % 14
            if ch in ("▽", "▼"):
                col = C_ICE_GLINT if wave < 3 else C_ICE_LIGHT
            elif wave == 0:
                col = C_ICE_GLINT
                if ch in ("░", "▒"):
                    ch = "✦"
            elif wave in (1, 2, 3):
                col = C_ICE_LIGHT
            elif ch in ("║", "│"):
                col = C_ICE_MID
            else:
                col = C_ICE_DEEP
            canvas.put(x, y, ch, col)

    # Frozen pool at the base (rows 13..14, cols 34..58)
    pool_top = "  ~ ≈ ─── ≈ ~ ─── ≈ ~   "
    pool_bot = " ≈ ──── ≈ ───── ≈ ────  "
    for dx, ch in enumerate(pool_top):
        x = 34 + dx
        if ch != " ":
            glint = (frame + dx * 3) % 11 == 0
            canvas.put(x, 13, "✦" if glint else ch, C_ICE_GLINT if glint else C_ICE_LIGHT)
    for dx, ch in enumerate(pool_bot):
        x = 34 + dx
        if ch != " ":
            canvas.put(x, 14, ch, C_ICE_MID)

    # Snow bank edge around the pool
    canvas.put_str(33, 13, "▄", C_SNOW)
    canvas.put_str(58, 13, "▄", C_SNOW)
    canvas.put_str(32, 14, "▄▄", C_SNOW)
    canvas.put_str(57, 14, "▄▄", C_SNOW)


def draw_ground_and_log(canvas: Canvas) -> None:
    # Snowy ground rows 11..17 on the left/center
    for x in range(0, 34):
        canvas.put(x, 15, "▀", C_SNOW)
        canvas.put(x, 16, " ", C_SNOW)
        canvas.put(x, 17, " ", C_SNOW)

    # Gentle snow drifts & ground details
    canvas.put_str(0, 14, "▄▄▄▄▄▄", C_SNOW)
    canvas.put_str(6, 13, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", C_SNOW_DIM)
    canvas.put_str(22, 14, "▄▄▄▄▄▄▄▄▄▄▄", C_SNOW)
    canvas.put_str(34, 15, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", C_SNOW)

    # Snow sparkles on the ground
    for sx, sy in [(3, 16), (11, 17), (19, 16), (27, 17), (38, 16), (47, 17), (54, 16)]:
        canvas.put(sx, sy, "·", C_SNOW_DIM)
    for sx, sy in [(7, 16), (24, 16), (42, 16), (51, 17)]:
        canvas.put(sx, sy, "*", C_SNOW)

    # Cozy mossy/snowy log under the fox (rows 13..14, cols 7..25)
    canvas.put_str(7, 13, "╭─────────────────╮", C_WOOD)
    canvas.put_str(7, 14, "╰─────────────────╯", C_WOOD_DARK)


def draw_lantern_and_mug(canvas: Canvas, frame: int) -> None:
    # Wooden post & hanging lantern on the left (cols 1..5, rows 8..13)
    canvas.put_str(1, 8, "┌──┐", C_WOOD)
    canvas.put_str(1, 9, "│", C_WOOD)
    canvas.put_str(1, 10, "│", C_WOOD)
    canvas.put_str(1, 11, "│", C_WOOD)
    canvas.put_str(1, 12, "│", C_WOOD_DARK)
    canvas.put_str(0, 13, "▄┴▄", C_SNOW)

    flicker = (frame // 2) % 3
    glow_col = C_LANTERN_BRIGHT if flicker == 0 else C_LANTERN_WARM
    glow_ch = "☼" if flicker == 0 else "♦"

    canvas.put_str(3, 9, "╭─╮", C_LANTERN_FRAME)
    canvas.put(3, 10, "│", C_LANTERN_FRAME)
    canvas.put(4, 10, glow_ch, glow_col)
    canvas.put(5, 10, "│", C_LANTERN_FRAME)
    canvas.put_str(3, 11, "╰─╯", C_LANTERN_FRAME)

    # Warm glow motes near the lantern
    if flicker != 2:
        canvas.put(6, 10, "·", C_LANTERN_WARM)

    # Steaming mug on the log (cols 21..24, row 12)
    canvas.put_str(21, 12, "[U]╮", C_MUG)

    # Rising steam animation above the mug
    steam_phase = frame % 6
    if steam_phase in (0, 1, 2):
        canvas.put(22, 11, "~", C_STEAM)
        canvas.put(21, 10, "·", C_STEAM)
    else:
        canvas.put(22, 11, "≈", C_STEAM)
        canvas.put(23, 10, "~", C_STEAM)


def draw_fox_and_book(canvas: Canvas, frame: int) -> None:
    # Fox sitting on the log, facing right toward the open book
    # Ears (row 7)
    ear_twitch = (frame % 24) in (22, 23)
    canvas.put_str(10, 7, "/\\", C_FOX_ORANGE)
    canvas.put_str(14, 7, "/\\" if not ear_twitch else " /", C_FOX_ORANGE)

    # Head (row 8)
    canvas.put_str(9, 8, "/▀▄▀▄▀\\", C_FOX_ORANGE)

    # Face / eyes / snout (row 9)
    blink = (frame % 20) == 19
    eye_ch = "-" if blink else "•"
    canvas.put(9, 9, "(", C_FOX_ORANGE)
    canvas.put(10, 9, " ", C_FOX_WHITE)
    canvas.put(11, 9, eye_ch, C_FOX_EYE)
    canvas.put(12, 9, " ", C_FOX_WHITE)
    canvas.put(13, 9, eye_ch, C_FOX_EYE)
    canvas.put(14, 9, "▼", C_FOX_NOSE)
    canvas.put(15, 9, ")", C_FOX_WHITE)

    # Cheeks / chest (row 10)
    canvas.put_str(9, 10, "/", C_FOX_ORANGE)
    canvas.put_str(10, 10, "░███", C_FOX_WHITE)
    canvas.put_str(14, 10, "░", C_FOX_ORANGE)

    # Body & paws (rows 11..12)
    canvas.put_str(9, 11, "(████", C_FOX_ORANGE)
    canvas.put_str(14, 11, "▄", C_FOX_WHITE)
    canvas.put_str(9, 12, "╰▄▄▄▄", C_FOX_ORANGE)

    # Bushy tail curled on the left (rows 11..12, cols 6..8)
    canvas.put_str(7, 11, "╭─", C_FOX_ORANGE)
    canvas.put_str(6, 12, "(`", C_FOX_WHITE)
    canvas.put_str(8, 12, "▄", C_FOX_ORANGE)

    # Open book in front of the fox (cols 15..19, rows 10..12)
    page_turn = (frame % 30) in (28, 29)
    canvas.put_str(15, 10, "╭─┬─╮", C_BOOK_PAGE)
    if page_turn:
        canvas.put_str(15, 11, "│~╱~│", C_BOOK_PAGE)
        canvas.put(17, 11, "╱", C_BOOK_INK)
    else:
        canvas.put_str(15, 11, "│~│~│", C_BOOK_PAGE)
        canvas.put(16, 11, "~", C_BOOK_INK)
        canvas.put(18, 11, "~", C_BOOK_INK)
    canvas.put_str(15, 12, "╰─┴─╯", C_BOOK_COVER)


def draw_snowfall(canvas: Canvas, flakes: Iterable[Snowflake]) -> None:
    # Draw snowflakes only on empty sky/background cells so we don't obscure art
    for flake in flakes:
        ix = int(round(flake.x)) % WIDTH
        iy = int(round(flake.y))
        if 0 <= iy < HEIGHT - 2:
            existing = canvas.get(ix, iy)
            if existing.ch == " ":
                canvas.put(ix, iy, flake.glyph, C_SNOW)


def advance_snowflakes(flakes: list[Snowflake], frame: int) -> None:
    for i, flake in enumerate(flakes):
        flake.y += flake.speed
        flake.x += flake.drift + 0.08 * math.sin(frame * 0.2 + i)
        if flake.y >= HEIGHT - 2:
            flake.y = 0.0
            flake.x = (flake.x + 7.3 * i) % WIDTH
        if flake.x < 0:
            flake.x += WIDTH
        elif flake.x >= WIDTH:
            flake.x -= WIDTH


def build_frame(frame: int, flakes: list[Snowflake]) -> Canvas:
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky(canvas, frame)
    draw_pines(canvas)
    draw_frozen_waterfall(canvas, frame)
    draw_ground_and_log(canvas)
    draw_lantern_and_mug(canvas, frame)
    draw_fox_and_book(canvas, frame)
    draw_snowfall(canvas, flakes)
    return canvas


def render_once(use_color: bool = True) -> str:
    flakes = make_snowflakes(seed=42, count=22)
    for step in range(4):
        advance_snowflakes(flakes, step)
    canvas = build_frame(frame=4, flakes=flakes)
    return canvas.render(use_color=use_color)


def run_animation(fps: float = 8.0, max_frames: int | None = None) -> int:
    flakes = make_snowflakes(seed=42, count=24)
    interval = 1.0 / fps
    frame = 0
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    previous_handler = signal.signal(signal.SIGINT, handle_sigint)
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while not stop:
            start = time.monotonic()
            canvas = build_frame(frame, flakes)
            sys.stdout.write(HOME_CURSOR + canvas.render(use_color=True))
            sys.stdout.flush()
            advance_snowflakes(flakes, frame)
            frame += 1
            if max_frames is not None and frame >= max_frames:
                break
            elapsed = time.monotonic() - start
            remaining = interval - elapsed
            if remaining > 0:
                time.sleep(remaining)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A fox reading a book by a frozen waterfall."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_once(use_color=True) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
