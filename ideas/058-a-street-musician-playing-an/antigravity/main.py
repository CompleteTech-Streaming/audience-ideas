#!/usr/bin/env python3
"""Terminal animation of a street musician playing an accordion in falling snow."""

from __future__ import annotations

import argparse
import random
import re
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# ANSI 256-color helpers for rich, cozy winter street palette
FG_NIGHT_STAR = "\x1b[38;5;250m"
FG_SNOW_BRIGHT = "\x1b[38;5;255m"
FG_SNOW_SOFT = "\x1b[38;5;252m"
FG_SNOW_DIM = "\x1b[38;5;246m"
FG_LAMP_POST = "\x1b[38;5;240m"
FG_LAMP_GLOW = "\x1b[38;5;221m"
FG_LAMP_HALO = "\x1b[38;5;179m"
FG_MOON = "\x1b[38;5;229m"
FG_BUILDING = "\x1b[38;5;237m"
FG_WINDOW_WARM = "\x1b[38;5;215m"
FG_HAT = "\x1b[38;5;52m"
FG_SKIN = "\x1b[38;5;216m"
FG_SCARF = "\x1b[38;5;196m"
FG_COAT = "\x1b[38;5;24m"
FG_PANTS = "\x1b[38;5;238m"
FG_BOOTS = "\x1b[38;5;94m"
FG_ACCORDION_BODY = "\x1b[38;5;160m"
FG_ACCORDION_BELLOWS = "\x1b[38;5;254m"
FG_ACCORDION_KEYS = "\x1b[38;5;231m"
FG_NOTE_1 = "\x1b[38;5;222m"
FG_NOTE_2 = "\x1b[38;5;159m"
FG_GROUND_SNOW = "\x1b[38;5;253m"
FG_COBBLE = "\x1b[38;5;242m"
FG_CASE = "\x1b[38;5;95m"
FG_COIN = "\x1b[38;5;220m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    drift: float
    char: str
    color: str


@dataclass
class Note:
    x: float
    y: float
    char: str
    color: str
    phase: int


