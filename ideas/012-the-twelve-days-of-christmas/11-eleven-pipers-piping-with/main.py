#!/usr/bin/env python3
"""Eleven pipers piping, with notes in the air (60x18 ANSI scene)."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
NUM_PIPERS = 11

# ANSI colour codes
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[H\033[2J"
HOME_CURSOR = "\033[H"

BOLD_RED = "\033[1;31m"
BOLD_GREEN = "\033[1;32m"
BOLD_YELLOW = "\033[1;33m"
BOLD_BLUE = "\033[1;34m"
BOLD_MAGENTA = "\033[1;35m"
BOLD_CYAN = "\033[1;36m"
BOLD_WHITE = "\033[1;37m"
DIM_WHITE = "\033[2;37m"
DIM_CYAN = "\033[2;36m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
WHITE = "\033[37m"

NOTE_CHARS = ("♪", "♫", "♬", "♩")
NOTE_COLORS = (BOLD_YELLOW, BOLD_CYAN, BOLD_MAGENTA, BOLD_GREEN, BOLD_WHITE)
TUNIC_COLORS = (BOLD_RED, BOLD_GREEN)
HAT_COLORS = (BOLD_GREEN, BOLD_RED)

STARS = (
    (4, 2, 0),
    (11, 1, 3),
    (19, 3, 7),
    (27, 1, 2),
    (34, 2, 5),
    (43, 1, 1),
    (51, 3, 4),
    (56, 2, 6),
    (8, 5, 2),
    (23, 6, 8),
    (39, 5, 4),
    (48, 6, 9),
)


@dataclass
class Note:
    """A musical note rising from a piper's pipe."""

    piper_idx: int
    start_frame: int
    glyph: str
    color: str
    sway_phase: float


