#!/usr/bin/env python3
"""A ballerina music box in a snowy window — terminal animation."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI escape codes
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
HOME = "\x1b[H"
CLEAR = "\x1b[2J"

# Foreground 256-color / standard ANSI palette
C_SKY_STAR = "\x1b[38;5;222m"      # warm pale gold
C_MOON = "\x1b[38;5;229m"          # soft moonlight yellow
C_HILL = "\x1b[38;5;60m"           # muted slate blue
C_HILL_SNOW = "\x1b[38;5;153m"     # icy blue-white
C_PINE = "\x1b[38;5;23m"           # dark winter pine green
C_SNOW_DIM = "\x1b[38;5;110m"      # distant snow
C_SNOW_MID = "\x1b[38;5;195m"      # pale cyan-white snow
C_SNOW_BRIGHT = "\x1b[97m"         # bright white snow
C_FRAME = "\x1b[38;5;94m"          # warm dark wood
C_FRAME_HI = "\x1b[38;5;137m"      # lighter wood highlight
C_MULLION = "\x1b[38;5;101m"       # window pane wood
C_FROST = "\x1b[38;5;159m"         # window corner frost
C_BOX_WOOD = "\x1b[38;5;130m"      # mahogany/walnut music box
C_BOX_GOLD = "\x1b[38;5;220m"      # gold trim & wind-up key
C_VELVET = "\x1b[38;5;125m"        # crimson/rose velvet lining
C_SKIN = "\x1b[38;5;223m"          # ballerina warm porcelain
C_TUTU = "\x1b[38;5;218m"          # pastel pink tutu
C_TUTU_HI = "\x1b[38;5;225m"       # bright pink-white highlight
C_NOTE_1 = "\x1b[38;5;221m"        # golden music note
C_NOTE_2 = "\x1b[38;5;183m"        # lavender music note
C_CAPTION = "\x1b[38;5;180m"       # warm cream caption


@dataclass(frozen=True)
class Snowflake:
    """Deterministic snowflake particle."""

    x0: int
    y0: int
    speed: float
    sway_amp: float
    sway_phase: float
    char: str
    color: str


@dataclass(frozen=True)
class BallerinaPose:
    """A single animation frame for the spinning ballerina."""

    crown: str
    head: str
    arms: str
    tutu: str
    legs: str


# 8-step pirouette cycle (each row is 7 chars wide, centered at col 30)
POSES: tuple[BallerinaPose, ...] = (
    BallerinaPose("   ✦   ", "  ╭o╮  ", "  ╱│╲  ", " ╭═╬═╮ ", "  ╱ ╲  "),
    BallerinaPose("   ✧   ", "   o   ", "  ─│╲  ", " ╭═╬═╮ ", "  │>   "),
    BallerinaPose("   ✦   ", "   o   ", "   │╲  ", "  ◄═►  ", "   │   "),
    BallerinaPose("   ✧   ", "   o   ", "  ╱│─  ", "  ◄─►  ", "  <│   "),
    BallerinaPose("   ✦   ", "  ╭o╮  ", "  ╲│╱  ", " ╭═╬═╮ ", "  ╱ ╲  "),
    BallerinaPose("   ✧   ", "   o   ", "  ╱│─  ", " ╭═╬═╮ ", "   <│  "),
    BallerinaPose("   ✦   ", "   o   ", "  ╱│   ", "  ◄═►  ", "   │   "),
    BallerinaPose("   ✧   ", "   o   ", "  ─│╲  ", "  ◄─►  ", "   │>  "),
)

WIND_KEY_FRAMES: tuple[str, ...] = ("─o", "─│", "─O", "─│")


def _build_snowflakes() -> tuple[Snowflake, ...]:
    """Create a deterministic set of snowflakes across the window panes."""
    flakes: list[Snowflake] = []
    # Deterministic pseudo-random spread using prime multipliers
    for i in range(34):
        x0 = 2 + (i * 17 + 5) % (WIDTH - 4)
        y0 = 1 + (i * 7 + 3) % 13
        layer = i % 3
        if layer == 0:
            flakes.append(
                Snowflake(x0, y0, 0.35, 0.8, i * 0.7, "·", C_SNOW_DIM)
            )
        elif layer == 1:
            flakes.append(
                Snowflake(x0, y0, 0.55, 1.1, i * 1.1, "*", C_SNOW_MID)
            )
        else:
            char = "✦" if i % 6 == 2 else "+"
            flakes.append(
                Snowflake(x0, y0, 0.75, 1.4, i * 1.5, char, C_SNOW_BRIGHT)
            )
    return tuple(flakes)


SNOWFLAKES: tuple[Snowflake, ...] = _build_snowflakes()


class Canvas:
    """Fixed-size 60x18 character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character if inside bounds."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def text(
        self, x: int, y: int, s: str, color: str = "", skip_space: bool = False
    ) -> None:
        """Draw a string starting at (x, y)."""
        for i, ch in enumerate(s):
            if skip_space and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def render(self, use_color: bool = True) -> str:
        """Render the buffer to a string of HEIGHT lines, each <= WIDTH visible chars."""
        lines: list[str] = []
        for y in range(self.height):
            if not use_color:
                lines.append("".join(self.chars[y]))
                continue
            row_parts: list[str] = []
            active_color = ""
            for x in range(self.width):
                c = self.colors[y][x]
                ch = self.chars[y][x]
                if c != active_color:
                    if c:
                        row_parts.append(c)
                    elif active_color:
                        row_parts.append(RESET)
                    active_color = c
                row_parts.append(ch)
            if active_color:
                row_parts.append(RESET)
            lines.append("".join(row_parts))
        return "\n".join(lines)


