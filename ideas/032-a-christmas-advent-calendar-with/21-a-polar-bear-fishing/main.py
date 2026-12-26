"""Day 21: A polar bear fishing for a star."""

from __future__ import annotations

import argparse
import sys
import time
from typing import TextIO

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
BOLD = "\033[1m"
DIM_BLUE = "\033[34m"
BRIGHT_BLUE = "\033[94m"
CYAN = "\033[36m"
BRIGHT_CYAN = "\033[96m"
WHITE = "\033[97m"
GRAY = "\033[90m"
YELLOW = "\033[33m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_MAGENTA = "\033[95m"

WATER_ROW = 10
ICE_START_COL = 38

# Static sky stars: (row, col, phase_offset, chars)
SKY_STARS = [
    (1, 5, 0, ("✦", "·")),
    (1, 13, 2, ("·", "+")),
    (1, 31, 4, ("✦", "*")),
    (1, 45, 1, ("·", "✦")),
    (1, 54, 3, ("*", "·")),
    (2, 9, 3, ("*", "·")),
    (2, 22, 1, ("·", "+")),
    (2, 37, 5, ("✦", "·")),
    (2, 50, 2, ("·", "*")),
    (3, 4, 4, ("·", "*")),
    (3, 17, 0, ("·", "✦")),
    (3, 56, 1, ("✦", "·")),
    (5, 7, 2, ("·", "+")),
    (6, 14, 5, ("*", "·")),
    (8, 5, 1, ("*", "·")),
]

# Deterministic snowflurry tracks: (col_base, row_offset, speed)
SNOW_FLAKES = [
    (3, 0, 1),
    (11, 4, 1),
    (19, 2, 1),
    (27, 6, 1),
    (34, 1, 1),
    (41, 5, 1),
    (49, 3, 1),
    (55, 7, 1),
]

TOTAL_FRAMES = 36


class Canvas:
    """Fixed-size 60x18 character and ANSI-colour buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def set(self, row: int, col: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI colour if in bounds."""
        if 0 <= row < self.height and 0 <= col < self.width and ch:
            self.chars[row][col] = ch[0]
            self.colors[row][col] = color

    def draw_text(self, row: int, col: int, text: str, color: str = "") -> None:
        """Draw a string horizontally starting at (row, col)."""
        for idx, ch in enumerate(text):
            self.set(row, col + idx, ch, color)

    def render(self) -> str:
        """Render the buffer into ANSI-coloured lines."""
        lines: list[str] = []
        for r in range(self.height):
            parts: list[str] = []
            active_color = ""
            for c in range(self.width):
                color = self.colors[r][c]
                ch = self.chars[r][c]
                if color != active_color:
                    if active_color:
                        parts.append(RESET)
                    if color:
                        parts.append(color)
                    active_color = color
                parts.append(ch)
            if active_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def star_row_for_frame(frame: int) -> int:
    """Compute the vertical position of the hooked star for a given frame."""
    phase = frame % TOTAL_FRAMES
    if phase < 10:
        # Deep in the water, bobbing gently
        return 14 + (1 if phase % 4 >= 2 else 0)
    if phase < 16:
        # Tugged upward toward the surface
        return 14 - (phase - 10) // 2
    if phase < 24:
        # Reeled out of the water, hovering above the ripples
        progress = phase - 16
        return max(7, 11 - progress // 2)
    if phase < 30:
        # Sparkling high above the water
        return 7 + (1 if phase % 2 else 0)
    # Gently lowering back into the water
    return 8 + (phase - 30)


def _draw_sky(canvas: Canvas, frame: int) -> None:
    # Faint aurora shimmer across top rows
    for c in range(20, 44):
        wave = (c + frame) % 12
        if wave in (0, 1, 2):
            canvas.set(1, c, "~", BRIGHT_GREEN if wave == 1 else CYAN)
        elif wave in (5, 6):
            canvas.set(2, c, "·", BRIGHT_MAGENTA if wave == 5 else BRIGHT_CYAN)

    # Twinkling stars
    for r, c, offset, glyphs in SKY_STARS:
        glyph = glyphs[(frame + offset) // 3 % len(glyphs)]
        color = BRIGHT_YELLOW if glyph == "✦" else (WHITE if glyph == "*" else CYAN)
        canvas.set(r, c, glyph, color)

    # Drifting snow above waterline
    for col_base, row_off, speed in SNOW_FLAKES:
        r = 1 + (row_off + frame * speed) % (WATER_ROW - 1)
        c = 1 + (col_base + (frame // 3)) % (WIDTH - 2)
        if canvas.chars[r][c] == " ":
            canvas.set(r, c, "·", WHITE)

    # Crescent moon on upper left (drawn after snow so it stays crisp)
    canvas.draw_text(2, 11, "╭─", BRIGHT_YELLOW)
    canvas.set(2, 13, " ", "")
    canvas.draw_text(3, 11, "╰─", BRIGHT_YELLOW)
    canvas.set(3, 13, " ", "")


def _draw_water_and_ice(canvas: Canvas, frame: int, star_row: int) -> None:
    # Water surface ripples
    for c in range(1, ICE_START_COL):
        wave_idx = (c + frame) % 6
        if wave_idx in (0, 1):
            ch = "≈"
            color = BRIGHT_CYAN
        elif wave_idx in (2, 4):
            ch = "~"
            color = BRIGHT_BLUE
        else:
            ch = "─"
            color = DIM_BLUE
        canvas.set(WATER_ROW, c, ch, color)

    # Deep water reflections & ripples
    for r in range(WATER_ROW + 1, HEIGHT - 1):
        for c in range(1, ICE_START_COL):
            if (r * 7 + c + frame) % 13 == 0:
                canvas.set(r, c, "~", DIM_BLUE)
            elif (r * 5 + c - frame) % 19 == 0:
                canvas.set(r, c, "·", BRIGHT_BLUE)

    # Golden reflection in water when star is above or near surface
    if star_row <= WATER_ROW + 2:
        reflect_col = 23
        for idx, r in enumerate(range(WATER_ROW + 1, HEIGHT - 2)):
            span = 2 if idx < 2 else 1
            for dc in range(-span, span + 1):
                col = reflect_col + dc
                if 1 <= col < ICE_START_COL:
                    if dc == 0 and (idx + frame) % 2 == 0:
                        canvas.set(r, col, "✦", BRIGHT_YELLOW)
                    else:
                        canvas.set(r, col, "~" if abs(dc) < span else "·", YELLOW)

    # Snowy ice shelf on the right
    for c in range(ICE_START_COL, WIDTH - 1):
        canvas.set(WATER_ROW, c, "▄" if c == ICE_START_COL else "█", WHITE)

    edge_shades = ["▀", "▓", "▒", "░", "▀", "▀"]
    for idx, r in enumerate(range(WATER_ROW + 1, HEIGHT - 1)):
        edge_col = ICE_START_COL + idx
        if edge_col < WIDTH - 1:
            canvas.set(r, edge_col, edge_shades[idx % len(edge_shades)], BRIGHT_CYAN)
        for c in range(edge_col + 1, WIDTH - 1):
            canvas.set(r, c, "█", WHITE if r == WATER_ROW + 1 else BRIGHT_CYAN)


def _draw_polar_bear(canvas: Canvas, happy: bool) -> None:
    # Cute polar bear sitting on the ice shelf facing left
    canvas.draw_text(4, 46, "╭─╮ ╭─╮", WHITE)
    if happy:
        canvas.draw_text(5, 45, "( ^   ^ )", WHITE)
    else:
        canvas.draw_text(5, 45, "( •   • )", WHITE)
    canvas.draw_text(6, 45, "╰───▼───╯", WHITE)
    canvas.set(6, 49, "▼", GRAY)

    # Cozy red Christmas scarf
    canvas.draw_text(7, 45, "╭─▓▓▓▓▓─╮", BRIGHT_RED)
    canvas.set(7, 45, "╭", WHITE)
    canvas.set(7, 53, "╮", WHITE)

    # Body and paws
    canvas.draw_text(8, 44, "╱  █████  ╲", WHITE)
    canvas.draw_text(9, 43, "╰──▄█████▄──╯", WHITE)


def _draw_rod_and_star(canvas: Canvas, frame: int, star_row: int) -> None:
    # Fishing rod arching from bear's left paw to (row 3 or 4, col 23)
    bend = 1 if star_row < 11 else 0
    tip_row = 3 + bend
    tip_col = 23

    canvas.set(tip_row, tip_col, "╭", YELLOW)
    canvas.draw_text(tip_row, tip_col + 1, "───────────────", YELLOW)
    canvas.set(tip_row, tip_col + 16, "╮", YELLOW)

    if bend == 0:
        canvas.set(4, 40, "╲", YELLOW)
        canvas.set(5, 41, "╲", YELLOW)
        canvas.set(6, 42, "╲", YELLOW)
        canvas.set(7, 43, "╲", YELLOW)
        canvas.set(8, 43, "╰", YELLOW)
    else:
        canvas.set(5, 40, "╲", YELLOW)
        canvas.set(6, 41, "╲", YELLOW)
        canvas.set(7, 42, "╲", YELLOW)
        canvas.draw_text(8, 43, "╰", YELLOW)

    # Fishing line from rod tip down to the star
    for r in range(tip_row + 1, star_row):
        ch = "│" if r != WATER_ROW else "┼"
        color = BRIGHT_CYAN if r >= WATER_ROW else WHITE
        canvas.set(r, tip_col, ch, color)

    # Glowing golden star on the hook
    canvas.set(star_row, tip_col, "★", BOLD + BRIGHT_YELLOW)

    # Sparkles around the star
    sparkle_glyph = "✦" if frame % 2 == 0 else "+"
    for dr, dc in ((0, -2), (0, 2), (-1, -1), (-1, 1), (1, 0)):
        sr, sc = star_row + dr, tip_col + dc
        if 1 <= sr < HEIGHT - 1 and 1 <= sc < ICE_START_COL:
            canvas.set(sr, sc, sparkle_glyph if dr == 0 else "·", BRIGHT_YELLOW)

    # Water splash when star breaks the surface
    if WATER_ROW - 1 <= star_row <= WATER_ROW + 1:
        canvas.set(WATER_ROW, tip_col - 1, "*", BRIGHT_CYAN)
        canvas.set(WATER_ROW, tip_col + 1, "*", BRIGHT_CYAN)


def _draw_frame_border(canvas: Canvas) -> None:
    top = "╭─ 21 " + "─" * (WIDTH - 7) + "╮"
    bottom = "╰" + "─" * (WIDTH - 2) + "╯"
    canvas.draw_text(0, 0, top, BRIGHT_CYAN)
    canvas.draw_text(0, 3, "21", BOLD + BRIGHT_YELLOW)
    canvas.draw_text(HEIGHT - 1, 0, bottom, BRIGHT_CYAN)
    for r in range(1, HEIGHT - 1):
        canvas.set(r, 0, "│", BRIGHT_CYAN)
        canvas.set(r, WIDTH - 1, "│", BRIGHT_CYAN)


def build_frame(frame: int) -> str:
    """Build one 60x18 ANSI-coloured frame for the given animation index."""
    canvas = Canvas()
    star_row = star_row_for_frame(frame)
    happy = star_row <= 9

    _draw_sky(canvas, frame)
    _draw_water_and_ice(canvas, frame, star_row)
    _draw_polar_bear(canvas, happy=happy)
    _draw_rod_and_star(canvas, frame, star_row)
    _draw_frame_border(canvas)
    return canvas.render()


def render_once() -> str:
    """Return the finished 60x18 picture in colour."""
    return build_frame(24)


def run_animation(
    stream: TextIO = sys.stdout,
    max_frames: int | None = None,
    frame_delay: float = 0.14,
) -> None:
    """Run the terminal animation until Ctrl+C or max_frames."""
    frame = 0
    try:
        stream.write("\033[?25l\033[2J")
        stream.flush()
        while max_frames is None or frame < max_frames:
            stream.write("\033[H" + build_frame(frame) + "\n")
            stream.flush()
            frame += 1
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        stream.write(RESET + "\033[?25h\n")
        stream.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for Day 21: polar bear fishing for a star."""
    parser = argparse.ArgumentParser(
        description="Day 21: A polar bear fishing for a star."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(render_once())
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
