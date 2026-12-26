#!/usr/bin/env python3
"""Door 22: A choir of mice with a tiny conductor."""

from __future__ import annotations

import argparse
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes (16-color / bright standard codes for wide compatibility)
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

BROWN = "\033[33m"
GRAY = "\033[90m"

CAROL_LINES = [
    "♪ Squeak the herald angels sing ♪",
    "♫ We wish you a cheesy Christmas ♫",
    "♪ Silent night, cozy little night ♪",
    "♩ Deck the halls with holly & cheese ♩",
]

NOTE_GLYPHS = ["♪", "♫", "♩", "♬"]
NOTE_COLORS = [BRIGHT_YELLOW, BRIGHT_CYAN, BRIGHT_MAGENTA, BRIGHT_GREEN]

# Choir layout: (x_center, y_top, scarf_color, phase_offset)
BACK_CHOIR = [
    (13, 3, BRIGHT_RED, 0),
    (24, 3, BRIGHT_GREEN, 1),
    (35, 3, BRIGHT_RED, 2),
    (46, 3, BRIGHT_GREEN, 3),
]

FRONT_CHOIR = [
    (18, 7, BRIGHT_GREEN, 0),
    (30, 7, BRIGHT_RED, 1),
    (42, 7, BRIGHT_GREEN, 2),
]