def _draw_sky_and_hills(canvas: Canvas, tick: int) -> None:
    """Draw night stars, crescent moon, and distant snowy hills."""
    # Twinkling stars
    stars = (
        (15, 2, 0),
        (21, 1, 2),
        (25, 3, 4),
        (36, 2, 1),
        (45, 1, 3),
        (53, 3, 5),
        (12, 5, 2),
        (49, 5, 0),
    )
    for sx, sy, phase in stars:
        twinkle = (tick + phase) % 8
        ch = "✦" if twinkle == 0 else ("+" if twinkle in (1, 7) else "·")
        canvas.put(sx, sy, ch, C_SKY_STAR)

    # Crescent moon in upper-left window pane
    canvas.text(7, 2, " ▄▀", C_MOON, skip_space=True)
    canvas.text(7, 3, "█  ", C_MOON, skip_space=True)
    canvas.text(7, 4, " ▀▄", C_MOON, skip_space=True)

    # Distant rolling snowy hills along the bottom of the window glass (rows 11-13)
    heights = (
        13, 13, 12, 12, 12, 11, 11, 11, 12, 12, 13, 13, 12, 12, 13, 13,
        13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13,
        13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 12, 12, 11, 11, 12,
        12, 13, 12, 12, 11, 11, 12, 12, 13, 13,
    )
    for idx, hy in enumerate(heights):
        hx = 1 + idx
        canvas.put(hx, hy, "▄", C_HILL_SNOW)
        for fill_y in range(hy + 1, 14):
            canvas.put(hx, fill_y, "░", C_HILL)

    # Tiny distant pine silhouettes on the hills
    for tx, ty in ((4, 10), (13, 10), (47, 9), (54, 9)):
        canvas.put(tx, ty, "▲", C_PINE)
        canvas.text(tx - 1, ty + 1, "▄█▄", C_PINE)


def _draw_window_mullions(canvas: Canvas) -> None:
    """Draw the wooden window panes behind the music box."""
    # Vertical center mullion at x=29..30, horizontal cross-bar at y=6
    for y in range(1, 14):
        canvas.put(29, y, "│", C_MULLION)
    for x in range(1, WIDTH - 1):
        canvas.put(x, 6, "─", C_MULLION)
    canvas.put(29, 6, "┼", C_MULLION)


def _draw_snowfall(canvas: Canvas, tick: int) -> None:
    """Draw animated falling snow inside the window glass."""
    glass_height = 13
    for flake in SNOWFLAKES:
        y = 1 + int((flake.y0 + tick * flake.speed) % glass_height)
        sway = round(math.sin(tick * 0.25 + flake.sway_phase) * flake.sway_amp)
        x = 1 + ((flake.x0 - 1 + sway) % (WIDTH - 2))
        canvas.put(x, y, flake.char, flake.color)


