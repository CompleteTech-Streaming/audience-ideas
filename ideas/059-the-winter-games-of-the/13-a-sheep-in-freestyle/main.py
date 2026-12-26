#!/usr/bin/env python3
"""The Winter Games of the Animals: A sheep in freestyle skiing."""

from __future__ import annotations

import argparse
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
BOLD = "\033[1m"

# Foreground ANSI colors
FG_RED = "\033[31m"
FG_GREEN = "\033[32m"
FG_YELLOW = "\033[33m"
FG_BLUE = "\033[34m"
FG_CYAN = "\033[36m"
FG_WHITE = "\033[97m"
FG_GRAY = "\033[90m"
FG_BRIGHT_CYAN = "\033[96m"
FG_BRIGHT_YELLOW = "\033[93m"
FG_BRIGHT_GREEN = "\033[92m"
FG_BRIGHT_RED = "\033[91m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J"
CURSOR_HOME = "\033[H"


class Canvas:
    """Fixed-size 60x18 character + ANSI style buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" " for _ in range(width)] for _ in range(height)]
        self.styles = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.styles[y][x] = style

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        style: str = "",
        transparent_space: bool = False,
    ) -> None:
        for i, ch in enumerate(text):
            if transparent_space and ch == " ":
                continue
            self.put(x + i, y, ch, style)

    def render(self) -> str:
        out_lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_style = ""
            for x in range(self.width):
                st = self.styles[y][x]
                ch = self.chars[y][x]
                if st != current_style:
                    if current_style:
                        parts.append(RESET)
                    if st:
                        parts.append(st)
                    current_style = st
                parts.append(ch)
            if current_style:
                parts.append(RESET)
            out_lines.append("".join(parts))
        return "\n".join(out_lines)


def slope_y(x: int) -> int:
    """Return the y row of the snowy ski slope at column x."""
    if x < 18:
        # Gentle downhill approach from row 10 to row 13
        return 10 + (x * 3) // 18
    if x < 28:
        # Kicker ramp curving upward from row 13 to row 10
        ramp_progress = (x - 18) / 9.0
        return round(13 - 3.0 * (ramp_progress ** 1.35))
    if x < 34:
        # Landing drop-off below the ramp lip
        return 13 + (x - 28) // 2
    # Smooth landing run-out
    return min(16, 15 + (x - 34) // 18)


def sheep_trajectory(frame: int, total_frames: int) -> tuple[float, float, str, str]:
    """Compute sheep (x, y, pose, trick_label) for a given animation frame."""
    t = (frame % total_frames) / total_frames
    x = 3.0 + t * 50.0

    if x < 18.0:
        y = float(slope_y(int(round(x)))) - 3.0
        return x, y, "ski", "CARVING..."
    if x < 28.0:
        y = float(slope_y(int(round(x)))) - 3.0
        return x, y, "crouch", "RAMP BOOST!"
    if x < 43.0:
        # Parabolic big-air arc from x=28 to x=43
        air_t = (x - 28.0) / 15.0
        y_start = float(slope_y(27)) - 3.0
        y_end = float(slope_y(43)) - 3.0
        base_y = y_start + (y_end - y_start) * air_t
        arc = 5.6 * 4.0 * air_t * (1.0 - air_t)
        y = base_y - arc
        if air_t < 0.25:
            pose = "takeoff"
            trick = "BIG AIR!"
        elif air_t < 0.65:
            pose = "flip"
            trick = "BAA-CKFLIP!"
        else:
            pose = "grab"
            trick = "WOOL GRAB!"
        return x, y, pose, trick

    y = float(slope_y(int(round(x)))) - 3.0
    if x < 48.0:
        return x, y, "land", "CLEAN LANDING!"
    return x, y, "ski", "SCORE: 9.8!"


def draw_sky_and_mountains(canvas: Canvas, frame: int) -> None:
    """Draw winter twilight sky, twinkling stars, and framed alpine peaks."""
    stars = [
        (4, 2), (11, 1), (19, 3), (26, 1), (36, 2),
        (45, 1), (53, 2), (57, 4), (8, 4), (31, 2),
    ]
    for idx, (sx, sy) in enumerate(stars):
        twinkle = (frame + idx) % 6
        ch = "*" if twinkle < 2 else ("·" if twinkle < 5 else "+")
        style = FG_BRIGHT_YELLOW if twinkle == 0 else FG_CYAN
        canvas.put(sx, sy, ch, style)

    # Alpine peaks framed to left and right so the central jump sky stays open
    left_peaks = [
        (0, 7, "   /\\       /\\"),
        (0, 8, "  /  \\  /\\ /  \\"),
        (0, 9, " /    \\/  \\    \\"),
    ]
    right_peaks = [
        (43, 8, "   /\\      /\\"),
        (42, 9, "  /  \\ /\\ /  \\"),
        (41, 10, " /    \\/  \\   \\"),
    ]
    for px, py, text in left_peaks + right_peaks:
        canvas.draw_text(px, py, text, FG_BLUE, transparent_space=True)

    # Crisp snow caps on peak tips
    canvas.draw_text(3, 7, "/\\", FG_WHITE)
    canvas.draw_text(12, 7, "/\\", FG_WHITE)
    canvas.draw_text(46, 8, "/\\", FG_WHITE)
    canvas.draw_text(54, 8, "/\\", FG_WHITE)


def draw_snowfall(canvas: Canvas, frame: int) -> None:
    """Draw gentle drifting snowflakes across the sky."""
    flakes = [
        (3, 0, 1), (14, 2, 2), (22, 0, 1), (29, 3, 2),
        (39, 1, 1), (47, 2, 2), (55, 0, 1), (9, 3, 1),
    ]
    for idx, (bx, by, speed) in enumerate(flakes):
        y = (by + (frame * speed) // 2) % 8 + 1
        x = (bx + (frame // 3) + (idx % 2)) % WIDTH
        if canvas.chars[y][x] == " ":
            canvas.put(x, y, "❄" if idx % 3 == 0 else "·", FG_WHITE)


def draw_trees_and_gates(canvas: Canvas) -> None:
    """Draw pine trees and freestyle course flags along the slope."""
    # Trees placed cleanly on the snowline without overlapping peaks
    tree_positions = [(5, 8), (11, 9), (50, 13), (55, 13)]
    for tx, ty in tree_positions:
        canvas.draw_text(tx, ty, "▲", FG_BRIGHT_GREEN)
        canvas.draw_text(tx - 1, ty + 1, "/█\\", FG_GREEN)

    # Start & Finish gates
    canvas.draw_text(1, 8, "⚑", FG_BRIGHT_RED)
    canvas.draw_text(1, 9, "│", FG_GRAY)
    canvas.draw_text(58, 14, "⚑", FG_BRIGHT_YELLOW)
    canvas.draw_text(58, 15, "│", FG_GRAY)


def draw_slope(canvas: Canvas) -> None:
    """Draw the snowy slope, kicker ramp, and packed snow below."""
    for x in range(WIDTH):
        sy = slope_y(x)
        prev_sy = slope_y(max(0, x - 1))
        if 18 <= x < 28:
            # Kicker ramp surface in bright cyan/white
            if x == 27:
                ch = "◥"
            elif sy < prev_sy:
                ch = "╱"
            else:
                ch = "▀"
            canvas.put(x, sy, ch, BOLD + FG_BRIGHT_CYAN)
            for y in range(sy + 1, HEIGHT):
                fill = "▒" if y == sy + 1 else "░"
                canvas.put(x, y, fill, FG_CYAN if y == sy + 1 else FG_BLUE)
        else:
            if sy > prev_sy:
                ch = "╲"
            else:
                ch = "▄" if x % 4 == 0 else "▁"
            canvas.put(x, sy, ch, BOLD + FG_WHITE)
            for y in range(sy + 1, HEIGHT):
                if y == sy + 1:
                    canvas.put(x, y, "░", FG_WHITE)
                elif y == sy + 2:
                    canvas.put(x, y, "·", FG_CYAN)
                else:
                    canvas.put(x, y, " ", "")

    # Ramp label and Winter Games banner
    canvas.draw_text(19, 15, "KICKER", BOLD + FG_BRIGHT_CYAN)
    canvas.draw_text(35, 17, "══ WINTER GAMES ══", BOLD + FG_CYAN)


def draw_sheep(canvas: Canvas, x: int, y: int, pose: str, frame: int) -> None:
    """Draw the freestyle skiing sheep in its current pose."""
    scarf = "~~" if frame % 2 == 0 else "~-"

    if pose == "flip":
        # Inverted mid-air backflip: skis overhead, wool & cyan goggles below
        canvas.draw_text(x, y, "╲════╱", BOLD + FG_BRIGHT_RED)
        canvas.draw_text(x - 2, y + 1, scarf, BOLD + FG_BRIGHT_RED)
        canvas.draw_text(x, y + 1, "(@@@@)", BOLD + FG_WHITE)
        canvas.draw_text(x + 1, y + 2, "◒", BOLD + FG_BRIGHT_CYAN)
        canvas.draw_text(x + 2, y + 2, "╰─╯", BOLD + FG_WHITE)
        return

    if pose == "grab":
        # Stylish wool grab in mid-air
        canvas.draw_text(x - 2, y, scarf, BOLD + FG_BRIGHT_RED)
        canvas.draw_text(x, y, "(@@@)", BOLD + FG_WHITE)
        canvas.draw_text(x + 5, y, "◒", BOLD + FG_BRIGHT_CYAN)
        canvas.draw_text(x, y + 1, " /│\\ ", FG_GRAY)
        canvas.draw_text(x - 1, y + 2, "╱════╱", BOLD + FG_BRIGHT_YELLOW)
        return

    if pose == "takeoff":
        canvas.draw_text(x - 2, y, scarf, BOLD + FG_BRIGHT_RED)
        canvas.draw_text(x, y, "(@@@)", BOLD + FG_WHITE)
        canvas.draw_text(x + 5, y, "◒", BOLD + FG_BRIGHT_CYAN)
        canvas.draw_text(x, y + 1, " ╱ ╲", FG_GRAY)
        canvas.draw_text(x - 1, y + 2, "╱════╱", BOLD + FG_BRIGHT_RED)
        return

    if pose == "crouch":
        canvas.draw_text(x - 2, y + 1, scarf, BOLD + FG_BRIGHT_RED)
        canvas.draw_text(x, y + 1, "(@@@)", BOLD + FG_WHITE)
        canvas.put(x + 5, y + 1, "◒", BOLD + FG_BRIGHT_CYAN)
        canvas.draw_text(x - 1, y + 2, "╱════╱", BOLD + FG_BRIGHT_RED)
        return

    # "ski" or "land"
    canvas.draw_text(x - 2, y, scarf, BOLD + FG_BRIGHT_RED)
    canvas.draw_text(x, y, "(@@@)", BOLD + FG_WHITE)
    canvas.draw_text(x + 5, y, "◒", BOLD + FG_BRIGHT_CYAN)
    canvas.draw_text(x, y + 1, " │ │", FG_GRAY)
    canvas.draw_text(x - 1, y + 2, "════╱", BOLD + FG_BRIGHT_RED)


def draw_effects(canvas: Canvas, sx: int, sy: int, pose: str, frame: int) -> None:
    """Draw air-time sparkles or snow spray."""
    if pose in ("takeoff", "flip", "grab"):
        sparkle = "✧" if frame % 2 == 0 else "✦"
        canvas.put(sx - 3, sy + 1, sparkle, FG_BRIGHT_YELLOW)
        canvas.put(sx - 5, sy + 2, "·", FG_BRIGHT_CYAN)
        if pose == "flip":
            canvas.put(sx + 7, sy, "★", FG_BRIGHT_YELLOW)
    elif pose == "land":
        canvas.draw_text(sx - 3, sy + 2, "*·*", BOLD + FG_WHITE)
        canvas.draw_text(sx + 5, sy + 2, "*·", BOLD + FG_BRIGHT_CYAN)
    else:
        canvas.put(sx - 2, sy + 2, "·", FG_WHITE)


def draw_hud(canvas: Canvas, trick_label: str, frame: int) -> None:
    """Draw top scoreboard bar."""
    title = " ❄ WINTER GAMES • FREESTYLE SHEEP ❄ "
    canvas.draw_text(0, 0, "┌" + "─" * (WIDTH - 2) + "┐", FG_CYAN)
    canvas.draw_text(1, 0, title, BOLD + FG_WHITE)
    score_text = f" {trick_label:<14}"
    color = FG_BRIGHT_YELLOW if "!" in trick_label else FG_BRIGHT_GREEN
    canvas.draw_text(WIDTH - len(score_text) - 2, 0, score_text, BOLD + color)

    pulse = "●" if (frame % 4) < 2 else "○"
    canvas.put(WIDTH - 2, 0, pulse, FG_BRIGHT_RED)


def render_frame(frame: int, total_frames: int = 48) -> str:
    """Render a single 60x18 ANSI frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_mountains(canvas, frame)
    draw_snowfall(canvas, frame)
    draw_trees_and_gates(canvas)
    draw_slope(canvas)

    fx, fy, pose, trick = sheep_trajectory(frame, total_frames)
    sx = int(round(fx))
    sy = int(round(fy))

    draw_effects(canvas, sx, sy, pose, frame)
    draw_sheep(canvas, sx, sy, pose, frame)
    draw_hud(canvas, trick, frame)

    return canvas.render()


def run_once() -> None:
    """Print one finished mid-air trick picture and exit."""
    print(render_frame(frame=30, total_frames=48))


def run_animation(fps: float = 12.0) -> None:
    """Run the endless freestyle skiing animation until Ctrl+C."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_sigint)

    delay = 1.0 / fps
    frame = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while not stop:
            start = time.monotonic()
            sys.stdout.write(CURSOR_HOME + render_frame(frame, total_frames=48))
            sys.stdout.flush()
            frame += 1
            elapsed = time.monotonic() - start
            remaining = delay - elapsed
            if remaining > 0:
                time.sleep(remaining)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="The Winter Games of the Animals: A sheep in freestyle skiing."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
