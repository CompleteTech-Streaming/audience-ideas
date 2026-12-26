"""A choir of snowmen singing under a streetlamp."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_HOME = "\033[2J\033[H"
HOME = "\033[H"

# Standard 16-color ANSI foreground codes
BLACK = "\033[30m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

GRAY = "\033[90m"
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"


class Canvas:
    """Fixed-size character and ANSI-colour buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def set_char(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def draw_text(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a string horizontally starting at (x, y), skipping spaces if desired."""
        for idx, ch in enumerate(text):
            if ch != " ":
                self.set_char(x + idx, y, ch, color)

    def draw_solid(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a string horizontally including spaces (overwriting background)."""
        for idx, ch in enumerate(text):
            self.set_char(x + idx, y, ch, color)

    def render(self, use_color: bool = True) -> str:
        """Render the canvas to a multi-line string."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            if not use_color:
                lines.append("".join(row_chars))
                continue

            parts: list[str] = []
            current_color = ""
            for ch, col in zip(row_chars, row_colors):
                if col != current_color:
                    if current_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    current_color = col
                parts.append(ch)
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


@dataclass(frozen=True)
class SnowmanSpec:
    """Visual configuration for one choir snowman."""

    x: int
    base_y: int
    tall: bool
    hat_style: str  # "tophat", "beanie", "cap"
    hat_color: str
    scarf_color: str
    phase: int


CHOIR: tuple[SnowmanSpec, ...] = (
    SnowmanSpec(x=20, base_y=15, tall=True, hat_style="tophat", hat_color=GRAY, scarf_color=BRIGHT_RED, phase=0),
    SnowmanSpec(x=31, base_y=15, tall=False, hat_style="beanie", hat_color=BRIGHT_GREEN, scarf_color=BRIGHT_CYAN, phase=2),
    SnowmanSpec(x=41, base_y=15, tall=True, hat_style="cap", hat_color=BRIGHT_RED, scarf_color=BRIGHT_YELLOW, phase=4),
    SnowmanSpec(x=51, base_y=15, tall=False, hat_style="tophat", hat_color=BRIGHT_BLUE, scarf_color=BRIGHT_MAGENTA, phase=6),
)

STARS: tuple[tuple[int, int, int], ...] = (
    (2, 1, 0),
    (15, 0, 2),
    (23, 2, 1),
    (29, 0, 3),
    (36, 1, 0),
    (44, 0, 2),
    (52, 2, 1),
    (57, 1, 3),
)

LYRICS: tuple[str, ...] = (
    "Silent night, snowy night, all is calm, all is bright",
    "Frosty voices rise in song, under lamplight warm and strong",
    "Fa la la la la, la la la la, winter choir sings along",
)


def draw_sky_and_snow(canvas: Canvas, frame: int) -> None:
    """Draw twinkling stars and gently falling snowflakes."""
    for sx, sy, phase in STARS:
        tick = (frame + phase * 3) % 12
        if tick < 4:
            canvas.set_char(sx, sy, "*", BRIGHT_YELLOW)
        elif tick < 8:
            canvas.set_char(sx, sy, "+", WHITE)
        else:
            canvas.set_char(sx, sy, ".", GRAY)

    # Deterministic falling snowflakes across the sky
    for idx in range(18):
        seed_x = (idx * 17 + 5) % WIDTH
        speed = 1 if idx % 3 != 0 else 2
        y = (idx * 3 + (frame * speed) // 2) % 15
        sway = int(round(math.sin((frame + idx * 5) * 0.25)))
        x = (seed_x + sway) % WIDTH
        ch = "*" if idx % 4 == 0 else ("·" if idx % 2 == 0 else ".")
        col = BRIGHT_WHITE if idx % 3 == 0 else BRIGHT_CYAN
        canvas.set_char(x, y, ch, col)


def draw_streetlamp(canvas: Canvas, frame: int) -> None:
    """Draw a Victorian streetlamp on the left with a warm flickering glow."""
    lamp_x = 8
    flicker = (frame // 3) % 2

    # Warm outer halo around the lantern
    halo_color = BRIGHT_YELLOW if flicker == 0 else YELLOW
    halo_chars = (
        (lamp_x - 3, 2, "."),
        (lamp_x + 3, 2, "."),
        (lamp_x - 4, 3, "·"),
        (lamp_x + 4, 3, "·"),
        (lamp_x - 3, 4, "."),
        (lamp_x + 3, 4, "."),
    )
    for hx, hy, hch in halo_chars:
        canvas.set_char(hx, hy, hch, halo_color)

    # Warm light rays slanting toward the choir
    ray_color = YELLOW
    for dy, rx in ((4, 12), (5, 14), (6, 16), (7, 18)):
        if (frame + dy) % 3 != 0:
            canvas.set_char(rx, dy, "·", ray_color)

    # Lantern top & glass housing
    canvas.draw_text(lamp_x - 2, 1, "╭─▲─╮", GRAY)
    canvas.draw_text(lamp_x - 2, 2, "│", GRAY)
    canvas.draw_text(lamp_x - 1, 2, "░", YELLOW)
    canvas.set_char(lamp_x, 2, "☼", BRIGHT_YELLOW)
    canvas.draw_text(lamp_x + 1, 2, "░", YELLOW)
    canvas.draw_text(lamp_x + 2, 2, "│", GRAY)

    canvas.draw_text(lamp_x - 2, 3, "│", GRAY)
    canvas.draw_text(lamp_x - 1, 3, "▒*▒" if flicker == 0 else "░*░", BRIGHT_YELLOW)
    canvas.draw_text(lamp_x + 2, 3, "│", GRAY)

    canvas.draw_text(lamp_x - 2, 4, "╰─┬─╯", GRAY)

    # Post & base (drawn on top of snowbank)
    for py in range(5, 14):
        canvas.set_char(lamp_x, py, "│", GRAY)
    canvas.draw_text(lamp_x - 1, 14, "╔═╩═╗", GRAY)
    canvas.draw_text(lamp_x - 2, 15, "═╩═══╩═", GRAY)


def draw_ground(canvas: Canvas, frame: int) -> None:
    """Draw snowy ground, warm pool of lamplight, and carol lyrics."""
    for x in range(WIDTH):
        # Warm golden snow under the lamp, crisp white/cyan snow elsewhere
        if 2 <= x <= 17:
            col = BRIGHT_YELLOW if 4 <= x <= 12 else YELLOW
            ch = "▄"
        else:
            col = BRIGHT_WHITE if x % 4 != 0 else BRIGHT_CYAN
            ch = "▄" if (x % 7 != 0) else "▅"
        canvas.set_char(x, 15, ch, col)
        canvas.set_char(x, 16, "▓" if x > 17 else "▒", BRIGHT_CYAN if x > 17 else YELLOW)
        canvas.set_char(x, 17, " ", "")

    # Carol lyric line at the bottom row
    lyric_idx = (frame // 25) % len(LYRICS)
    text = f"♪ {LYRICS[lyric_idx]} ♪"
    if len(text) > WIDTH:
        text = text[:WIDTH]
    start_x = max(0, (WIDTH - len(text)) // 2)
    canvas.draw_text(start_x, 17, text, BRIGHT_CYAN)


def draw_snowman(canvas: Canvas, spec: SnowmanSpec, frame: int) -> None:
    """Draw one singing snowman with hat, scarf, songbook, and animated mouth."""
    x = spec.x
    by = spec.base_y
    bob = 1 if ((frame + spec.phase) % 8 in (2, 3)) else 0
    y_shift = -bob if spec.tall else 0

    # Mouth cycles through singing shapes
    mouths = ("o", "O", "o", "-")
    mouth = mouths[(frame + spec.phase) // 2 % len(mouths)]

    # Lower body
    if spec.tall:
        canvas.draw_solid(x - 3, by - 1, "(  *  )", BRIGHT_WHITE)
        canvas.draw_solid(x - 3, by - 2, "(  o  )", BRIGHT_WHITE)
        canvas.set_char(x, by - 1, "*", GRAY)
        canvas.set_char(x, by - 2, "o", GRAY)
        torso_y = by - 3
    else:
        canvas.draw_solid(x - 3, by - 1, "(  *  )", BRIGHT_WHITE)
        canvas.set_char(x, by - 1, "*", GRAY)
        torso_y = by - 2

    # Middle torso & arms holding a songbook
    canvas.draw_solid(x - 2, torso_y + y_shift, "( o )", BRIGHT_WHITE)
    canvas.set_char(x, torso_y + y_shift, "o", GRAY)
    # Left & right arms + open songbook
    canvas.set_char(x - 3, torso_y + y_shift, "/", BRIGHT_YELLOW)
    canvas.draw_text(x + 3, torso_y + y_shift, "[♪]", BRIGHT_YELLOW)

    # Scarf
    scarf_y = torso_y - 1 + y_shift
    flutter = "~" if (frame + spec.phase) % 4 < 2 else "-"
    canvas.draw_solid(x - 2, scarf_y, "═════", spec.scarf_color)
    canvas.set_char(x + 3, scarf_y, flutter, spec.scarf_color)

    # Head
    head_y = scarf_y - 1
    canvas.draw_solid(x - 2, head_y, f"(•{mouth}•)", BRIGHT_WHITE)
    canvas.set_char(x - 1, head_y, "•", BLUE)
    canvas.set_char(x, head_y, mouth, BRIGHT_RED)
    canvas.set_char(x + 1, head_y, "•", BLUE)

    # Hat
    hat_y = head_y - 1
    if spec.hat_style == "tophat":
        canvas.draw_text(x - 2, hat_y, "▄███▄", spec.hat_color)
        canvas.draw_text(x - 1, hat_y - 1, "███", spec.hat_color)
    elif spec.hat_style == "beanie":
        canvas.draw_text(x - 2, hat_y, "╭───╮", spec.hat_color)
        canvas.set_char(x, hat_y - 1, "*", BRIGHT_WHITE)
    else:
        canvas.draw_text(x - 2, hat_y, "╭─▄─╮", spec.hat_color)
        canvas.set_char(x, hat_y - 1, "o", BRIGHT_WHITE)


def draw_notes(canvas: Canvas, frame: int) -> None:
    """Draw rising musical notes above the snowmen choir."""
    note_specs = (
        (20, 7, 0, "♪", BRIGHT_YELLOW),
        (26, 6, 3, "♫", BRIGHT_CYAN),
        (31, 7, 1, "♪", BRIGHT_MAGENTA),
        (37, 5, 4, "♫", BRIGHT_GREEN),
        (42, 7, 2, "♪", BRIGHT_YELLOW),
        (51, 6, 5, "♫", BRIGHT_CYAN),
    )
    for base_x, base_y, phase, ch, col in note_specs:
        step = (frame + phase * 2) % 6
        ny = base_y - (step // 2)
        nx = base_x + (1 if step % 3 == 0 else 0)
        canvas.set_char(nx, ny, ch, col)


def render_frame(frame: int, use_color: bool = True) -> str:
    """Render a single 60x18 frame of the snowman choir."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_snow(canvas, frame)
    draw_ground(canvas, frame)
    draw_streetlamp(canvas, frame)
    for spec in CHOIR:
        draw_snowman(canvas, spec, frame)
    draw_notes(canvas, frame)
    return canvas.render(use_color=use_color)


def run_animation(fps: float = 8.0) -> int:
    """Run the terminal animation until interrupted with Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    previous_handler = signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / max(fps, 1.0)
    frame = 0
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        while not stop:
            sys.stdout.write(HOME + render_frame(frame, use_color=True))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A choir of snowmen singing under a streetlamp."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the snowman choir terminal program."""
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_frame(12, use_color=True) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
