#!/usr/bin/env python3
"""A teapot pouring steam that turns into snowflakes."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
FPS_DELAY = 0.09
SPOUT_X = 22.0
SPOUT_Y = 9.0

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
HOME_CURSOR = "\033[H"

# ANSI 256-color palette for cozy Christmas tones and icy winter blues
RED = "\033[38;5;160m"
BRIGHT_RED = "\033[38;5;196m"
DARK_RED = "\033[38;5;124m"
GOLD = "\033[38;5;220m"
CREAM = "\033[38;5;223m"
WARM_WHITE = "\033[38;5;230m"
WOOD = "\033[38;5;130m"
DARK_WOOD = "\033[38;5;94m"
HOLLY_GREEN = "\033[38;5;34m"
ICE_CYAN = "\033[38;5;159m"
ICE_BLUE = "\033[38;5;117m"
DEEP_BLUE = "\033[38;5;75m"
SNOW_WHITE = "\033[38;5;255m"
STAR_DIM = "\033[38;5;244m"


@dataclass
class Particle:
    """A single steam wisp that cools and crystallizes into a snowflake."""

    x: float
    y: float
    vx: float
    vy: float
    age: int
    phase_offset: float
    variant: int

    def step(self, tick: int) -> None:
        """Advance particle position and state by one frame."""
        self.age += 1
        if self.age < 12:
            # Hot steam: rises and billows rightward from the spout.
            self.x += self.vx
            self.y += self.vy + 0.08 * math.sin(tick * 0.35 + self.phase_offset)
            self.vx *= 0.97
            self.vy *= 0.96
        elif self.age < 22:
            # Cooling mist: carries rightward on a gentle winter breeze and crystallizes.
            self.x += self.vx * 0.85 + 0.14 * math.sin(tick * 0.25 + self.phase_offset)
            self.y += self.vy * 0.25 + 0.08
            self.vx = max(0.32, self.vx * 0.96)
        else:
            # Snowflake: drifts gently downward and rightward across the night sky.
            self.x += 0.25 + 0.22 * math.sin(tick * 0.22 + self.phase_offset)
            self.y += 0.24 + 0.05 * (self.variant % 3)
            self.vx *= 0.95

    def is_alive(self) -> bool:
        """Return True while the particle remains inside the scene."""
        return 0 <= self.x < WIDTH and 0 <= self.y < HEIGHT - 2

    def glyph_and_color(self) -> tuple[str, str]:
        """Return (character, ANSI color) based on particle age."""
        if self.age < 6:
            glyphs = ("~", "≈", "∼", "░")
            return glyphs[self.variant % len(glyphs)], WARM_WHITE
        if self.age < 12:
            glyphs = ("~", "∼", "°", "·")
            return glyphs[self.variant % len(glyphs)], CREAM
        if self.age < 20:
            glyphs = ("·", "°", "+", "✧")
            return glyphs[self.variant % len(glyphs)], ICE_CYAN
        if self.age < 30:
            glyphs = ("*", "✦", "✧", "❄")
            return glyphs[self.variant % len(glyphs)], ICE_BLUE
        glyphs = ("❄", "*", "✦", "×")
        color = SNOW_WHITE if self.variant % 2 == 0 else DEEP_BLUE
        return glyphs[self.variant % len(glyphs)], color


def create_canvas(width: int = WIDTH, height: int = HEIGHT) -> list[list[tuple[str, str]]]:
    """Create a blank (char, color) canvas."""
    return [[(" ", "") for _ in range(width)] for _ in range(height)]


def put_char(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    char: str,
    color: str = "",
) -> None:
    """Safely place a single character on the canvas within bounds."""
    if 0 <= y < len(canvas) and 0 <= x < len(canvas[0]):
        canvas[y][x] = (char, color)


def put_text(
    canvas: list[list[tuple[str, str]]],
    x: int,
    y: int,
    text: str,
    color: str = "",
) -> None:
    """Place a string horizontally onto the canvas, clipping at bounds."""
    for idx, ch in enumerate(text):
        put_char(canvas, x + idx, y, ch, color)


def draw_sky_stars(canvas: list[list[tuple[str, str]]], tick: int) -> None:
    """Draw subtle twinkling winter stars and a crescent moon in the night sky."""
    put_char(canvas, 54, 1, "☾", GOLD)
    stars = [
        (31, 1, 0),
        (39, 2, 3),
        (47, 1, 5),
        (57, 3, 2),
        (43, 4, 7),
        (51, 5, 4),
        (57, 7, 1),
        (4, 2, 6),
        (14, 1, 8),
    ]
    for sx, sy, offset in stars:
        phase = (tick + offset) % 12
        if phase < 3:
            put_char(canvas, sx, sy, "✧", ICE_CYAN)
        elif phase < 8:
            put_char(canvas, sx, sy, "·", STAR_DIM)
        else:
            put_char(canvas, sx, sy, ".", STAR_DIM)


def draw_ground(canvas: list[list[tuple[str, str]]]) -> None:
    """Draw the cozy wooden table on the left and snowy drift on the right."""
    # Wooden table surface under the teapot (cols 0..27)
    put_text(canvas, 0, 16, "═" * 28, WOOD)
    put_text(canvas, 0, 17, "  ║                    ║    ", DARK_WOOD)
    # Coaster / trivet under teapot
    put_text(canvas, 6, 15, "╰──────────╯", GOLD)

    # Snowy windowsill / snowdrift on the right (cols 28..59)
    snow_top = "⣀⣤⣶███⣶⣤⣀⣀⣤⣶███⣶⣤⣀⣀⣤⣶███⣶⣤⣀⣀⣤"
    put_text(canvas, 28, 16, snow_top[: WIDTH - 28], ICE_CYAN)
    put_text(canvas, 28, 17, "░▒▓████████████████████████████▓", SNOW_WHITE)


def draw_teapot(canvas: list[list[tuple[str, str]]], tick: int) -> None:
    """Draw a festive red-and-gold Christmas teapot on the left."""
    # Lid knob
    put_text(canvas, 10, 6, "╭──╮", GOLD)
    put_text(canvas, 9, 7, "╭┴──┴╮", GOLD)

    # Upper body
    put_text(canvas, 7, 8, "╭─┤", BRIGHT_RED)
    put_text(canvas, 10, 8, " ✦  ", GOLD)
    put_text(canvas, 14, 8, "├─╮", BRIGHT_RED)

    # Mid body + handle + spout opening
    put_text(canvas, 4, 9, "╭──╯", RED)
    put_text(canvas, 8, 9, "│", BRIGHT_RED)
    put_text(canvas, 9, 9, " ❄  ❄ ", WARM_WHITE)
    put_text(canvas, 15, 9, "│", BRIGHT_RED)
    put_text(canvas, 16, 9, "╰╮", BRIGHT_RED)
    put_text(canvas, 20, 9, "╭─", GOLD)

    # Handle curve + body band + spout throat
    put_text(canvas, 2, 10, "╭╯", RED)
    put_text(canvas, 5, 10, "╭──┤", RED)
    put_text(canvas, 9, 10, "──────", GOLD)
    put_text(canvas, 15, 10, "│", RED)
    put_text(canvas, 16, 10, "╰──╯╱", BRIGHT_RED)

    # Lower body + handle
    put_text(canvas, 2, 11, "│", DARK_RED)
    put_text(canvas, 5, 11, "│", DARK_RED)
    put_text(canvas, 8, 11, "│      │", RED)
    put_text(canvas, 17, 11, "╭─╯", RED)

    # Base curve
    put_text(canvas, 2, 12, "╰╮", DARK_RED)
    put_text(canvas, 5, 12, "╰──┤", DARK_RED)
    put_text(canvas, 9, 12, "      ", DARK_RED)
    put_text(canvas, 15, 12, "├────╯", DARK_RED)

    put_text(canvas, 3, 13, "╰────┴──────┴────╯", DARK_RED)
    put_text(canvas, 8, 14, "╰────────╯", GOLD)

    # Holly garnish on the table beside the teapot
    put_text(canvas, 21, 15, "❦", HOLLY_GREEN)
    put_text(canvas, 22, 15, "•", BRIGHT_RED)
    put_text(canvas, 23, 15, "❦", HOLLY_GREEN)

    # Warm glow puff right at the spout mouth
    puff = "≈" if tick % 2 == 0 else "~"
    put_char(canvas, int(SPOUT_X), int(SPOUT_Y), puff, WARM_WHITE)


def spawn_particles(particles: list[Particle], rng: random.Random, tick: int) -> None:
    """Spawn new steam particles from the teapot spout."""
    count = 2 if tick % 2 == 0 else 1
    for _ in range(count):
        particles.append(
            Particle(
                x=SPOUT_X + rng.uniform(0.0, 0.8),
                y=SPOUT_Y + rng.uniform(-0.4, 0.2),
                vx=rng.uniform(0.95, 1.45),
                vy=rng.uniform(-0.48, -0.22),
                age=0,
                phase_offset=rng.uniform(0.0, math.tau),
                variant=rng.randint(0, 11),
            )
        )


def render_canvas(canvas: list[list[tuple[str, str]]]) -> str:
    """Convert the 2D (char, color) grid into an ANSI-colored string."""
    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        last_color = ""
        for ch, color in row:
            if color != last_color:
                parts.append(color if color else RESET)
                last_color = color
            parts.append(ch)
        if last_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def build_frame(particles: list[Particle], tick: int) -> str:
    """Build a complete 60x18 frame string."""
    canvas = create_canvas(WIDTH, HEIGHT)
    draw_sky_stars(canvas, tick)
    draw_ground(canvas)
    draw_teapot(canvas, tick)

    for p in particles:
        px = int(round(p.x))
        py = int(round(p.y))
        if 0 <= px < WIDTH and 0 <= py < HEIGHT - 2:
            ch, color = p.glyph_and_color()
            put_char(canvas, px, py, ch, color)

    return render_canvas(canvas)


def generate_once_frame(seed: int = 42, steps: int = 48) -> str:
    """Simulate a fixed number of steps and return one finished 60x18 frame."""
    rng = random.Random(seed)
    particles: list[Particle] = []
    for tick in range(steps):
        spawn_particles(particles, rng, tick)
        for p in particles:
            p.step(tick)
        particles = [p for p in particles if p.is_alive()]
    return build_frame(particles, steps)


def run_animation() -> None:
    """Run the continuous terminal animation until Ctrl+C or SIGTERM."""
    rng = random.Random()
    particles: list[Particle] = []
    tick = 0
    running = True

    def handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, handle_sigterm)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while running:
            spawn_particles(particles, rng, tick)
            for p in particles:
                p.step(tick)
            particles = [p for p in particles if p.is_alive()]

            frame = build_frame(particles, tick)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(FPS_DELAY)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A cozy teapot pouring steam that turns into snowflakes."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the teapot steam-to-snowflakes program."""
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(generate_once_frame() + "\n")
        sys.stdout.flush()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
