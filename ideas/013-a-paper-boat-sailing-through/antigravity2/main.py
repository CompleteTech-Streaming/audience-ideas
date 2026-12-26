#!/usr/bin/env python3
"""A paper boat sailing through a rain of stars."""

from __future__ import annotations

import argparse
import math
import random
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
WATER_ROW = 12

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
ALT_SCREEN_ON = "\033[?1049h"
ALT_SCREEN_OFF = "\033[?1049l"
CLEAR_SCREEN = "\033[2J\033[H"
CURSOR_HOME = "\033[H"

# 256-colour ANSI palette for a rich night sky, warm stars, and deep sea
COL_SKY_STAR = "\033[38;5;67m"       # dim slate blue
COL_SKY_SPARK = "\033[38;5;111m"     # soft periwinkle
COL_MOON = "\033[38;5;229m"          # pale buttercream
COL_MOON_GLOW = "\033[38;5;186m"     # soft warm gold
COL_STAR_HEAD = "\033[1;38;5;220m"   # bright gold
COL_STAR_ALT = "\033[1;38;5;159m"    # bright ice-cyan
COL_STAR_TRAIL1 = "\033[38;5;214m"   # amber trail
COL_STAR_TRAIL2 = "\033[38;5;137m"   # muted bronze trail
COL_STAR_CY_TRAIL = "\033[38;5;75m"  # sky-blue trail
COL_BOAT_SAIL = "\033[1;38;5;255m"   # crisp white paper
COL_BOAT_FOLD = "\033[38;5;153m"     # cool paper crease
COL_BOAT_HULL = "\033[38;5;252m"     # light silver paper
COL_BOAT_SHADE = "\033[38;5;110m"    # hull shadow
COL_BOAT_LANTERN = "\033[1;38;5;221m"
COL_WAVE_CREST = "\033[38;5;75m"     # bright seafoam blue
COL_WAVE_MID = "\033[38;5;33m"       # ocean blue
COL_WAVE_DEEP = "\033[38;5;24m"      # deep midnight teal
COL_RIPPLE = "\033[1;38;5;228m"      # starlight splash on water
COL_WAKE = "\033[38;5;117m"          # boat wake
COL_CAPTION = "\033[38;5;103m"       # muted twilight lavender

ANSI_RE = re.compile(r"\033\[[0-9;?]*[A-Za-z]")

BOAT_LINES = [
    "        /\\        ",
    "       /  \\       ",
    "      / /\\ \\      ",
    "  ___/_/  \\_\\___  ",
    "  \\   \\____/   /  ",
    "   \\__________/   ",
]

MOON_SPRITE = [
    (50, 1, "⢀⣴⠿", COL_MOON),
    (49, 2, "⣾⠏", COL_MOON),
    (49, 3, "⢿⣄", COL_MOON),
    (50, 4, "⠙⠿", COL_MOON),
]


@dataclass
class FallingStar:
    """A single shooting star falling diagonally through the night sky."""

    x: float
    y: float
    vx: float
    vy: float
    length: int
    glyph: str
    is_cyan: bool = False


@dataclass
class Ripple:
    """A starlight ripple expanding on the water surface."""

    x: int
    y: int
    age: int
    max_age: int = 8


@dataclass
class BgStar:
    """A twinkling background star in the night sky."""

    x: int
    y: int
    phase: int
    glyph: str


