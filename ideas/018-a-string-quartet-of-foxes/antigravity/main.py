#!/usr/bin/env python3
"""A string quartet of foxes in winter coats — terminal animation."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 18

# ANSI color helpers (256-color SGR for rich winter & fox palette)
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"


def fg(code: int, bold: bool = False) -> str:
    """Return an ANSI 256-color foreground escape sequence."""
    prefix = "1;" if bold else ""
    return f"\x1b[{prefix}38;5;{code}m"


# Palette
C_FOX = fg(208, bold=True)       # Warm russet orange
C_FOX_DARK = fg(166)             # Darker orange for ear/tail shading
C_WHITE = fg(255, bold=True)     # Snow / white fur / sheet music
C_SNOW = fg(252)                 # Falling snow
C_ICE = fg(117)                  # Soft winter sky / ice
C_EYE = fg(235, bold=True)       # Dark eyes & nose
C_WOOD = fg(130)                 # Violin / viola / cello wood
C_WOOD_DARK = fg(94)             # Instrument ribs / scroll
C_BOW = fg(223)                  # Violin bow hair/stick
C_GOLD = fg(220, bold=True)      # Lanterns / buttons / notes
C_STAR = fg(228)                 # Twinkling lights
C_PINE = fg(29)                  # Winter pine / garland
C_STAGE = fg(137)                # Wooden stage edge

# Coat & scarf palettes for each of the 4 foxes
QUARTET_OUTFITS = [
    # Fox 1 (Violin I): Crimson coat, cream scarf
    {"coat": fg(160, bold=True), "scarf": fg(230, bold=True), "trim": fg(220)},
    # Fox 2 (Violin II): Forest green coat, red scarf
    {"coat": fg(28, bold=True), "scarf": fg(196, bold=True), "trim": fg(255)},
    # Fox 3 (Viola): Navy/cobalt coat, amber-gold scarf
    {"coat": fg(25, bold=True), "scarf": fg(214, bold=True), "trim": fg(223)},
    # Fox 4 (Cello): Plum/burgundy coat, icy-teal scarf
    {"coat": fg(90, bold=True), "scarf": fg(80, bold=True), "trim": fg(255)},
]

NOTES = ["♪", "♫", "♩", "♬"]
NOTE_COLORS = [fg(220, bold=True), fg(117, bold=True), fg(218, bold=True), fg(159, bold=True)]


class Cell(NamedTuple):
    ch: str
    color: str


class Canvas:
    """Fixed 60x18 character-and-color grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell(" ", "") for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.grid[y][x] = Cell(ch, color)

    def put_str(self, x: int, y: int, text: str, color: str = "", transparent: bool = True) -> None:
        """Place a string starting at (x, y)."""
        for i, ch in enumerate(text):
            if transparent and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def is_empty(self, x: int, y: int) -> bool:
        """Return True if cell (x, y) is untouched background."""
        if 0 <= x < self.width and 0 <= y < self.height:
            cell = self.grid[y][x]
            return cell.ch == " " and cell.color == ""
        return False

    def render(self) -> list[str]:
        """Render the grid into ANSI-colored lines (each <= width visible chars)."""
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            last_color = ""
            for cell in row:
                if cell.color != last_color:
                    parts.append(cell.color if cell.color else RESET)
                    last_color = cell.color
                parts.append(cell.ch)
            if last_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def draw_backdrop(canvas: Canvas, frame: int) -> None:
    """Draw the winter garland, twinkling lights, lanterns, and snowy stage."""
    # Row 0: Pine garland & twinkling fairy lights
    garland = "─" * WIDTH
    canvas.put_str(0, 0, garland, C_PINE, transparent=False)
    bulb_positions = [3, 9, 15, 21, 27, 33, 39, 45, 51, 57]
    for idx, bx in enumerate(bulb_positions):
        lit = (frame + idx) % 4 != 0
        if idx % 2 == 0:
            ch = "✦" if lit else "·"
            col = C_GOLD if lit else C_PINE
        else:
            ch = "●" if lit else "·"
            col = fg(196, bold=True) if (lit and idx % 4 == 1) else (C_ICE if lit else C_PINE)
        canvas.put(bx, 0, ch, col)

    # Row 1: Hanging light drops
    for idx, bx in enumerate(bulb_positions):
        if idx % 2 == 0:
            canvas.put(bx, 1, "·" if (frame + idx) % 3 == 0 else " ", C_STAR)

    # Warm glowing lanterns on left (x=0..2) and right (x=57..59)
    glow_ch = "✦" if frame % 4 < 2 else "☼"
    for lx in (0, 57):
        canvas.put_str(lx, 10, "╭─╮", C_WOOD_DARK)
        canvas.put(lx, 11, "│", C_WOOD_DARK)
        canvas.put(lx + 1, 11, glow_ch, C_GOLD)
        canvas.put(lx + 2, 11, "│", C_WOOD_DARK)
        canvas.put_str(lx, 12, "╰─╯", C_WOOD_DARK)
        canvas.put(lx + 1, 13, "│", C_WOOD_DARK)
        canvas.put_str(lx, 14, "─┴─", C_WOOD_DARK)

    # Row 14-16: Snowy wooden stage & snowdrifts
    canvas.put_str(0, 14, "═" * WIDTH, C_STAGE, transparent=False)
    drift_top = "  ~  *   ·  ~    ❄   ·   ~  *    ·   ~   ❄  ·   ~  *   ·    "
    drift_bot = "·   ❄   ~     *    ·   ~    *  ·   ❄    ~    ·   *   ~    ❄ "
    canvas.put_str(0, 15, drift_top[:WIDTH], C_SNOW, transparent=False)
    canvas.put_str(0, 16, drift_bot[:WIDTH], C_WHITE, transparent=False)

    # Row 17: Cozy caption
    caption = "♪ Winter Reverie — Fox String Quartet ♫  [Ctrl+C to exit]"
    pad = (WIDTH - len(caption)) // 2
    canvas.put_str(pad, 17, caption, C_ICE)