class Canvas:
    """Fixed-size 60x18 character + colour grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_text(self, x: int, y: int, text: str, color: str = "") -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                c = row_colors[x]
                if c != cur_color:
                    parts.append(RESET if c == "" else c)
                    cur_color = c
                parts.append(row_chars[x])
            if cur_color != "":
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def build_notes(frame: int) -> list[Note]:
    """Deterministically generate active musical notes for a given frame."""
    notes: list[Note] = []
    # Each piper emits a note every 5 frames, staggered across the 11 pipers.
    for tick in range(max(0, frame - 15), frame + 1):
        for p in range(NUM_PIPERS):
            if (tick + p * 2) % 5 == 0:
                age = frame - tick
                if 0 <= age <= 13:
                    glyph = NOTE_CHARS[(p + tick // 5) % len(NOTE_CHARS)]
                    color = NOTE_COLORS[(p + tick // 3) % len(NOTE_COLORS)]
                    notes.append(
                        Note(
                            piper_idx=p,
                            start_frame=tick,
                            glyph=glyph,
                            color=color,
                            sway_phase=(p * 0.75),
                        )
                    )
    return notes


def draw_frame_border(canvas: Canvas, frame: int) -> None:
    """Draw the festive 60x18 border and title/footer."""
    top_title = " ♪ 11th Day of Christmas: Eleven Pipers Piping ♪ "
    left_pad = (WIDTH - 2 - len(top_title)) // 2
    right_pad = WIDTH - 2 - len(top_title) - left_pad
    canvas.put(0, 0, "╔", BOLD_YELLOW)
    canvas.put_text(1, 0, "═" * left_pad, BOLD_YELLOW)
    canvas.put_text(1 + left_pad, 0, top_title, BOLD_WHITE)
    canvas.put_text(1 + left_pad + len(top_title), 0, "═" * right_pad, BOLD_YELLOW)
    canvas.put(WIDTH - 1, 0, "╗", BOLD_YELLOW)

    for y in range(1, HEIGHT - 1):
        canvas.put(0, y, "║", BOLD_YELLOW)
        canvas.put(WIDTH - 1, y, "║", BOLD_YELLOW)

    canvas.put(0, HEIGHT - 1, "╚", BOLD_YELLOW)
    canvas.put_text(1, HEIGHT - 1, "═" * (WIDTH - 2), BOLD_YELLOW)
    canvas.put(WIDTH - 1, HEIGHT - 1, "╝", BOLD_YELLOW)

    # Bottom status bar (row 16)
    beat_icons = ("♪", "♫", "♬", "♫")
    b1 = beat_icons[(frame // 2) % len(beat_icons)]
    b2 = beat_icons[(frame // 2 + 2) % len(beat_icons)]
    footer = f"  {b1}  Notes dancing in the winter air  •  Ctrl+C  {b2}  "
    fx = (WIDTH - len(footer)) // 2
    canvas.put_text(fx, HEIGHT - 2, footer, CYAN)
    canvas.put(fx + 2, HEIGHT - 2, b1, BOLD_YELLOW)
    canvas.put(fx + len(footer) - 3, HEIGHT - 2, b2, BOLD_MAGENTA)


def draw_sky(canvas: Canvas, frame: int) -> None:
    """Draw twinkling stars and gentle snow in the night sky (rows 1..8)."""
    for sx, sy, phase in STARS:
        cycle = (frame + phase) % 12
        if cycle < 3:
            canvas.put(sx, sy, "✦", BOLD_WHITE)
        elif cycle < 6:
            canvas.put(sx, sy, "*", BOLD_CYAN)
        elif cycle < 9:
            canvas.put(sx, sy, "·", DIM_WHITE)
        else:
            canvas.put(sx, sy, "❄", DIM_CYAN)


def draw_notes(canvas: Canvas, frame: int) -> None:
    """Draw musical notes floating upward from the 11 pipes."""
    for note in build_notes(frame):
        age = frame - note.start_frame
        # Pipe tip is at x = 2 + piper_idx * 5 + 4 = 6 + piper_idx * 5
        base_x = 6 + note.piper_idx * 5
        y = 8 - (age * 6) // 10
        sway = round(math.sin(age * 0.6 + note.sway_phase) * 1.4)
        x = max(1, min(WIDTH - 2, base_x + sway))

        if 1 <= y <= 8:
            if age == 0 and y + 1 <= 8:
                canvas.put(base_x, y + 1, "∘", DIM_CYAN)
            if age >= 12:
                canvas.put(x, y, "✦", BOLD_WHITE)
            else:
                canvas.put(x, y, note.glyph, note.color)


def draw_pipers(canvas: Canvas, frame: int) -> None:
    """Draw all 11 pipers piping across the snowy stage."""
    for i in range(NUM_PIPERS):
        px = 2 + i * 5
        bob = 1 if (frame + i) % 4 < 2 else 0
        step = (frame // 2 + i) % 2 == 0
        top_y = 10 - bob

        hat_col = HAT_COLORS[i % len(HAT_COLORS)]
        tunic_col = TUNIC_COLORS[i % len(TUNIC_COLORS)]

        # Hat with feather
        canvas.put_text(px, top_y, " ,▲. ", hat_col)
        canvas.put(px + 1, top_y, ",", BOLD_YELLOW)

        # Face
        eye = "•" if (frame + i * 3) % 19 != 0 else "-"
        canvas.put_text(px, top_y + 1, f" ({eye}) ", BOLD_WHITE)

        # Tunic + pipe pointing right
        puff = "~" if (frame + i * 2) % 6 < 2 else "═"
        canvas.put_text(px, top_y + 2, "/|", tunic_col)
        canvas.put_text(px + 2, top_y + 2, f"═╦{puff}", BOLD_YELLOW)

        # Marching legs
        legs = " / \\ " if step else " | | "
        canvas.put_text(px, top_y + 3, legs, WHITE)

        # Number label on the stage plinth (row 15)
        num_str = str(i + 1)
        nx = px + 2 if len(num_str) == 1 else px + 1
        canvas.put_text(nx, 15, num_str, BOLD_GREEN if i % 2 == 0 else BOLD_RED)


def draw_stage(canvas: Canvas, frame: int) -> None:
    """Draw the snowy stage floor on row 14."""
    for x in range(1, WIDTH - 1):
        if (x + frame // 4) % 10 == 0:
            canvas.put(x, 14, "❄", BOLD_CYAN)
        elif x % 5 == 0:
            canvas.put(x, 14, "▂", BOLD_WHITE)
        else:
            canvas.put(x, 14, "▁", CYAN)


def render_frame(frame: int) -> str:
    """Render a complete 60x18 frame as an ANSI string."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_frame_border(canvas, frame)
    draw_sky(canvas, frame)
    draw_notes(canvas, frame)
    draw_pipers(canvas, frame)
    draw_stage(canvas, frame)
    return canvas.render()


def run_animation(fps_delay: float = 0.11, max_frames: int | None = None) -> int:
    """Run the terminal animation until Ctrl+C (or max_frames)."""
    stop = False

    def _handle_sigint(signum: int, frame_obj: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.signal(signal.SIGINT, _handle_sigint)
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        frame = 0
        while not stop:
            if max_frames is not None and frame >= max_frames:
                break
            sys.stdout.write(HOME_CURSOR + render_frame(frame) + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(fps_delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Eleven pipers piping, with notes in the air."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 colour picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_frame(14) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
