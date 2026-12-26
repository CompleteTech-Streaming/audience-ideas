"""Inside Santa's workshop: A sleigh being polished until it shines."""

from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI escape codes
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

RED_DIM = "\x1b[2;31m"
RED = "\x1b[31m"
RED_BRIGHT = "\x1b[1;91m"
GREEN = "\x1b[32m"
GREEN_BRIGHT = "\x1b[1;92m"
YELLOW = "\x1b[33m"
YELLOW_BRIGHT = "\x1b[1;93m"
CYAN = "\x1b[36m"
CYAN_BRIGHT = "\x1b[1;96m"
WHITE_BRIGHT = "\x1b[1;97m"
GRAY = "\x1b[90m"
BLUE_DIM = "\x1b[2;34m"

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


@dataclass
class Cell:
    """A single terminal cell with a character and an optional ANSI style."""

    ch: str = " "
    style: str = ""


class Canvas:
    """Fixed-size 60x18 character canvas with ANSI colour support."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.grid[y][x] = Cell(ch[0], style)

    def write(self, x: int, y: int, text: str, style: str = "") -> None:
        """Write a string horizontally starting at (x, y)."""
        for idx, ch in enumerate(text):
            self.put(x + idx, y, ch, style)

    def render(self) -> str:
        """Render the canvas to a multi-line ANSI string."""
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            current_style = ""
            for cell in row:
                if cell.style != current_style:
                    if current_style:
                        parts.append(RESET)
                    if cell.style:
                        parts.append(cell.style)
                    current_style = cell.style
                parts.append(cell.ch)
            if current_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


# Sleigh body columns that get polished (x from 12 to 36 inclusive)
SLEIGH_POLISH_START = 12
SLEIGH_POLISH_END = 36
SLEIGH_POLISH_SPAN = SLEIGH_POLISH_END - SLEIGH_POLISH_START + 1

# Sparkle positions around the sleigh when gleaming
SPARKLE_COORDS: list[tuple[int, int, str]] = [
    (9, 6, "✦"),
    (20, 5, "✧"),
    (34, 5, "✦"),
    (42, 7, "*"),
    (8, 10, "✧"),
    (24, 11, "✦"),
    (18, 6, "·"),
    (40, 10, "✦"),
]


def _draw_workshop_frame(canvas: Canvas, frame: int) -> None:
    """Draw the outer workshop border, window, garland, and wax shelf."""
    # Outer box
    canvas.write(0, 0, "╭" + "─" * (WIDTH - 2) + "╮", YELLOW)
    for y in range(1, HEIGHT - 1):
        canvas.put(0, y, "│", YELLOW)
        canvas.put(WIDTH - 1, y, "│", YELLOW)
    canvas.write(0, HEIGHT - 1, "╰" + "─" * (WIDTH - 2) + "╯", YELLOW)

    # Header banner
    title = "Santa's Workshop ── Sleigh Polishing Bay"
    canvas.write(10, 1, title, WHITE_BRIGHT)
    twinkle = "✦" if (frame // 3) % 2 == 0 else "✧"
    canvas.put(8, 1, twinkle, YELLOW_BRIGHT)
    canvas.put(51, 1, twinkle, YELLOW_BRIGHT)

    # Starry night window on the left
    canvas.write(3, 2, "╭──────╮", CYAN)
    star1 = "*" if (frame // 4) % 2 == 0 else "·"
    star2 = "·" if (frame // 4) % 2 == 0 else "*"
    canvas.write(3, 3, "│      │", CYAN)
    canvas.put(5, 3, star1, YELLOW_BRIGHT)
    canvas.put(8, 3, ")", WHITE_BRIGHT)
    canvas.write(3, 4, "│      │", CYAN)
    canvas.put(4, 4, star2, CYAN_BRIGHT)
    canvas.put(7, 4, ".", WHITE_BRIGHT)
    canvas.write(3, 5, "╰──────╯", CYAN)

    # Wax tin & shelf on the right
    canvas.write(48, 2, "╭─────╮", YELLOW)
    canvas.write(48, 3, "│ WAX │", YELLOW_BRIGHT)
    canvas.write(48, 4, "╰─────╯", YELLOW)
    canvas.write(46, 5, "═════════", GRAY)

    # Workshop wooden floor
    canvas.write(2, 13, "─" * (WIDTH - 4), YELLOW)


def _polish_char_and_style(
    level: float, x: int, y: int, sweep_x: int | None
) -> tuple[str, str]:
    """Return the character and ANSI style for a sleigh body cell."""
    if sweep_x is not None and abs((x + y) - sweep_x) <= 1 and level >= 0.99:
        return ("/", WHITE_BRIGHT)
    if level < 0.35:
        return ("░", RED_DIM)
    if level < 0.75:
        return ("▒", RED)
    return ("█", RED_BRIGHT)


def _draw_sleigh(
    canvas: Canvas,
    polish: list[float],
    sweep_x: int | None,
) -> None:
    """Draw the sleigh with per-column polish shading."""
    avg_polish = sum(polish) / len(polish)
    trim_style = YELLOW_BRIGHT if avg_polish >= 0.85 else YELLOW
    body_outline = RED_BRIGHT if avg_polish >= 0.75 else RED

    # Backrest & prow outline
    canvas.write(10, 6, "╭───╮", body_outline)
    canvas.write(10, 7, "│   ╰─╮", body_outline)
    canvas.write(34, 7, "╭────╮", body_outline)
    canvas.write(10, 8, "│     ╰─────────────────╯    │", body_outline)
    canvas.write(10, 9, "╰╮", body_outline)
    canvas.write(37, 9, "╭╯", body_outline)
    canvas.write(11, 10, "╰──────────────────────────╯", trim_style)

    # Fill sleigh body (rows 8 and 9)
    for idx, x in enumerate(range(SLEIGH_POLISH_START, SLEIGH_POLISH_END + 1)):
        lvl = polish[idx]
        if 12 <= x <= 15 or 35 <= x <= 36:
            ch, st = _polish_char_and_style(lvl, x, 8, sweep_x)
            canvas.put(x, 8, ch, st)
        ch9, st9 = _polish_char_and_style(lvl, x, 9, sweep_x)
        canvas.put(x, 9, ch9, st9)
    # Fill remaining seat/prow edge cells inside the outline
    for x in (11,):
        ch, st = _polish_char_and_style(polish[0], x, 8, sweep_x)
        canvas.put(x, 8, ch, st)
    for x in (37, 38):
        ch, st = _polish_char_and_style(polish[-1], x, 8, sweep_x)
        canvas.put(x, 8, ch, st)

    # Struts and curved gold runners
    canvas.put(14, 11, "║", trim_style)
    canvas.put(34, 11, "║", trim_style)
    canvas.write(8, 12, "══════╩═══════════════════╩══════╯", trim_style)


def _draw_elf(canvas: Canvas, elf_x: int, buff_phase: int, done: bool) -> None:
    """Draw the workshop elf polishing the sleigh (or celebrating when done)."""
    x = max(2, min(WIDTH - 8, elf_x))
    # Pointy hat
    canvas.write(x + 1, 7, "/\\", RED_BRIGHT)
    canvas.put(x + 1, 7, "/", GREEN_BRIGHT)
    # Head
    canvas.write(x, 8, "(^^)", YELLOW_BRIGHT)
    # Body & arms
    if done:
        canvas.write(x - 1, 9, "\\", GREEN_BRIGHT)
        canvas.write(x, 9, "[##]", GREEN)
        canvas.write(x + 4, 9, "/✦", YELLOW_BRIGHT)
    else:
        cloth = "~▒" if buff_phase % 2 == 0 else "▒~"
        canvas.write(x - 2, 9, cloth, CYAN_BRIGHT)
        canvas.write(x, 9, "[##]", GREEN)
        canvas.put(x + 4, 9, "\\", GREEN_BRIGHT)
    # Boots
    canvas.write(x, 10, "d  b", GRAY)
    # Workshop step-stool when standing beside the sleigh
    if done:
        canvas.write(x - 1, 11, "┌────┐", YELLOW)
        canvas.write(x - 1, 12, "│    │", YELLOW)


def _draw_sparkles(canvas: Canvas, frame: int, avg_polish: float) -> None:
    """Draw twinkling sparkles around the sleigh proportional to its shine."""
    if avg_polish < 0.4:
        return
    visible_count = int(len(SPARKLE_COORDS) * min(1.0, (avg_polish - 0.3) / 0.7))
    for idx in range(visible_count):
        sx, sy, sym = SPARKLE_COORDS[idx]
        if (frame + idx) % 3 != 0:
            style = WHITE_BRIGHT if (frame + idx) % 2 == 0 else YELLOW_BRIGHT
            canvas.put(sx, sy, sym, style)


def _draw_status(canvas: Canvas, avg_polish: float, done: bool) -> None:
    """Draw the shine progress meter and hint at the bottom."""
    pct = int(round(avg_polish * 100))
    bar_width = 20
    filled = int(round(avg_polish * bar_width))
    bar = "█" * filled + "░" * (bar_width - filled)

    canvas.write(4, 14, "Shine:", WHITE_BRIGHT)
    canvas.put(11, 14, "[", GRAY)
    bar_style = GREEN_BRIGHT if done else YELLOW_BRIGHT
    canvas.write(12, 14, bar, bar_style)
    canvas.put(12 + bar_width, 14, "]", GRAY)
    canvas.write(14 + bar_width, 14, f"{pct:3d}%", WHITE_BRIGHT)

    if done:
        status = "✦ Gleaming! Ready!"
        status_style = YELLOW_BRIGHT
    elif avg_polish >= 0.5:
        status = "Buffing to a shine"
        status_style = CYAN_BRIGHT
    else:
        status = "Applying sleigh wax"
        status_style = CYAN
    canvas.write(19 + bar_width, 14, status, status_style)

    canvas.write(4, 16, "Press Ctrl+C to leave the workshop", GRAY)


def build_frame(
    frame: int,
    polish: list[float],
    elf_x: int,
    sweep_x: int | None = None,
) -> str:
    """Build a single 60x18 rendered frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    avg_polish = sum(polish) / len(polish)
    done = avg_polish >= 0.99

    _draw_workshop_frame(canvas, frame)
    _draw_sleigh(canvas, polish, sweep_x)
    _draw_elf(canvas, elf_x, frame, done)
    _draw_sparkles(canvas, frame, avg_polish)
    _draw_status(canvas, avg_polish, done)
    return canvas.render()