def draw_fox_head(canvas: Canvas, x: int, y: int, bob: int, blink: bool) -> None:
    """Draw a fox head with pointed ears, white cheeks, and black nose."""
    hy = y + bob
    # Connected pointed ears
    canvas.put_str(x + 2, hy, "/\\_/\\", C_FOX)
    # Upper head & eyes
    canvas.put(x + 1, hy + 1, "/", C_FOX)
    canvas.put(x + 2, hy + 1, " ", C_FOX)
    eye = "-" if blink else "o"
    canvas.put(x + 3, hy + 1, eye, C_EYE)
    canvas.put(x + 4, hy + 1, " ", C_FOX)
    canvas.put(x + 5, hy + 1, eye, C_EYE)
    canvas.put(x + 6, hy + 1, " ", C_FOX)
    canvas.put(x + 7, hy + 1, "\\", C_FOX)
    # Cheeks & snout
    canvas.put(x + 1, hy + 2, "(", C_WHITE)
    canvas.put(x + 2, hy + 2, ">", C_WHITE)
    canvas.put(x + 3, hy + 2, " ", C_WHITE)
    canvas.put(x + 4, hy + 2, "▼", C_EYE)
    canvas.put(x + 5, hy + 2, " ", C_WHITE)
    canvas.put(x + 6, hy + 2, "<", C_WHITE)
    canvas.put(x + 7, hy + 2, ")", C_WHITE)


def draw_tail(canvas: Canvas, x: int, y: int, sway: int) -> None:
    """Draw a bushy orange fox tail with a white tip."""
    ty = y + 6
    if sway == 0:
        canvas.put_str(x - 1, ty, "╭", C_FOX)
        canvas.put(x - 2, ty + 1, "╭", C_WHITE)
        canvas.put(x - 1, ty + 1, "╯", C_FOX)
    else:
        canvas.put_str(x - 2, ty, "╭", C_WHITE)
        canvas.put(x - 1, ty, "─", C_FOX)
        canvas.put(x - 1, ty + 1, "╯", C_FOX)


