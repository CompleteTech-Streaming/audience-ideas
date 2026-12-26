#!/usr/bin/env python3
"""A walrus playing a tiny piano on an ice floe."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18

# ANSI foreground colors
RESET = "\x1b[0m"
FG_BLUE = "\x1b[94m"
FG_CYAN = "\x1b[36m"
FG_BRIGHT_CYAN = "\x1b[96m"
FG_BRIGHT_GREEN = "\x1b[92m"
FG_BRIGHT_MAGENTA = "\x1b[95m"
FG_BRIGHT_YELLOW = "\x1b[93m"
FG_BRIGHT_RED = "\x1b[91m"
FG_WHITE = "\x1b[37m"
FG_BRIGHT_WHITE = "\x1b[97m"
FG_GRAY = "\x1b[90m"
FG_BROWN = "\x1b[38;5;130m"
FG_TAN = "\x1b[38;5;180m"
FG_DARK_BROWN = "\x1b[38;5;94m"
FG_DEEP_SEA = "\x1b[38;5;24m"
FG_ICE_BLUE = "\x1b[38;5;159m"
FG_ICE_EDGE = "\x1b[38;5;117m"
FG_PIANO_WOOD = "\x1b[38;5;52m"
FG_GOLD = "\x1b[38;5;220m"


class Canvas:
    """Fixed-size 60x18 character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def draw_text(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a string horizontally, clipping to canvas bounds."""
        for idx, ch in enumerate(text):
            self.put(x + idx, y, ch, color)

    def draw_sprite(
        self,
        x: int,
        y: int,
        lines: Sequence[str],
        color: str = "",
        transparent: str = " ",
    ) -> None:
        """Draw a multi-line sprite, skipping transparent characters."""
        for dy, line in enumerate(lines):
            for dx, ch in enumerate(line):
                if ch != transparent:
                    self.put(x + dx, y + dy, ch, color)

    def render(self, use_color: bool = True) -> str:
        """Render the buffer into HEIGHT lines of WIDTH visible characters."""
        out_lines: list[str] = []
        for y in range(self.height):
            if not use_color:
                out_lines.append("".join(self.chars[y]))
                continue
            parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                ch = self.chars[y][x]
                col = self.colors[y][x]
                if col != current_color:
                    if current_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    current_color = col
                parts.append(ch)
            if current_color:
                parts.append(RESET)
            out_lines.append("".join(parts))
        return "\n".join(out_lines)


SNOWFLAKES: tuple[tuple[int, int, int, str], ...] = (
    (3, 0, 1, "*"),
    (10, 2, 1, "."),
    (18, 1, 2, "*"),
    (26, 4, 1, "+"),
    (35, 0, 1, "."),
    (44, 3, 2, "*"),
    (50, 1, 1, "."),
    (57, 5, 1, "*"),
    (6, 5, 1, "."),
    (23, 2, 1, "*"),
    (47, 4, 1, "+"),
    (14, 6, 1, "."),
)

STARS: tuple[tuple[int, int, int], ...] = (
    (4, 1, 0),
    (13, 0, 2),
    (22, 1, 4),
    (32, 0, 1),
    (41, 2, 3),
    (55, 1, 5),
    (48, 0, 2),
)

MUSIC_NOTES: tuple[tuple[str, str], ...] = (
    ("♪", FG_BRIGHT_YELLOW),
    ("♫", FG_BRIGHT_CYAN),
    ("♩", FG_BRIGHT_MAGENTA),
    ("♬", FG_BRIGHT_GREEN),
)


def _draw_sky(canvas: Canvas, frame: int) -> None:
    for sx, sy, phase in STARS:
        twinkle = (frame + phase) % 6
        ch = "✦" if twinkle == 0 else ("*" if twinkle < 3 else "·")
        col = FG_BRIGHT_WHITE if twinkle < 2 else FG_GRAY
        canvas.put(sx, sy, ch, col)

    canvas.draw_text(53, 1, "☾", FG_BRIGHT_YELLOW)

    # Shimmering aurora borealis ribbon across rows 1..3
    aurora_chars = "░▒▓▒░"
    for x in range(6, 51):
        wave = math.sin((x * 0.20) + (frame * 0.25))
        if wave > 0.05:
            y = 1 if wave > 0.65 else (2 if wave > 0.30 else 3)
            idx = int((wave + 1.0) * 2.2) % len(aurora_chars)
            col = FG_BRIGHT_GREEN if (x + frame) % 7 < 4 else FG_BRIGHT_CYAN
            if (x - frame) % 11 == 0:
                col = FG_BRIGHT_MAGENTA
            canvas.put(x, y, aurora_chars[idx], col)

    # Falling snow
    for x0, y0, speed, ch in SNOWFLAKES:
        sy = (y0 + (frame * speed) // 2) % 10
        sx = (x0 + (frame // 3 if speed == 1 else -frame // 3)) % WIDTH
        if canvas.chars[sy][sx] == " ":
            canvas.put(sx, sy, ch, FG_BRIGHT_WHITE if ch == "*" else FG_WHITE)


def _draw_ocean(canvas: Canvas, frame: int, floe_y: int) -> None:
    for y in range(11, HEIGHT):
        for x in range(WIDTH):
            phase = (x + frame + y * 2) % 8
            if y == 11:
                ch = "─" if phase % 3 else "~"
                col = FG_DEEP_SEA
            elif y < 14:
                ch = "~" if phase in (0, 1) else ("∼" if phase == 4 else " ")
                col = FG_BLUE if phase == 0 else FG_DEEP_SEA
            else:
                ch = "≈" if phase == 0 else ("~" if phase in (3, 5) else " ")
                col = FG_CYAN if phase == 0 else FG_BLUE
            canvas.put(x, y, ch, col)

    ripple_y = floe_y + 3
    if 0 <= ripple_y < HEIGHT:
        shift = frame % 2
        canvas.draw_text(4 + shift, ripple_y, "∼~", FG_BRIGHT_CYAN)
        canvas.draw_text(53 - shift, ripple_y, "~∼", FG_BRIGHT_CYAN)


def _draw_ice_floe(canvas: Canvas, floe_y: int) -> None:
    # Ice floe spanning x=8..51, 4 rows tall starting at floe_y
    top = "  ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄  "
    mid = "▄█████████████████████████████████████████▄"
    bot = " ▀███████████████████████████████████████▀ "
    rim = "   ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀   "

    canvas.draw_sprite(8, floe_y, [top], FG_BRIGHT_WHITE)
    canvas.draw_sprite(8, floe_y + 1, [mid], FG_ICE_BLUE)
    canvas.draw_sprite(8, floe_y + 2, [bot], FG_ICE_EDGE)
    canvas.draw_sprite(8, floe_y + 3, [rim], FG_CYAN)
    canvas.draw_text(11, floe_y + 1, "∙   ∙     ∙      ∙   ∙    ∙     ∙", FG_BRIGHT_WHITE)


def _draw_walrus(canvas: Canvas, floe_y: int, frame: int) -> None:
    # Walrus rests on the floe surface (base at floe_y)
    bob = 1 if (frame % 6) in (2, 3) else 0
    wy = floe_y - 6 + bob

    # Plump body
    canvas.draw_sprite(
        11,
        wy + 3,
        [
            "  ██████████  ",
            " ████████████ ",
            "██████████████",
        ],
        FG_BROWN,
    )
    # Warm tan belly
    canvas.draw_sprite(
        14,
        wy + 4,
        [
            " ██████ ",
            "████████",
        ],
        FG_TAN,
    )

    # Head
    canvas.draw_sprite(
        13,
        wy,
        [
            "  ▄▄████▄▄  ",
            " ██      ██ ",
            "██        ██",
            "███      ███",
        ],
        FG_BROWN,
    )

    # Eyes (blink every 12 frames)
    if frame % 12 == 0:
        canvas.put(16, wy + 1, "-", FG_BRIGHT_WHITE)
        canvas.put(21, wy + 1, "-", FG_BRIGHT_WHITE)
    else:
        canvas.put(16, wy + 1, "•", FG_BRIGHT_WHITE)
        canvas.put(21, wy + 1, "•", FG_BRIGHT_WHITE)

    # Snout & whiskers
    canvas.draw_text(17, wy + 2, "(oo)", FG_TAN)
    canvas.put(15, wy + 2, "≡", FG_BRIGHT_WHITE)
    canvas.put(22, wy + 2, "≡", FG_BRIGHT_WHITE)

    # Prominent white tusks
    canvas.put(17, wy + 3, "║", FG_BRIGHT_WHITE)
    canvas.put(20, wy + 3, "║", FG_BRIGHT_WHITE)
    canvas.put(17, wy + 4, "▼", FG_BRIGHT_WHITE)
    canvas.put(20, wy + 4, "▼", FG_BRIGHT_WHITE)

    # Cozy festive red & green scarf around shoulders (flanking tusks)
    canvas.draw_text(13, wy + 4, "▄█", FG_BRIGHT_RED)
    canvas.draw_text(15, wy + 4, "██", FG_BRIGHT_GREEN)
    canvas.draw_text(21, wy + 4, "██", FG_BRIGHT_RED)
    canvas.draw_text(23, wy + 4, "█▄", FG_BRIGHT_GREEN)

    # Flipper reaching onto the tiny piano keys (alternating tap)
    if frame % 2 == 0:
        canvas.draw_text(25, wy + 4, "▄▄▄", FG_DARK_BROWN)
        canvas.draw_text(27, wy + 5, "▀▀▄", FG_TAN)
    else:
        canvas.draw_text(25, wy + 5, "▄▄▄▄", FG_DARK_BROWN)
        canvas.draw_text(27, wy + 4, "▄▀▀", FG_TAN)


def _draw_tiny_piano(canvas: Canvas, floe_y: int, frame: int) -> None:
    # Tiny piano standing on the floe surface (legs at floe_y)
    py = floe_y - 3

    # Candle on top of the piano
    flame_ch = "✦" if frame % 2 == 0 else "♦"
    canvas.put(39, py - 2, flame_ch, FG_BRIGHT_YELLOW)
    canvas.put(39, py - 1, "│", FG_BRIGHT_WHITE)

    # Piano body
    canvas.draw_sprite(
        29,
        py,
        [
            " ▄▄▄▄▄▄▄▄▄▄▄▄▄ ",
            "███████████████",
            "███████████████",
            "██           ██",
        ],
        FG_PIANO_WOOD,
    )

    # Sheet music on stand
    canvas.draw_text(32, py + 1, "▄███▄", FG_BRIGHT_WHITE)
    canvas.draw_text(33, py + 1, "♪♫", FG_GRAY)

    # Keyboard (py + 2) with animated pressed key
    active_key = (frame * 3) % 13
    for i in range(13):
        kx = 30 + i
        if i == active_key:
            canvas.put(kx, py + 2, "▄", FG_BRIGHT_CYAN)
        elif i % 2 == 1:
            canvas.put(kx, py + 2, "▀", FG_BRIGHT_WHITE)
        else:
            canvas.put(kx, py + 2, "█", FG_BRIGHT_WHITE)

    # Gold trim and pedals
    canvas.put(29, py + 1, "▪", FG_GOLD)
    canvas.put(43, py + 1, "▪", FG_GOLD)
    canvas.draw_text(35, py + 3, "┴┴", FG_GOLD)


def _draw_music_notes(canvas: Canvas, floe_y: int, frame: int) -> None:
    for idx in range(4):
        age = (frame + idx * 3) % 12
        ny = (floe_y - 4) - (age // 2)
        nx = 34 + idx * 3 + int(math.sin((frame + idx) * 0.6) * 2)
        if 1 <= ny < floe_y - 3:
            note_ch, note_col = MUSIC_NOTES[(idx + frame // 4) % len(MUSIC_NOTES)]
            canvas.put(nx, ny, note_ch, note_col)


def _draw_banner(canvas: Canvas) -> None:
    title = " ♪ Walrus on an Ice Floe • Tiny Piano • Ctrl+C to quit ♪ "
    start_x = max(0, (WIDTH - len(title)) // 2)
    canvas.draw_text(start_x, HEIGHT - 1, title[:WIDTH], FG_ICE_BLUE)


def render_frame(frame: int = 0, use_color: bool = True) -> str:
    """Render a single 60x18 frame of the animation."""
    canvas = Canvas(WIDTH, HEIGHT)
    floe_y = 11 if (frame // 4) % 2 == 0 else 12

    _draw_sky(canvas, frame)
    _draw_ocean(canvas, frame, floe_y)
    _draw_ice_floe(canvas, floe_y)
    _draw_tiny_piano(canvas, floe_y, frame)
    _draw_walrus(canvas, floe_y, frame)
    _draw_music_notes(canvas, floe_y, frame)
    _draw_banner(canvas)
    return canvas.render(use_color=use_color)


def run_animation(fps: float = 6.0, max_frames: int | None = None) -> int:
    """Run the terminal animation until Ctrl+C or max_frames."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / max(fps, 0.1)
    frame_idx = 0

    try:
        sys.stdout.write("\x1b[?25l\x1b[2J\x1b[H")
        sys.stdout.flush()
        while not stop:
            if max_frames is not None and frame_idx >= max_frames:
                break
            sys.stdout.write("\x1b[H" + render_frame(frame_idx, use_color=True) + "\n")
            sys.stdout.flush()
            frame_idx += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A walrus playing a tiny piano on an ice floe."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=6.0,
        help="Animation frames per second (default: 6.0).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the walrus piano program."""
    args = parse_args(argv)
    if args.once:
        print(render_frame(frame=5, use_color=True))
        return 0
    return run_animation(fps=args.fps)


if __name__ == "__main__":
    raise SystemExit(main())