def render_once() -> str:
    """Render the finished picture (100% polished, gleaming sleigh)."""
    polish = [1.0] * SLEIGH_POLISH_SPAN
    return build_frame(frame=6, polish=polish, elf_x=45, sweep_x=31)


def run_animation(fps: float = 10.0) -> None:
    """Run the endless polishing animation until Ctrl+C."""
    delay = 1.0 / fps
    polish = [0.0] * SLEIGH_POLISH_SPAN
    frame = 0
    direction = 1
    elf_x = SLEIGH_POLISH_START + 2
    hold_frames = 0

    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    try:
        while True:
            avg_polish = sum(polish) / len(polish)
            sweep_x: int | None = None

            if avg_polish < 0.99:
                # Elf moves back and forth along the sleigh, buffing nearby columns
                elf_x += direction
                if elf_x >= SLEIGH_POLISH_END + 2:
                    elf_x = SLEIGH_POLISH_END + 2
                    direction = -1
                elif elf_x <= SLEIGH_POLISH_START + 2:
                    elf_x = SLEIGH_POLISH_START + 2
                    direction = 1

                cloth_x = elf_x - 2
                for idx, col in enumerate(
                    range(SLEIGH_POLISH_START, SLEIGH_POLISH_END + 1)
                ):
                    if abs(col - cloth_x) <= 2:
                        polish[idx] = min(1.0, polish[idx] + 0.14)
            else:
                # Finished polishing: elf steps back to admire & gleam sweeps across
                elf_x = 43
                sweep_x = 18 + (hold_frames * 2) % 34
                hold_frames += 1
                if hold_frames >= 35:
                    # Start a fresh coat of wax on the next cycle
                    polish = [0.0] * SLEIGH_POLISH_SPAN
                    hold_frames = 0
                    elf_x = SLEIGH_POLISH_START + 2
                    direction = 1

            output = build_frame(frame, polish, elf_x, sweep_x)
            sys.stdout.write(HOME + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Inside Santa's workshop: A sleigh being polished until it shines."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the sleigh polishing scene."""
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_once() + "\n")
        sys.stdout.flush()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