def _draw_window_frame(canvas: Canvas) -> None:
    """Draw the outer window frame, frost corners, and snowy windowsill."""
    # Top frame
    canvas.text(0, 0, "╔" + "═" * (WIDTH - 2) + "╗", C_FRAME)
    for y in range(1, 14):
        canvas.put(0, y, "║", C_FRAME)
        canvas.put(WIDTH - 1, y, "║", C_FRAME)

    # Snowdrifts in the bottom corners of the window glass
    canvas.text(1, 13, "▄▆██▆▄", C_SNOW_BRIGHT)
    canvas.text(WIDTH - 7, 13, "▄▆██▆▄", C_SNOW_BRIGHT)

    # Windowsill (rows 14-17)
    canvas.text(0, 14, "╠" + "═" * (WIDTH - 2) + "╣", C_FRAME_HI)
    canvas.text(0, 15, "║" + " " * (WIDTH - 2) + "║", C_FRAME)
    canvas.text(0, 16, "║" + " " * (WIDTH - 2) + "║", C_FRAME)
    canvas.text(0, 17, "╚" + "═" * (WIDTH - 2) + "╝", C_FRAME)

    # Centered caption inside the wooden windowsill apron (row 16)
    caption = "♪  A Ballerina Music Box in a Snowy Window  ♫"
    cx = (WIDTH - len(caption)) // 2
    canvas.text(cx, 16, caption, C_CAPTION)


def _draw_music_box(canvas: Canvas, tick: int) -> None:
    """Draw the open music box, velvet alcove, wind-up key, and ballerina."""
    # Centered around x=29. Box spans x=19..39 (width 21).
    bx = 19

    # Open lid (rows 4..10) framing the ballerina symmetrically
    canvas.text(bx + 1, 4, "╭─────────────────╮", C_BOX_WOOD)
    sparkle = "✦" if tick % 4 < 2 else "✧"
    for y in range(5, 11):
        canvas.put(bx + 1, y, "│", C_BOX_WOOD)
        canvas.text(bx + 2, y, "▒" + " " * 15 + "▒", C_VELVET)
        canvas.put(bx + 19, y, "│", C_BOX_WOOD)

    # Gold corner trim on lid
    canvas.put(bx + 3, 5, sparkle, C_BOX_GOLD)
    canvas.put(bx + 17, 5, sparkle, C_BOX_GOLD)

    # Velvet stage top (row 11)
    canvas.text(bx, 11, "┌─┴───────────────┴─┐", C_BOX_GOLD)

    # Music box body (rows 12..13) with rotating wind-up key on the right
    key = WIND_KEY_FRAMES[tick % len(WIND_KEY_FRAMES)]
    canvas.text(bx, 12, "│", C_BOX_WOOD)
    canvas.text(bx + 1, 12, f" {sparkle}   [ ♫   ♪ ]   {sparkle} ", C_BOX_GOLD)
    canvas.text(bx + 20, 12, "│", C_BOX_WOOD)
    canvas.text(bx + 21, 12, key, C_BOX_GOLD)

    canvas.text(bx, 13, "╚═══════════════════╝", C_BOX_WOOD)

    # Spinning ballerina inside the velvet alcove (rows 5..9, width 7 at x=26..32)
    pose = POSES[tick % len(POSES)]
    px = bx + 7  # 26..32, centered on x=29
    canvas.text(px, 5, pose.crown, C_BOX_GOLD, skip_space=True)
    canvas.text(px, 6, pose.head, C_SKIN, skip_space=True)
    canvas.text(px, 7, pose.arms, C_SKIN, skip_space=True)
    canvas.text(px, 8, pose.tutu, C_TUTU_HI if tick % 2 == 0 else C_TUTU, skip_space=True)
    canvas.text(px, 9, pose.legs, C_SKIN, skip_space=True)
    canvas.text(px + 2, 10, "═╩═", C_BOX_GOLD)


def _draw_music_notes(canvas: Canvas, tick: int) -> None:
    """Draw floating musical notes rising gently from the music box."""
    notes = (
        (17, 0, "♪", C_NOTE_1),
        (42, 3, "♫", C_NOTE_2),
        (15, 6, "♫", C_NOTE_2),
        (44, 9, "♪", C_NOTE_1),
    )
    for base_x, phase, ch, color in notes:
        age = (tick + phase) % 10
        y = 11 - age
        if 1 <= y <= 11:
            dx = round(math.sin((tick + phase) * 0.6))
            canvas.put(base_x + dx, y, ch, color)


def render_frame(tick: int = 0, use_color: bool = True) -> str:
    """Build and render a complete 60x18 frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_hills(canvas, tick)
    _draw_window_mullions(canvas)
    _draw_snowfall(canvas, tick)
    _draw_window_frame(canvas)
    _draw_music_box(canvas, tick)
    _draw_music_notes(canvas, tick)
    return canvas.render(use_color=use_color)


def run_animation(fps: float = 8.0) -> int:
    """Run the endless terminal animation until Ctrl+C / SIGINT."""
    stop_requested = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / max(fps, 1.0)
    tick = 0

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR)
        sys.stdout.flush()
        while not stop_requested:
            frame = render_frame(tick=tick, use_color=True)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A ballerina music box in a snowy window."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_frame(tick=4, use_color=True) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