def draw_violinist(
    canvas: Canvas,
    x: int,
    y: int,
    outfit: dict[str, str],
    frame: int,
    phase: int,
    is_viola: bool = False,
) -> None:
    """Draw a fox in a winter coat playing violin or viola."""
    bob = 1 if ((frame + phase) % 8 in (3, 4)) else 0
    blink = (frame + phase * 3) % 23 == 0
    sway = 1 if ((frame + phase) % 6 < 3) else 0

    draw_tail(canvas, x, y, sway)
    draw_fox_head(canvas, x, y, bob, blink)

    coat = outfit["coat"]
    scarf = outfit["scarf"]
    trim = outfit["trim"]

    # Scarf (row y+3)
    canvas.put_str(x + 1, y + 3, "╭", coat)
    canvas.put_str(x + 2, y + 3, "═════", scarf)
    canvas.put_str(x + 7, y + 3, "╮", coat)

    # Coat torso + hanging scarf end (rows y+4..y+6)
    canvas.put(x + 1, y + 4, "│", coat)
    canvas.put(x + 2, y + 4, "│", scarf)
    canvas.put(x + 4, y + 4, "●", trim)
    canvas.put(x + 7, y + 4, "│", coat)

    canvas.put(x + 1, y + 5, "│", coat)
    canvas.put(x + 4, y + 5, "●", trim)
    canvas.put(x + 7, y + 5, "│", coat)

    canvas.put_str(x + 1, y + 6, "╰─┬─┬─╯", coat)

    # Boots (rows y+7..y+8)
    canvas.put(x + 3, y + 7, "│", C_EYE)
    canvas.put(x + 5, y + 7, "│", C_EYE)
    canvas.put_str(x + 2, y + 8, "▄█", C_EYE)
    canvas.put_str(x + 5, y + 8, "█▄", C_EYE)

    # Violin / Viola held on right shoulder (cols x+7..x+10)
    vx = x + 7
    vy = y + 3 + (1 if bob else 0)
    body_ch = "▓" if is_viola else "▒"
    canvas.put(vx + 1, vy, "╮", C_WOOD_DARK)  # scroll
    canvas.put_str(vx, vy + 1, "╭─╮", C_WOOD)
    canvas.put(vx, vy + 2, "│", C_WOOD)
    canvas.put(vx + 1, vy + 2, body_ch, C_WOOD_DARK)
    canvas.put(vx + 2, vy + 2, "│", C_WOOD)
    canvas.put_str(vx, vy + 3, "╰─╯", C_WOOD)

    # Animated bow (stays within x+6..x+9)
    bow_step = (frame + phase) % 4
    if bow_step in (0, 1):
        canvas.put(vx - 1, vy + 2, "╱", C_BOW)
        canvas.put(vx, vy + 1, "╱", C_BOW)
    else:
        canvas.put_str(vx - 1, vy + 2, "───", C_BOW)


def draw_cellist(
    canvas: Canvas,
    x: int,
    y: int,
    outfit: dict[str, str],
    frame: int,
) -> None:
    """Draw the fourth fox in a winter coat playing the cello."""
    bob = 1 if (frame % 8 in (4, 5)) else 0
    blink = (frame + 7) % 25 == 0
    sway = 1 if (frame % 6 >= 3) else 0

    draw_tail(canvas, x, y, sway)
    draw_fox_head(canvas, x, y, bob, blink)

    coat = outfit["coat"]
    scarf = outfit["scarf"]
    trim = outfit["trim"]

    # Scarf & coat
    canvas.put(x + 1, y + 3, "╭", coat)
    canvas.put_str(x + 2, y + 3, "═════", scarf)
    canvas.put(x + 7, y + 3, "╮", coat)

    canvas.put(x + 1, y + 4, "│", coat)
    canvas.put(x + 2, y + 4, "│", scarf)
    canvas.put(x + 4, y + 4, "●", trim)
    canvas.put(x + 7, y + 4, "│", coat)

    canvas.put(x + 1, y + 5, "│", coat)
    canvas.put(x + 4, y + 5, "●", trim)
    canvas.put(x + 7, y + 5, "│", coat)

    canvas.put_str(x + 1, y + 6, "╰─┬─┬─╯", coat)
    canvas.put(x + 3, y + 7, "│", C_EYE)
    canvas.put(x + 5, y + 7, "│", C_EYE)
    canvas.put_str(x + 2, y + 8, "▄█", C_EYE)
    canvas.put_str(x + 5, y + 8, "█▄", C_EYE)

    # Cello standing on endpin (cols x+7..x+10, rows y+1..y+8)
    cx = x + 7
    canvas.put_str(cx + 1, y + 1, "╭╮", C_WOOD_DARK)  # scroll
    canvas.put_str(cx + 1, y + 2, "││", C_WOOD_DARK)  # neck
    canvas.put_str(cx, y + 3, "╭┴┴╮", C_WOOD)         # upper bout
    canvas.put(cx, y + 4, "│", C_WOOD)
    canvas.put_str(cx + 1, y + 4, "▓▓", C_WOOD_DARK)
    canvas.put(cx + 3, y + 4, "│", C_WOOD)
    canvas.put(cx, y + 5, "│", C_WOOD)
    canvas.put_str(cx + 1, y + 5, "▓▓", C_WOOD_DARK)
    canvas.put(cx + 3, y + 5, "│", C_WOOD)
    canvas.put_str(cx, y + 6, "╰─┬╯", C_WOOD)         # lower bout
    canvas.put(cx + 2, y + 7, "│", C_WHITE)           # endpin
    canvas.put(cx + 2, y + 8, "┴", C_WHITE)

    # Animated cello bow sweeping horizontally
    bow_shift = 0 if (frame % 4 < 2) else 1
    canvas.put_str(cx - 2 + bow_shift, y + 5, "─────", C_BOW)