class Canvas:
    """Fixed 60x18 character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" " for _ in range(width)] for _ in range(height)]
        self.colors = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "", skip_space: bool = False) -> None:
        for idx, ch in enumerate(s):
            if skip_space and ch == " ":
                continue
            self.put(x + idx, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                color = self.colors[y][x]
                ch = self.chars[y][x]
                if color != current_color:
                    if current_color:
                        parts.append(RESET)
                    if color:
                        parts.append(color)
                    current_color = color
                parts.append(ch)
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def visible_length(line: str) -> int:
    """Return the printable width of a line with ANSI escapes stripped."""
    return len(ANSI_RE.sub("", line))


def create_snowflakes(count: int = 44, seed: int = 58) -> list[Snowflake]:
    """Create deterministic initial snowflakes across the sky."""
    rng = random.Random(seed)
    styles = [
        ("*", 0.48, FG_SNOW_BRIGHT),
        ("+", 0.40, FG_SNOW_SOFT),
        ("·", 0.34, FG_SNOW_SOFT),
        (".", 0.28, FG_SNOW_DIM),
    ]
    flakes: list[Snowflake] = []
    for _ in range(count):
        char, speed, color = rng.choice(styles)
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 3),
                speed=speed + rng.uniform(-0.05, 0.08),
                drift=rng.uniform(-0.18, 0.10),
                char=char,
                color=color,
            )
        )
    return flakes


def step_snowflakes(flakes: list[Snowflake], tick: int) -> None:
    """Advance all snowflakes by one frame."""
    for idx, flake in enumerate(flakes):
        sway = 0.08 if ((tick + idx) % 6 < 3) else -0.05
        flake.y += flake.speed
        flake.x = (flake.x + flake.drift + sway) % WIDTH
        if flake.y >= HEIGHT - 2:
            flake.y = 0.0


def draw_background(canvas: Canvas, tick: int) -> None:
    """Draw winter night sky, distant rooftops, streetlamp, and snowy ground."""
    # Crescent moon and quiet winter stars
    canvas.text(51, 1, ",-.", FG_MOON)
    canvas.text(50, 2, "(", FG_MOON)
    canvas.text(51, 3, "`-'", FG_MOON)
    stars = [(3, 1), (15, 2), (24, 1), (37, 2), (43, 1), (57, 2)]
    for idx, (sx, sy) in enumerate(stars):
        ch = "+" if (tick + idx) % 10 == 0 else "·"
        canvas.put(sx, sy, ch, FG_NIGHT_STAR)

    # Distant quiet winter rooftops on the right, grounded on row 14
    canvas.text(42, 9, "/\\", FG_SNOW_BRIGHT)
    canvas.text(50, 9, "▄▄▄▄▄▄", FG_SNOW_BRIGHT)
    canvas.text(41, 10, "/  \\", FG_BUILDING)
    canvas.text(50, 10, "│░░░░│", FG_BUILDING)
    canvas.text(40, 11, "┌────┐", FG_BUILDING)
    canvas.text(50, 11, "│░  ░│", FG_BUILDING)
    canvas.text(40, 12, "│ ▓▓ │", FG_BUILDING)
    canvas.text(50, 12, "│░▓▓░│", FG_BUILDING)
    canvas.text(40, 13, "│ ▓▓ │", FG_BUILDING)
    canvas.text(50, 13, "│░░░░│", FG_BUILDING)
    canvas.text(40, 14, "└────┘", FG_BUILDING)
    canvas.text(50, 14, "└────┘", FG_BUILDING)
    canvas.text(42, 12, "▓▓", FG_WINDOW_WARM)
    canvas.text(52, 12, "▓▓", FG_WINDOW_WARM)

    # Vintage streetlamp on the left
    canvas.text(6, 3, "▄▄▄", FG_SNOW_BRIGHT)
    canvas.text(5, 4, "┌───┐", FG_LAMP_POST)
    lamp_core = "*" if tick % 4 != 0 else "✦"
    canvas.put(5, 5, "│", FG_LAMP_POST)
    canvas.text(6, 5, f" {lamp_core} ", FG_LAMP_GLOW)
    canvas.put(9, 5, "│", FG_LAMP_POST)
    canvas.text(5, 6, "└─┬─┘", FG_LAMP_POST)
    for row in range(7, 15):
        canvas.put(7, row, "│", FG_LAMP_POST)
    canvas.text(6, 15, "▄█▄", FG_LAMP_POST)

    # Warm glow halo around streetlamp
    glow_spots = [(4, 4), (10, 4), (4, 6), (10, 6), (3, 5), (11, 5)]
    for gx, gy in glow_spots:
        if (tick + gx + gy) % 3 != 0:
            canvas.put(gx, gy, "·", FG_LAMP_HALO)

    # Snowy sidewalk & cobblestone street
    canvas.text(0, 15, "▄" * 6 + "   " + "▄" * 51, FG_GROUND_SNOW, skip_space=True)
    canvas.text(0, 16, "▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░", FG_COBBLE)
    canvas.text(0, 17, "░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒░▓▒", FG_COBBLE)


def draw_musician(canvas: Canvas, tick: int) -> None:
    """Draw the street musician with animated accordion bellows and foot tap."""
    # Bellows cycle: 0 (closed) -> 1 (mid) -> 2 (open) -> 1 (mid)
    cycle = [0, 1, 2, 1]
    spread = cycle[(tick // 2) % len(cycle)]
    head_sway = 1 if (tick // 4) % 4 == 2 else 0

    base_x = 22
    hx = base_x + 1 + head_sway

    # Snow-dusted winter hat, face, and warm red scarf
    canvas.text(hx + 1, 5, "▄▄▄", FG_SNOW_BRIGHT)
    canvas.text(hx, 6, "▄███▄", FG_HAT)
    canvas.text(hx, 7, "(• ◡•)", FG_SKIN)
    canvas.text(base_x + 1, 8, "█████", FG_SCARF)

    # Coat shoulders and trailing scarf tail
    canvas.text(base_x, 9, "┌─────┐", FG_COAT)
    canvas.text(base_x + 7, 9, "▀▄", FG_SCARF)

    # Accordion: left wood plate + dynamic pleated bellows + right wood & keys
    bellows_map = {
        0: ("│", "│"),
        1: ("/\\/", "\\/\\"),
        2: ("/\\/\\/", "\\/\\/\\"),
    }
    top_bellows, bot_bellows = bellows_map[spread]
    acc_x = base_x + 1
    right_arm_x = acc_x + 3 + len(top_bellows)

    # Arms framing the accordion
    canvas.put(base_x, 10, "│", FG_COAT)
    canvas.put(base_x, 11, "└", FG_COAT)
    canvas.put(right_arm_x, 10, "│", FG_COAT)
    canvas.put(right_arm_x, 11, "┘", FG_COAT)

    canvas.text(acc_x, 10, "█", FG_ACCORDION_BODY)
    canvas.text(acc_x + 1, 10, top_bellows, FG_ACCORDION_BELLOWS)
    canvas.text(acc_x + 1 + len(top_bellows), 10, "█", FG_ACCORDION_BODY)
    canvas.text(acc_x + 2 + len(top_bellows), 10, "▌", FG_ACCORDION_KEYS)

    canvas.text(acc_x, 11, "█", FG_ACCORDION_BODY)
    canvas.text(acc_x + 1, 11, bot_bellows, FG_ACCORDION_BELLOWS)
    canvas.text(acc_x + 1 + len(bot_bellows), 11, "█", FG_ACCORDION_BODY)
    canvas.text(acc_x + 2 + len(bot_bellows), 11, "▌", FG_ACCORDION_KEYS)

    # Lower coat, legs, and gentle foot tap
    canvas.text(base_x + 1, 12, "█████", FG_COAT)
    canvas.text(base_x + 2, 13, "│ │", FG_PANTS)
    canvas.text(base_x + 2, 14, "│ │", FG_PANTS)
    if (tick // 2) % 2 == 0:
        canvas.text(base_x + 1, 15, "▄█", FG_BOOTS)
        canvas.text(base_x + 4, 15, "█▄", FG_BOOTS)
    else:
        canvas.text(base_x + 1, 15, "▄█", FG_BOOTS)
        canvas.text(base_x + 4, 14, "▄", FG_BOOTS)
        canvas.text(base_x + 4, 15, "█", FG_BOOTS)

    # Open instrument case with glinting coins on the ground
    canvas.text(33, 14, "\\____/", FG_CASE)
    canvas.text(34, 14, "o", FG_COIN)
    canvas.text(36, 14, "°", FG_COIN if tick % 3 != 0 else FG_LAMP_GLOW)
    canvas.text(33, 15, "└────┘", FG_CASE)


def draw_notes(canvas: Canvas, tick: int) -> None:
    """Draw musical notes rising from the accordion."""
    note_specs = [
        (0, "♪", FG_NOTE_1),
        (3, "♫", FG_NOTE_2),
        (6, "♪", FG_NOTE_1),
    ]
    for offset, ch, color in note_specs:
        age = (tick + offset) % 9
        ny = 9 - age
        if 2 <= ny <= 9:
            sway = (age % 3) - 1
            nx = 31 + offset // 2 + sway
            canvas.put(nx, ny, ch, color)


def render_frame(flakes: list[Snowflake], tick: int) -> str:
    """Compose a complete 60x18 ANSI frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_background(canvas, tick)
    draw_musician(canvas, tick)
    draw_notes(canvas, tick)
    for flake in flakes:
        fx = int(flake.x) % WIDTH
        fy = int(flake.y)
        if 0 <= fy < HEIGHT - 2 and canvas.chars[fy][fx] == " ":
            canvas.put(fx, fy, flake.char, flake.color)
    return canvas.render()


def run_once() -> None:
    """Render one finished frame and exit."""
    flakes = create_snowflakes()
    for t in range(4):
        step_snowflakes(flakes, t)
    print(render_frame(flakes, tick=4))


def run_animation(fps: float = 8.0, max_frames: int | None = None) -> None:
    """Run the terminal animation until Ctrl+C (or max_frames)."""
    flakes = create_snowflakes()
    delay = 1.0 / fps
    tick = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    try:
        while max_frames is None or tick < max_frames:
            frame = render_frame(flakes, tick)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            step_snowflakes(flakes, tick)
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Street musician playing an accordion as snow falls."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one coloured 60x18 frame and exit.",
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