class StarBoatScene:
    """Manages state and rendering for the paper boat and star-rain scene."""

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.frame = 0
        self.bg_stars = self._init_bg_stars()
        self.falling_stars: list[FallingStar] = []
        self.ripples: list[Ripple] = []
        self._seed_initial_stars()

    def _init_bg_stars(self) -> list[BgStar]:
        stars: list[BgStar] = []
        glyphs = ("·", ".", "˙", "˚", "✦")
        used: set[tuple[int, int]] = set()
        for _ in range(34):
            x = self.rng.randint(0, WIDTH - 1)
            y = self.rng.randint(0, WATER_ROW - 2)
            # Keep clear of moon area
            if 47 <= x <= 55 and 0 <= y <= 5:
                continue
            if (x, y) in used:
                continue
            used.add((x, y))
            stars.append(BgStar(x=x, y=y, phase=self.rng.randint(0, 20), glyph=self.rng.choice(glyphs)))
        return stars

    def _seed_initial_stars(self) -> None:
        for _ in range(10):
            self.step()

    def _spawn_star(self) -> None:
        x = self.rng.uniform(4.0, WIDTH + 8.0)
        y = self.rng.uniform(-1.0, 2.0)
        vx = self.rng.uniform(-0.85, -0.45)
        vy = self.rng.uniform(0.55, 0.85)
        length = self.rng.randint(3, 5)
        glyph = self.rng.choice(("★", "✦", "✶", "*"))
        is_cyan = self.rng.random() < 0.35
        self.falling_stars.append(
            FallingStar(x=x, y=y, vx=vx, vy=vy, length=length, glyph=glyph, is_cyan=is_cyan)
        )

    def step(self) -> None:
        """Advance the animation by one frame."""
        self.frame += 1

        if self.rng.random() < 0.42 and len(self.falling_stars) < 14:
            self._spawn_star()

        next_stars: list[FallingStar] = []
        for star in self.falling_stars:
            star.x += star.vx
            star.y += star.vy
            if star.y >= WATER_ROW:
                ix = int(round(star.x))
                if 0 <= ix < WIDTH:
                    self.ripples.append(Ripple(x=ix, y=WATER_ROW + (1 if self.rng.random() < 0.4 else 0), age=0))
            elif star.x >= -6:
                next_stars.append(star)
        self.falling_stars = next_stars

        next_ripples: list[Ripple] = []
        for ripple in self.ripples:
            ripple.age += 1
            if ripple.age <= ripple.max_age:
                next_ripples.append(ripple)
        self.ripples = next_ripples

    def render(self) -> str:
        """Render the current frame as an ANSI-coloured 60x18 string."""
        chars = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]
        colors = [["" for _ in range(WIDTH)] for _ in range(HEIGHT)]

        def put(x: int, y: int, ch: str, col: str = "") -> None:
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                chars[y][x] = ch
                colors[y][x] = col

        # 1. Background twinkling stars
        for s in self.bg_stars:
            tick = (self.frame + s.phase) % 18
            if tick < 12:
                col = COL_SKY_SPARK if tick in (3, 4, 5) else COL_SKY_STAR
                ch = s.glyph if tick in (4, 5) else ("·" if s.glyph == "✦" else s.glyph)
                put(s.x, s.y, ch, col)

        # 2. Crescent moon
        moon_glow = [(47, 2, "·"), (54, 1, "·"), (54, 4, "·"), (47, 3, "˙")]
        for mx, my, mch in moon_glow:
            if (self.frame // 4 + mx) % 3 != 0:
                put(mx, my, mch, COL_MOON_GLOW)
        for mx, my, text, col in MOON_SPRITE:
            for i, ch in enumerate(text):
                put(mx + i, my, ch, col)

        # 3. Water layers (rows WATER_ROW .. HEIGHT - 2)
        for y in range(WATER_ROW, HEIGHT - 1):
            depth = y - WATER_ROW
            for x in range(WIDTH):
                wave_val = math.sin((x + self.frame * (0.55 + depth * 0.14)) * 0.28 + depth * 1.7)
                shimmer = math.cos((x * 0.43 - self.frame * 0.31) + depth * 2.1)
                if depth == 0:
                    ch = "~" if wave_val > 0.1 else ("∼" if wave_val > -0.45 else "─")
                    col = COL_WAVE_CREST
                elif depth == 1:
                    if wave_val > 0.25:
                        ch, col = "≈", COL_WAVE_MID
                    elif shimmer > 0.65:
                        ch, col = "~", COL_WAVE_CREST
                    elif wave_val > -0.35:
                        ch, col = "~", COL_WAVE_MID
                    else:
                        ch, col = "·", COL_WAVE_DEEP
                elif depth == 2:
                    if wave_val > 0.3:
                        ch, col = "~", COL_WAVE_MID
                    elif shimmer > 0.55:
                        ch, col = "∼", COL_WAVE_MID
                    elif wave_val < -0.5:
                        ch, col = "─", COL_WAVE_DEEP
                    else:
                        ch, col = " ", ""
                else:
                    if wave_val > 0.4:
                        ch, col = "≈", COL_WAVE_DEEP
                    elif shimmer > 0.6:
                        ch, col = "~", COL_WAVE_DEEP
                    elif wave_val < -0.55:
                        ch, col = "─", COL_WAVE_DEEP
                    else:
                        ch, col = " ", ""
                put(x, y, ch, col)

        # Moon reflection on water
        for ry in range(WATER_ROW + 1, HEIGHT - 1):
            shimmer_x = 50 + int(round(math.sin(self.frame * 0.35 + ry) * 1.5))
            if (self.frame + ry) % 2 == 0:
                put(shimmer_x, ry, "∼", COL_MOON_GLOW)
                put(shimmer_x + 1, ry, "·", COL_MOON)

        # 4. Falling stars (rain of stars)
        for star in self.falling_stars:
            hx = int(round(star.x))
            hy = int(round(star.y))
            head_col = COL_STAR_ALT if star.is_cyan else COL_STAR_HEAD
            for step in range(1, star.length + 1):
                tx = int(round(star.x - star.vx * step * 0.85))
                ty = int(round(star.y - star.vy * step * 0.85))
                if 0 <= ty < WATER_ROW:
                    if step == 1:
                        tch = "/" if star.vx < -0.3 else "|"
                        tcol = COL_STAR_CY_TRAIL if star.is_cyan else COL_STAR_TRAIL1
                    elif step == 2:
                        tch = "·"
                        tcol = COL_STAR_CY_TRAIL if star.is_cyan else COL_STAR_TRAIL2
                    else:
                        tch = "."
                        tcol = COL_SKY_SPARK
                    put(tx, ty, tch, tcol)
            if 0 <= hy < WATER_ROW:
                put(hx, hy, star.glyph, head_col)

        # 5. Water ripples where stars landed
        for r in self.ripples:
            if r.age <= 2:
                put(r.x, r.y, "✦", COL_RIPPLE)
                put(r.x - 1, r.y, "(", COL_STAR_TRAIL1)
                put(r.x + 1, r.y, ")", COL_STAR_TRAIL1)
            elif r.age <= 5:
                put(r.x - 2, r.y, "~", COL_RIPPLE)
                put(r.x, r.y, "o", COL_STAR_ALT)
                put(r.x + 2, r.y, "~", COL_RIPPLE)
            else:
                put(r.x - 3, r.y, "·", COL_WAKE)
                put(r.x + 3, r.y, "·", COL_WAKE)

        # 6. Paper boat (bobbing gently on the waves)
        bob = 1 if math.sin(self.frame * 0.3) > 0.25 else 0
        boat_x = 18 + int(round(math.sin(self.frame * 0.08) * 2))
        boat_y = WATER_ROW - 5 + bob

        # Boat wake behind the stern
        wake_y = WATER_ROW + bob
        for wx, wch in ((boat_x - 2, "~"), (boat_x - 4, "·"), (boat_x - 6, "~"), (boat_x - 9, "·")):
            if (self.frame + wx) % 3 != 0:
                put(wx, wake_y, wch, COL_WAKE)

        for row_idx, line in enumerate(BOAT_LINES):
            y = boat_y + row_idx
            left_edge = min((i for i, c in enumerate(line) if c != " "), default=len(line))
            right_edge = max((i for i, c in enumerate(line) if c != " "), default=-1)
            for col_idx, ch in enumerate(line):
                if col_idx < left_edge or col_idx > right_edge:
                    continue
                x = boat_x + col_idx
                if ch == " ":
                    # Keep the paper boat interior opaque so stars pass behind it
                    put(x, y, " ", "")
                    continue
                if row_idx < 3:
                    col = COL_BOAT_FOLD if (row_idx == 2 and col_idx in (8, 9)) else COL_BOAT_SAIL
                elif row_idx == 3:
                    col = COL_BOAT_SAIL if ch in ("/", "\\") else COL_BOAT_FOLD
                elif row_idx == 4:
                    col = COL_BOAT_HULL
                else:
                    col = COL_BOAT_SHADE
                put(x, y, ch, col)

        # Tiny warm star-lantern at the boat's bow
        lantern_ch = "✦" if (self.frame // 3) % 2 == 0 else "✧"
        put(boat_x + 16, boat_y + 3, lantern_ch, COL_BOAT_LANTERN)

        # Waterline lapping against the hull
        hull_water_y = boat_y + 5
        for wx in range(boat_x + 2, boat_x + 16, 3):
            put(wx + (self.frame % 2), hull_water_y + 1, "≈", COL_WAVE_CREST)

        # 7. Caption row (row 17)
        caption = "✦  a paper boat sailing through a rain of stars  ✦"
        cap_x = (WIDTH - len(caption)) // 2
        for i, ch in enumerate(caption):
            col = COL_STAR_HEAD if ch == "✦" else COL_CAPTION
            put(cap_x + i, HEIGHT - 1, ch, col)

        # Build ANSI-optimised lines
        out_lines: list[str] = []
        for y in range(HEIGHT):
            parts: list[str] = []
            cur_col = ""
            for x in range(WIDTH):
                col = colors[y][x]
                ch = chars[y][x]
                if col != cur_col:
                    parts.append(col if col else RESET)
                    cur_col = col
                parts.append(ch)
            if cur_col:
                parts.append(RESET)
            out_lines.append("".join(parts))

        return "\n".join(out_lines)


def visible_length(text: str) -> int:
    """Return the printable character length of a line without ANSI codes."""
    return len(ANSI_RE.sub("", text))


def run_once(frame_index: int = 24) -> str:
    """Advance the scene to a scenic frame, print it once, and return it."""
    scene = StarBoatScene(seed=42)
    for _ in range(frame_index):
        scene.step()
    output = scene.render()
    print(output)
    return output


def run_animation(fps: float = 12.0) -> None:
    """Run the continuous terminal animation until Ctrl+C."""
    scene = StarBoatScene(seed=42)
    delay = 1.0 / fps
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, handle_sigint)
    is_tty = sys.stdout.isatty()

    try:
        if is_tty:
            sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR + CLEAR_SCREEN)
            sys.stdout.flush()
        while not stop:
            frame_str = scene.render()
            if is_tty:
                sys.stdout.write(CURSOR_HOME + frame_str)
            else:
                sys.stdout.write(frame_str + "\n")
            sys.stdout.flush()
            scene.step()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        if is_tty:
            sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        else:
            sys.stdout.write(RESET)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="A paper boat sailing through a rain of stars.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished coloured picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Program entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