def draw_music_stands(canvas: Canvas) -> None:
    """Draw a slender sheet-music stand in the center."""
    sx = 28
    canvas.put_str(sx, 11, "┌┐", C_WHITE)
    canvas.put(sx, 12, "│", C_WOOD_DARK)
    canvas.put(sx, 13, "┴", C_WOOD_DARK)


def draw_notes(canvas: Canvas, frame: int) -> None:
    """Draw floating musical notes rising above the instruments."""
    emitters = [12, 24, 36, 50]
    for idx, ex in enumerate(emitters):
        for n in range(2):
            age = (frame + idx * 3 + n * 4) % 8
            ny = 5 - (age // 2)
            nx = ex + ((age % 3) - 1)
            if 1 <= ny <= 4 and canvas.is_empty(nx, ny):
                note_ch = NOTES[(idx + n + frame // 4) % len(NOTES)]
                note_col = NOTE_COLORS[(idx + n) % len(NOTE_COLORS)]
                canvas.put(nx, ny, note_ch, note_col)


def draw_snow(canvas: Canvas, frame: int) -> None:
    """Draw gentle falling snowflakes in empty sky cells."""
    flakes = [
        (4, 0, "*"), (14, 2, "·"), (22, 1, "❄"), (30, 3, "·"),
        (38, 0, "*"), (47, 2, "·"), (54, 1, "❄"), (8, 4, "·"),
        (19, 5, "*"), (28, 2, "·"), (42, 4, "*"), (52, 5, "·"),
    ]
    for i, (sx, sy, ch) in enumerate(flakes):
        y = (sy + frame // 2 + (i % 3)) % 14
        x = (sx + ((frame // 3 + i) % 3) - 1) % WIDTH
        if y >= 1 and canvas.is_empty(x, y):
            canvas.put(x, y, ch, C_SNOW)


def render_frame(frame: int) -> list[str]:
    """Build and render a single 60x18 frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_backdrop(canvas, frame)
    draw_music_stands(canvas)

    # Four foxes in winter coats (spaced cleanly across 60 cols)
    draw_violinist(canvas, 5, 6, QUARTET_OUTFITS[0], frame, phase=0, is_viola=False)
    draw_violinist(canvas, 18, 6, QUARTET_OUTFITS[1], frame, phase=2, is_viola=False)
    draw_violinist(canvas, 31, 6, QUARTET_OUTFITS[2], frame, phase=1, is_viola=True)
    draw_cellist(canvas, 45, 6, QUARTET_OUTFITS[3], frame)

    draw_notes(canvas, frame)
    draw_snow(canvas, frame)
    return canvas.render()


def run_once(frame: int = 6) -> None:
    """Print one finished 60x18 picture in colour and exit."""
    lines = render_frame(frame)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 4.0) -> None:
    """Run the terminal animation until Ctrl+C."""
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_sigint)
    delay = 1.0 / fps
    frame = 0

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while running:
            lines = render_frame(frame)
            sys.stdout.write(HOME_CURSOR + "\n".join(lines))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="A string quartet of foxes in winter coats."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