class Canvas:
    """Fixed-size 60x18 character and ANSI-color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Write text horizontally starting at (x, y), clipped to bounds."""
        if not (0 <= y < self.height):
            return
        for idx, ch in enumerate(text):
            cx = x + idx
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def render(self) -> str:
        """Render the buffer into ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            active_color = ""
            for x in range(self.width):
                color = self.colors[y][x]
                ch = self.chars[y][x]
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


def draw_frame_border(canvas: Canvas, frame: int) -> None:
    """Draw the advent door frame and festive header."""
    # Top border: 60 chars exact
    canvas.put(0, 0, "╭", YELLOW)
    canvas.put(1, 0, "─" * (WIDTH - 2), YELLOW)
    canvas.put(WIDTH - 1, 0, "╮", YELLOW)

    canvas.put(2, 0, "[22]", BRIGHT_RED + BOLD)
    star_l = "✦" if frame % 2 == 0 else "★"
    star_r = "★" if frame % 2 == 0 else "✦"
    canvas.put(18, 0, f"{star_l}  The Mouse Choir  {star_r}", BRIGHT_YELLOW + BOLD)
    canvas.put(51, 0, "[♪ ♫]", BRIGHT_CYAN)

    for y in range(1, HEIGHT - 1):
        canvas.put(0, y, "│", YELLOW)
        canvas.put(WIDTH - 1, y, "│", YELLOW)

    canvas.put(0, HEIGHT - 1, "╰", YELLOW)
    canvas.put(1, HEIGHT - 1, "─" * (WIDTH - 2), YELLOW)
    canvas.put(WIDTH - 1, HEIGHT - 1, "╯", YELLOW)


def draw_garland(canvas: Canvas, frame: int) -> None:
    """Draw a festive pine garland with twinkling lights across row 1."""
    light_colors = [BRIGHT_RED, BRIGHT_YELLOW, BRIGHT_CYAN, BRIGHT_MAGENTA]
    for x in range(2, WIDTH - 2):
        rel = (x - 2) % 6
        if rel == 0:
            color = light_colors[(x // 6 + frame) % len(light_colors)]
            glyph = "*" if (x + frame) % 2 == 0 else "•"
            canvas.put(x, 1, glyph, color + BOLD)
        elif rel in (1, 5):
            canvas.put(x, 1, "~", GREEN)
        elif rel in (2, 4):
            canvas.put(x, 1, "^", BRIGHT_GREEN)
        else:
            canvas.put(x, 1, "~", GREEN)


def draw_floating_notes(canvas: Canvas, frame: int) -> None:
    """Draw animated musical notes rising from the choir."""
    sources = [12, 20, 29, 38, 47]
    for i, base_x in enumerate(sources):
        # Cycle y through rows 2..3 or 1..2
        step = (frame + i * 2) % 6
        y = 2 - (step // 3)
        if y == 1:
            # Don't overwrite garland lights; place in row 2 with gentle sway
            y = 2
        sway = -1 if (step % 2 == 0) else 1
        x = base_x + sway
        glyph = NOTE_GLYPHS[(i + frame // 2) % len(NOTE_GLYPHS)]
        color = NOTE_COLORS[(i + frame) % len(NOTE_COLORS)]
        if 2 <= x <= WIDTH - 4 and y == 2:
            canvas.put(x, y, glyph, color + BOLD)

    # Extra high note on row 2, offset from base sources
    extra_x = 15 + ((frame * 3) % 28)
    if all(abs(extra_x - sx) > 2 for sx in sources):
        canvas.put(extra_x, 2, NOTE_GLYPHS[frame % len(NOTE_GLYPHS)], BRIGHT_YELLOW)


def draw_mouse(
    canvas: Canvas,
    cx: int,
    top_y: int,
    scarf_color: str,
    singing_state: int,
) -> None:
    """Draw a 3-row choir mouse centered at cx."""
    # Ears
    canvas.put(cx - 2, top_y, "()_()", WHITE)

    # Face with singing mouth
    mouths = ["o", "0", "▽", "o"]
    mouth = mouths[singing_state % len(mouths)]
    canvas.put(cx - 2, top_y + 1, "(", WHITE)
    canvas.put(cx - 1, top_y + 1, "•", BRIGHT_WHITE)
    canvas.put(cx, top_y + 1, mouth, BRIGHT_RED)
    canvas.put(cx + 1, top_y + 1, "•", BRIGHT_WHITE)
    canvas.put(cx + 2, top_y + 1, ")", WHITE)

    # Body, scarf, and carol book
    canvas.put(cx - 3, top_y + 2, "~", GRAY)  # little tail
    canvas.put(cx - 2, top_y + 2, "/", scarf_color)
    canvas.put(cx - 1, top_y + 2, "[", BRIGHT_RED)
    canvas.put(cx, top_y + 2, "♪" if singing_state % 2 == 0 else "♫", BRIGHT_YELLOW)
    canvas.put(cx + 1, top_y + 2, "]", BRIGHT_RED)
    canvas.put(cx + 2, top_y + 2, "\\", scarf_color)


def draw_choir(canvas: Canvas, frame: int) -> None:
    """Draw both rows of the mouse choir and their wooden risers."""
    beat = frame % 4
    # Back row
    for cx, y, scarf, offset in BACK_CHOIR:
        singing_state = (frame + offset + beat) % 4
        draw_mouse(canvas, cx, y, scarf, singing_state)

    # Upper wooden riser (row 6)
    canvas.put(8, 6, "┌" + "─" * 42 + "┐", BROWN)

    # Front row
    for cx, y, scarf, offset in FRONT_CHOIR:
        singing_state = (frame + offset + 1) % 4
        draw_mouse(canvas, cx, y, scarf, singing_state)

    # Lower stage edge (row 10)
    canvas.put(4, 10, "═" * 52, BROWN + BOLD)


def draw_candle(canvas: Canvas, x: int, base_y: int, frame: int) -> None:
    """Draw a warm flickering candle at (x, base_y)."""
    flames = ["(", ")", "^", "*"]
    flame = flames[frame % len(flames)]
    flame_color = BRIGHT_YELLOW if frame % 2 == 0 else BRIGHT_RED
    canvas.put(x + 1, base_y - 3, flame, flame_color + BOLD)
    canvas.put(x, base_y - 2, "┌─┐", BRIGHT_WHITE)
    canvas.put(x, base_y - 1, "│░│", RED)
    canvas.put(x, base_y, "═╩═", YELLOW + BOLD)


def draw_conductor(canvas: Canvas, frame: int) -> None:
    """Draw the tiny conductor mouse on a podium with a music stand."""
    cx = 30
    beat = frame % 4

    # Music stand to the left of the conductor
    canvas.put(cx - 8, 12, "╭─╮", CYAN)
    canvas.put(cx - 8, 13, "│♪│", BRIGHT_WHITE)
    canvas.put(cx - 8, 14, "═╤═", BROWN)
    canvas.put(cx - 7, 15, "│", GRAY)

    # Tiny conductor mouse (ears, head, tuxedo with red bow tie, tail)
    canvas.put(cx - 2, 11, "()_()", BRIGHT_WHITE)
    canvas.put(cx - 2, 12, "(·_·)", WHITE)
    canvas.put(cx - 2, 13, "╭/▾\\╮", GRAY + BOLD)
    canvas.put(cx, 13, "▾", BRIGHT_RED)
    canvas.put(cx + 3, 13, "~", GRAY)

    # Animated baton
    if beat == 0:
        canvas.put(cx + 3, 12, "/✧", BRIGHT_YELLOW + BOLD)
    elif beat == 1:
        canvas.put(cx + 3, 12, "─✧", BRIGHT_YELLOW + BOLD)
    elif beat == 2:
        canvas.put(cx - 4, 12, "✧\\", BRIGHT_YELLOW + BOLD)
    else:
        canvas.put(cx + 3, 11, "\\✧", BRIGHT_YELLOW + BOLD)

    # Podium
    canvas.put(cx - 3, 14, "╭─────╮", BROWN + BOLD)
    canvas.put(cx - 3, 15, "│ ♫♪♫ │", YELLOW)


def draw_carol_banner(canvas: Canvas, frame: int) -> None:
    """Draw the current mouse carol lyric along row 16."""
    lyric = CAROL_LINES[(frame // 8) % len(CAROL_LINES)]
    x = max(2, (WIDTH - len(lyric)) // 2)
    canvas.put(x, 16, lyric, BRIGHT_CYAN)


def render_frame(frame: int = 0) -> str:
    """Build and render one 60x18 frame of the mouse choir."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_frame_border(canvas, frame)
    draw_garland(canvas, frame)
    draw_floating_notes(canvas, frame)
    draw_choir(canvas, frame)
    draw_candle(canvas, 6, 15, frame)
    draw_candle(canvas, 51, 15, frame + 1)
    draw_conductor(canvas, frame)
    draw_carol_banner(canvas, frame)
    return canvas.render()


def run_animation(delay: float = 0.22) -> None:
    """Run the continuous choir animation until Ctrl+C."""
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    frame = 0
    try:
        while True:
            sys.stdout.write("\033[H" + render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"{RESET}\033[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="A choir of mice with a tiny conductor.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_frame(0) + "\n")
        sys.stdout.flush()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
