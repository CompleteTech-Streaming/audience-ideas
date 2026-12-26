#!/usr/bin/env python3
"""A paper boat sailing through a rain of stars."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import random
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
WATER_TOP = 12
FPS = 12

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
CURSOR_HOME = "\x1b[H"

# 256-color palette
C_WHITE = 255
C_PAPER_LIGHT = 254
C_PAPER_MID = 251
C_PAPER_FOLD = 146
C_PAPER_SHADOW = 103
C_MOON = 229
C_MOON_DIM = 186
C_GOLD_BRIGHT = 220
C_GOLD_SOFT = 222
C_GOLD_DIM = 178
C_CYAN_STAR = 159
C_CYAN_DIM = 73
C_ROSE_STAR = 218
C_ROSE_DIM = 175
C_BG_STAR_BRIGHT = 195
C_BG_STAR_DIM = 60
C_WATER_CREST = 81
C_WATER_TOP = 39
C_WATER_MID = 32
C_WATER_DEEP = 25
C_WATER_ABYSS = 18

# Paper boat sprite: (row_offset, text, color_per_char)
BOAT_SPRITE = [
    (0, "      /\\      ", (0, 0, 0, 0, 0, 0, C_WHITE, C_PAPER_LIGHT, 0, 0, 0, 0, 0, 0)),
    (1, "     /  \\     ", (0, 0, 0, 0, 0, C_WHITE, 0, 0, C_PAPER_MID, 0, 0, 0, 0, 0)),
    (2, "    / /\\ \\    ", (0, 0, 0, 0, C_WHITE, 0, C_PAPER_LIGHT, C_PAPER_FOLD, 0, C_PAPER_MID, 0, 0, 0, 0)),
    (
        3,
        "___/__\\/__\\___",
        (
            C_PAPER_LIGHT,
            C_PAPER_LIGHT,
            C_PAPER_LIGHT,
            C_WHITE,
            C_PAPER_MID,
            C_PAPER_MID,
            C_PAPER_FOLD,
            C_PAPER_FOLD,
            C_PAPER_MID,
            C_PAPER_MID,
            C_PAPER_SHADOW,
            C_PAPER_LIGHT,
            C_PAPER_LIGHT,
            C_PAPER_LIGHT,
        ),
    ),
    (
        4,
        "\\  \\______/  /",
        (
            C_PAPER_FOLD,
            0,
            0,
            C_PAPER_SHADOW,
            C_PAPER_FOLD,
            C_PAPER_FOLD,
            C_PAPER_FOLD,
            C_PAPER_FOLD,
            C_PAPER_FOLD,
            C_PAPER_FOLD,
            C_PAPER_SHADOW,
            0,
            0,
            C_PAPER_SHADOW,
        ),
    ),
    (
        5,
        " \\__________/ ",
        (
            0,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            C_PAPER_SHADOW,
            0,
        ),
    ),
]

MOON_SPRITE = [
    (1, 50, " _.-.", C_MOON),
    (2, 49, "(  .-`", C_MOON),
    (3, 50, " `-'", C_MOON_DIM),
]

STAR_PALETTES = [
    ("★", C_GOLD_BRIGHT, C_GOLD_SOFT, C_GOLD_DIM),
    ("✦", C_GOLD_BRIGHT, C_GOLD_SOFT, C_GOLD_DIM),
    ("✧", C_CYAN_STAR, C_CYAN_DIM, C_BG_STAR_DIM),
    ("✦", C_ROSE_STAR, C_ROSE_DIM, C_BG_STAR_DIM),
    ("*", C_WHITE, C_GOLD_SOFT, C_GOLD_DIM),
]


@dataclass
class FallingStar:
    """A single falling star with a fading diagonal trail."""

    x: float
    y: float
    vx: float
    vy: float
    length: int
    head_char: str
    head_color: int
    mid_color: int
    tail_color: int


@dataclass
class WaterRipple:
    """A brief golden sparkle where a falling star meets the water."""

    x: int
    y: int
    age: int
    max_age: int
    color: int


class StarBoatScene:
    """Manages state and rendering for the paper boat and star rain."""

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.tick = 0
        self.stars: list[FallingStar] = []
        self.ripples: list[WaterRipple] = []
        self.bg_stars = [
            (
                self.rng.randint(0, WIDTH - 1),
                self.rng.randint(0, WATER_TOP - 2),
                self.rng.randint(0, 20),
            )
            for _ in range(22)
        ]
        # Pre-seed a few falling stars at varied heights.
        for _ in range(14):
            star = self._spawn_star(y=self.rng.uniform(0.0, WATER_TOP - 1.0))
            self.stars.append(star)

    def _spawn_star(self, y: float = 0.0) -> FallingStar:
        head_char, head_c, mid_c, tail_c = self.rng.choice(STAR_PALETTES)
        return FallingStar(
            x=self.rng.uniform(2.0, WIDTH + 6.0),
            y=y,
            vx=-self.rng.uniform(0.28, 0.52),
            vy=self.rng.uniform(0.45, 0.85),
            length=self.rng.randint(3, 5),
            head_char=head_char,
            head_color=head_c,
            mid_color=mid_c,
            tail_color=tail_c,
        )

    def step(self) -> None:
        """Advance the animation by one frame."""
        self.tick += 1

        next_stars: list[FallingStar] = []
        for star in self.stars:
            star.x += star.vx
            star.y += star.vy
            if star.y >= WATER_TOP:
                if 0 <= int(round(star.x)) < WIDTH:
                    self.ripples.append(
                        WaterRipple(
                            x=int(round(star.x)),
                            y=WATER_TOP,
                            age=0,
                            max_age=self.rng.randint(5, 8),
                            color=star.head_color,
                        )
                    )
                continue
            if star.x < -6:
                continue
            next_stars.append(star)
        self.stars = next_stars

        # Keep a steady rain of stars.
        target_stars = 16
        while len(self.stars) < target_stars:
            self.stars.append(self._spawn_star(y=self.rng.uniform(-2.0, 0.5)))

        self.ripples = [
            WaterRipple(r.x, r.y, r.age + 1, r.max_age, r.color)
            for r in self.ripples
            if r.age + 1 < r.max_age
        ]

    def _boat_position(self) -> tuple[int, int]:
        """Return (top_left_x, hull_top_y) for the paper boat."""
        drift_x = int(round(math.sin(self.tick * 0.08) * 3.0))
        bob_y = int(round(math.sin(self.tick * 0.25) * 0.6))
        return 21 + drift_x, 8 + bob_y

    def render(self) -> str:
        """Render the current frame as an ANSI-colored 60x18 string."""
        chars = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]
        colors = [[0 for _ in range(WIDTH)] for _ in range(HEIGHT)]

        def put(x: int, y: int, ch: str, color: int) -> None:
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                chars[y][x] = ch
                colors[y][x] = color

        # 1. Background twinkling stars (skip moon area)
        for bx, by, phase in self.bg_stars:
            if 48 <= bx <= 56 and 1 <= by <= 3:
                continue
            twinkle = (self.tick + phase) % 16
            if twinkle < 3:
                put(bx, by, "·", C_BG_STAR_BRIGHT)
            elif twinkle < 10:
                put(bx, by, ".", C_BG_STAR_DIM)
            elif twinkle == 12:
                put(bx, by, "+", C_BG_STAR_BRIGHT)

        # 2. Crescent moon
        for my, mx, text, color in MOON_SPRITE:
            for idx, ch in enumerate(text):
                if ch != " ":
                    put(mx + idx, my, ch, color)

        # 3. Falling star rain (trails first, then heads)
        for star in self.stars:
            for step_i in range(star.length, 0, -1):
                tx = int(round(star.x - star.vx * step_i * 1.15))
                ty = int(round(star.y - star.vy * step_i * 1.15))
                if ty >= WATER_TOP:
                    continue
                if step_i == 1:
                    trail_ch = "╲" if star.vx > 0 else "╱"
                    trail_c = star.mid_color
                elif step_i == 2:
                    trail_ch = "·"
                    trail_c = star.mid_color
                else:
                    trail_ch = "."
                    trail_c = star.tail_color
                put(tx, ty, trail_ch, trail_c)

            hx = int(round(star.x))
            hy = int(round(star.y))
            if hy < WATER_TOP:
                put(hx, hy, star.head_char, star.head_color)

        # 4. Water surface & ocean layers
        wave_chars = ("~", "∼", "≈", "─")
        row_colors = [
            C_WATER_CREST,
            C_WATER_TOP,
            C_WATER_MID,
            C_WATER_MID,
            C_WATER_DEEP,
            C_WATER_ABYSS,
        ]
        for wy in range(WATER_TOP, HEIGHT):
            depth = wy - WATER_TOP
            base_color = row_colors[min(depth, len(row_colors) - 1)]
            speed = 1 if depth % 2 == 0 else 2
            for wx in range(WIDTH):
                pattern = (wx + self.tick // speed + depth * 5) % 9
                if depth == 0:
                    ch = wave_chars[pattern % 3] if pattern in (0, 2, 5, 7) else "─"
                    put(wx, wy, ch, C_WATER_CREST if pattern in (0, 5) else C_WATER_TOP)
                else:
                    if pattern in (1, 5):
                        ch = "~" if depth < 3 else "∼"
                        put(wx, wy, ch, base_color)
                    elif pattern == 3 and (wx + self.tick + depth) % 13 == 0:
                        put(wx, wy, "·", C_GOLD_DIM if depth < 3 else C_WATER_TOP)

        # 5. Water ripples from stars hitting the surface
        for ripple in self.ripples:
            if ripple.age < 2:
                put(ripple.x, ripple.y, "✧", ripple.color)
            elif ripple.age < 4:
                put(ripple.x - 1, ripple.y, "~", ripple.color)
                put(ripple.x, ripple.y, "·", C_WHITE)
                put(ripple.x + 1, ripple.y, "~", ripple.color)
            else:
                put(ripple.x - 2, ripple.y, "·", C_CYAN_DIM)
                put(ripple.x + 2, ripple.y, "·", C_CYAN_DIM)

        # 6. Paper boat and gentle wake
        boat_x, boat_y = self._boat_position()
        wake_y = boat_y + 4
        for offset in range(1, 9):
            wx = boat_x - offset
            if 0 <= wx < WIDTH and WATER_TOP <= wake_y < HEIGHT:
                wake_ch = "∼" if (offset + self.tick) % 3 == 0 else "·"
                put(wx, wake_y, wake_ch, C_WATER_CREST if offset < 4 else C_CYAN_DIM)

        for row_offset, text, row_cols in BOAT_SPRITE:
            ry = boat_y + row_offset
            stripped = text.strip()
            if not stripped:
                continue
            left_bound = text.find(stripped[0])
            right_bound = text.rfind(stripped[-1])

            for idx, ch in enumerate(text):
                if ch == " ":
                    # Keep the interior of the paper boat opaque over water/stars.
                    if left_bound < idx < right_bound:
                        put(boat_x + idx, ry, " ", 0)
                    continue
                put(boat_x + idx, ry, ch, row_cols[idx])

        # Convert grid to ANSI string
        lines: list[str] = []
        for y in range(HEIGHT):
            parts: list[str] = []
            active_color = 0
            for x in range(WIDTH):
                c = colors[y][x]
                if c != active_color:
                    if c == 0:
                        parts.append(RESET)
                    else:
                        parts.append(f"\x1b[38;5;{c}m")
                    active_color = c
                parts.append(chars[y][x])
            if active_color != 0:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def render_once(seed: int = 42, warmup_frames: int = 28) -> str:
    """Create a finished single-frame picture."""
    scene = StarBoatScene(seed=seed)
    for _ in range(warmup_frames):
        scene.step()
    return scene.render()


def run_animation(max_frames: int = 0, seed: int = 42) -> int:
    """Run the terminal animation until Ctrl+C or max_frames is reached."""
    scene = StarBoatScene(seed=seed)
    interrupted = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal interrupted
        interrupted = True

    prev_handler = signal.signal(signal.SIGINT, handle_sigint)
    is_tty = sys.stdout.isatty()
    try:
        if is_tty:
            sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR)
            sys.stdout.flush()

        frame_count = 0
        while not interrupted:
            frame = scene.render()
            if is_tty:
                sys.stdout.write(CURSOR_HOME + frame)
            else:
                sys.stdout.write(frame + "\n")
            sys.stdout.flush()

            frame_count += 1
            if max_frames > 0 and frame_count >= max_frames:
                break

            scene.step()
            time.sleep(1.0 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        if is_tty:
            sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        else:
            sys.stdout.write(RESET)
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A paper boat sailing through a rain of stars."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=0,
        help="Optional number of frames to run before exiting (0 = infinite).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        print(render_once())
        return 0
    return run_animation(max_frames=max(0, args.frames))


if __name__ == "__main__":
    raise SystemExit(main())
