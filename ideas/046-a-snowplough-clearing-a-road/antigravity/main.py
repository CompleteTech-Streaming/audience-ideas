#!/usr/bin/env python3
"""A snowplough clearing a road while more snow keeps falling."""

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
FPS = 12

# ANSI color codes (standard 16-color + bright variants for wide compatibility)
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

BLACK = "\x1b[30m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
CYAN = "\x1b[36m"
WHITE = "\x1b[37m"

BRIGHT_BLACK = "\x1b[90m"
BRIGHT_RED = "\x1b[91m"
BRIGHT_GREEN = "\x1b[92m"
BRIGHT_YELLOW = "\x1b[93m"
BRIGHT_BLUE = "\x1b[94m"
BRIGHT_CYAN = "\x1b[96m"
BRIGHT_WHITE = "\x1b[97m"

BG_BLUE = "\x1b[44m"
BG_BLACK = "\x1b[40m"

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME_CURSOR = "\x1b[H"


@dataclass
class Flake:
    """A single falling snowflake."""

    x: float
    y: float
    vy: float
    phase: float
    char: str
    bright: bool


@dataclass
class SprayParticle:
    """A snow particle thrown off the plough blade."""

    x: float
    y: float
    vx: float
    vy: float
    life: int
    char: str


class Canvas:
    """Fixed 60x18 character + ANSI-color cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color if inside bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_str(self, x: int, y: int, text: str, color: str = "") -> None:
        """Place a string horizontally starting at (x, y)."""
        for idx, ch in enumerate(text):
            self.put(x + idx, y, ch, color)

    def render(self, use_color: bool = True) -> str:
        """Render the canvas into newline-separated lines."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            if not use_color:
                lines.append("".join(row_chars))
                continue

            parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                c = row_colors[x]
                if c != current_color:
                    if current_color:
                        parts.append(RESET)
                    if c:
                        parts.append(c)
                    current_color = c
                parts.append(row_chars[x])
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def snow_char_and_color(depth: float, lit: bool = False) -> tuple[str, str]:
    """Map snow depth (0..4) to a display character and ANSI color."""
    if depth < 0.25:
        return (" ", "")
    if depth < 0.85:
        return (".", BRIGHT_YELLOW if lit else BRIGHT_BLACK)
    if depth < 1.65:
        return ("░", BRIGHT_YELLOW if lit else WHITE)
    if depth < 2.60:
        return ("▒", BRIGHT_YELLOW if lit else BRIGHT_WHITE)
    if depth < 3.40:
        return ("▓", BRIGHT_YELLOW if lit else BRIGHT_WHITE)
    return ("█", BRIGHT_YELLOW if lit else BRIGHT_WHITE)


class SnowploughScene:
    """Simulation of a snowplough clearing a two-lane winter road."""

    def __init__(self, seed: int = 2026) -> None:
        self.rng = random.Random(seed)
        self.tick = 0

        # Road snow depth per column for upper lane (rows 10-11),
        # center line (row 12), and lower lane (rows 13-14).
        self.upper_snow: list[float] = [1.4 + 0.6 * math.sin(x * 0.18) for x in range(WIDTH)]
        self.lower_snow: list[float] = [2.4 + 0.7 * math.cos(x * 0.15) for x in range(WIDTH)]
        self.center_snow: list[float] = [1.8 for _ in range(WIDTH)]

        # Pushed snow berms along upper (row 9) and lower (row 15) shoulders.
        self.upper_berm: list[float] = [1.2 for _ in range(WIDTH)]
        self.lower_berm: list[float] = [1.2 for _ in range(WIDTH)]

        # Plough state: starts entering lower lane from left, driving right.
        self.plough_x: float = -10.0
        self.plough_dir: int = 1  # +1 = right on lower lane, -1 = left on upper lane
        self.plough_speed: float = 0.85

        self.flakes: list[Flake] = []
        self._init_flakes(42)
        self.spray: list[SprayParticle] = []

        # Static star positions in sky rows 1..5
        self.stars: list[tuple[int, int, int]] = [
            (3, 1, 0),
            (11, 2, 3),
            (19, 1, 7),
            (28, 3, 2),
            (35, 1, 5),
            (44, 2, 9),
            (55, 1, 4),
            (8, 4, 6),
            (23, 2, 1),
            (49, 4, 8),
        ]

    def _init_flakes(self, count: int) -> None:
        chars = ["*", "*", "+", "·", "."]
        for _ in range(count):
            self.flakes.append(
                Flake(
                    x=self.rng.uniform(0, WIDTH - 1),
                    y=self.rng.uniform(1, 15),
                    vy=self.rng.uniform(0.28, 0.58),
                    phase=self.rng.uniform(0, math.tau),
                    char=self.rng.choice(chars),
                    bright=self.rng.random() < 0.45,
                )
            )

    def _spawn_spray(self, blade_x: int, lane_y: int, amount: float) -> None:
        """Spawn snow spray particles pushed off the plough blade."""
        count = min(4, max(1, int(amount * 1.5)))
        for _ in range(count):
            vx = self.plough_dir * self.rng.uniform(0.2, 0.9) + self.rng.uniform(-0.3, 0.3)
            vy = -self.rng.uniform(0.45, 0.95) if self.plough_dir == -1 else self.rng.uniform(0.35, 0.8)
            self.spray.append(
                SprayParticle(
                    x=float(blade_x),
                    y=float(lane_y),
                    vx=vx,
                    vy=vy,
                    life=self.rng.randint(3, 6),
                    char=self.rng.choice(["*", "+", "·", "~"]),
                )
            )

    def step(self) -> None:
        """Advance the simulation by one frame."""
        self.tick += 1

        # 1. Update falling snowflakes and accumulate snow on the road.
        for flake in self.flakes:
            flake.y += flake.vy
            flake.x += 0.22 * math.sin(self.tick * 0.14 + flake.phase) - 0.12
            if flake.x < 0:
                flake.x += WIDTH
            elif flake.x >= WIDTH:
                flake.x -= WIDTH

            col = int(flake.x) % WIDTH
            if flake.y >= 15.0:
                # Hit bottom verge; respawn at top sky.
                flake.y = self.rng.uniform(1.0, 2.2)
                flake.x = self.rng.uniform(0, WIDTH - 1)
            elif 10.0 <= flake.y < 12.0 and self.rng.random() < 0.35:
                self.upper_snow[col] = min(4.0, self.upper_snow[col] + 0.16)
            elif 12.0 <= flake.y < 13.0 and self.rng.random() < 0.30:
                self.center_snow[col] = min(3.5, self.center_snow[col] + 0.14)
            elif 13.0 <= flake.y < 15.0 and self.rng.random() < 0.35:
                self.lower_snow[col] = min(4.0, self.lower_snow[col] + 0.16)

        # Gentle background snowfall accumulation across all columns so snow keeps rising.
        for col in range(WIDTH):
            if self.rng.random() < 0.055:
                self.upper_snow[col] = min(4.0, self.upper_snow[col] + 0.08)
            if self.rng.random() < 0.055:
                self.lower_snow[col] = min(4.0, self.lower_snow[col] + 0.08)
            if self.rng.random() < 0.04:
                self.center_snow[col] = min(3.5, self.center_snow[col] + 0.07)

        # 2. Move the snowplough and clear snow under/ahead of its blade.
        self.plough_x += self.plough_dir * self.plough_speed
        px = int(round(self.plough_x))

        if self.plough_dir == 1:
            # Driving right on lower lane (rows 13-14); blade at px + 9..10.
            blade_cols = [px + 9, px + 10]
            for c in blade_cols:
                if 0 <= c < WIDTH:
                    cleared = self.lower_snow[c]
                    if cleared > 0.35:
                        self._spawn_spray(c, 14, cleared)
                        self.lower_berm[c] = min(3.8, self.lower_berm[c] + cleared * 0.18)
                    self.lower_snow[c] = 0.0
                    self.center_snow[c] = max(0.0, self.center_snow[c] - 1.2)
            # Clear under wheels too
            for c in range(px + 1, px + 9):
                if 0 <= c < WIDTH:
                    self.lower_snow[c] = 0.0

            if self.plough_x > WIDTH + 3:
                self.plough_dir = -1
                self.plough_x = float(WIDTH + 1)
        else:
            # Driving left on upper lane (rows 10-11); blade at px..px + 1.
            blade_cols = [px, px + 1]
            for c in blade_cols:
                if 0 <= c < WIDTH:
                    cleared = self.upper_snow[c]
                    if cleared > 0.35:
                        self._spawn_spray(c, 10, cleared)
                        self.upper_berm[c] = min(3.8, self.upper_berm[c] + cleared * 0.18)
                    self.upper_snow[c] = 0.0
                    self.center_snow[c] = max(0.0, self.center_snow[c] - 1.2)
            for c in range(px + 2, px + 10):
                if 0 <= c < WIDTH:
                    self.upper_snow[c] = 0.0

            if self.plough_x < -14:
                self.plough_dir = 1
                self.plough_x = -11.0

        # Slowly compact berms so they don't stay maxed forever
        for col in range(WIDTH):
            self.upper_berm[col] = max(0.8, self.upper_berm[col] - 0.005)
            self.lower_berm[col] = max(0.8, self.lower_berm[col] - 0.005)

        # 3. Update spray particles.
        next_spray: list[SprayParticle] = []
        for p in self.spray:
            p.x += p.vx
            p.y += p.vy
            p.life -= 1
            if p.life > 0 and 0 <= p.x < WIDTH and 0 <= p.y < HEIGHT:
                next_spray.append(p)
        self.spray = next_spray

    def cleared_percentage(self) -> int:
        """Return percentage of road columns currently mostly clear."""
        total = WIDTH * 2
        clear_score = 0.0
        for col in range(WIDTH):
            clear_score += max(0.0, 1.0 - self.upper_snow[col] / 3.0)
            clear_score += max(0.0, 1.0 - self.lower_snow[col] / 3.0)
        return int(round(100.0 * clear_score / total))

    def _draw_header(self, canvas: Canvas) -> None:
        pct = self.cleared_percentage()
        bar = f" * SNOWPLOUGH PATROL | Clear:{pct:3d}% | Snow: Heavy | Ctrl+C "
        padded = bar[:WIDTH].ljust(WIDTH)
        canvas.put_str(0, 0, padded, BG_BLUE + BRIGHT_WHITE + BOLD)

    def _draw_sky_and_scenery(self, canvas: Canvas) -> None:
        # Twinkling stars
        for sx, sy, phase in self.stars:
            twinkle = (self.tick + phase) % 10
            ch = "+" if twinkle < 3 else "·"
            col = BRIGHT_WHITE if twinkle < 3 else BRIGHT_BLACK
            canvas.put(sx, sy, ch, col)

        # Crescent moon in upper right
        canvas.put_str(50, 2, "_.-.", BRIGHT_YELLOW)
        canvas.put_str(49, 3, "(   )", BRIGHT_YELLOW)
        canvas.put_str(50, 4, "`-' ", BRIGHT_YELLOW)

        # Distant snow-capped hills (rows 4..6)
        hills = [
            (2, 5, "/\\"),
            (1, 6, "/  \\"),
            (15, 4, "/\\"),
            (14, 5, "/  \\"),
            (13, 6, "/    \\"),
            (37, 5, "/\\"),
            (36, 6, "/  \\"),
        ]
        for hx, hy, text in hills:
            canvas.put_str(hx, hy, text, BRIGHT_BLACK)
        # Snow caps on peaks
        canvas.put_str(2, 5, "/\\", BRIGHT_WHITE)
        canvas.put_str(15, 4, "/\\", BRIGHT_WHITE)
        canvas.put_str(37, 5, "/\\", BRIGHT_WHITE)

        # Pine trees along far roadside (rows 6..8), spaced cleanly away from cabin/lamps
        tree_xs = [6, 19, 23, 44, 55]
        for tx in tree_xs:
            canvas.put_str(tx, 6, " ^ ", BRIGHT_WHITE)
            canvas.put_str(tx, 7, "/▓\\", GREEN)
            canvas.put_str(tx - 1, 8, "/▓▓▓\\", GREEN)

        # Cozy little cabin with warm glowing window & chimney smoke (cols 30..35, rows 4..8)
        smoke_offset = (self.tick // 3) % 2
        canvas.put(34 + smoke_offset, 4, "~", BRIGHT_BLACK)
        canvas.put(34, 5, "s", BRIGHT_BLACK)
        canvas.put_str(30, 6, " /\\ ", RED)
        canvas.put(34, 6, "▄", BRIGHT_BLACK)  # chimney
        canvas.put_str(29, 7, "/▓▓▓\\", RED)
        canvas.put_str(29, 8, "│", YELLOW)
        canvas.put_str(30, 8, "■", BRIGHT_YELLOW)
        canvas.put_str(31, 8, "│", YELLOW)
        canvas.put_str(32, 8, "▒│", WHITE)

        # Streetlamps along far curb (cols 12, 39, 51 on rows 7..8)
        for lx in (12, 39, 51):
            canvas.put(lx, 7, "╤", BRIGHT_YELLOW)
            canvas.put(lx, 8, "│", BRIGHT_BLACK)
            canvas.put(lx - 1, 7, "·", YELLOW)
            canvas.put(lx + 1, 7, "·", YELLOW)

    def _draw_road(self, canvas: Canvas) -> None:
        px = int(round(self.plough_x))
        # Determine headlight beam columns ahead of the plough
        if self.plough_dir == 1:
            beam_lane = "lower"
            beam_cols = set(range(px + 11, px + 18))
        else:
            beam_lane = "upper"
            beam_cols = set(range(px - 7, px))

        for col in range(WIDTH):
            # Row 9: Upper snow berm
            ub = self.upper_berm[col]
            ub_ch = "▄" if ub >= 2.2 else ("▂" if ub >= 1.3 else "▁")
            canvas.put(col, 9, ub_ch, BRIGHT_WHITE if ub >= 2.0 else WHITE)

            # Rows 10-11: Upper lane
            u_lit = beam_lane == "upper" and col in beam_cols
            u_ch, u_col = snow_char_and_color(self.upper_snow[col], lit=u_lit)
            if u_ch == " " and u_lit:
                u_ch, u_col = "·", YELLOW
            canvas.put(col, 10, u_ch, u_col)
            canvas.put(col, 11, u_ch, u_col)

            # Row 12: Center dashed yellow line
            c_depth = self.center_snow[col]
            if c_depth < 0.7:
                if col % 4 in (0, 1):
                    canvas.put(col, 12, "─", BRIGHT_YELLOW)
                else:
                    canvas.put(col, 12, " ", "")
            else:
                c_ch, c_col = snow_char_and_color(c_depth, lit=False)
                canvas.put(col, 12, c_ch, c_col)

            # Rows 13-14: Lower lane
            l_lit = beam_lane == "lower" and col in beam_cols
            l_ch, l_col = snow_char_and_color(self.lower_snow[col], lit=l_lit)
            if l_ch == " " and l_lit:
                l_ch, l_col = "·", YELLOW
            canvas.put(col, 13, l_ch, l_col)
            canvas.put(col, 14, l_ch, l_col)

            # Row 15: Lower snow berm
            lb = self.lower_berm[col]
            lb_ch = "▀" if lb >= 2.2 else ("▄" if lb >= 1.3 else "▂")
            canvas.put(col, 15, lb_ch, BRIGHT_WHITE if lb >= 2.0 else WHITE)

    def _draw_foreground(self, canvas: Canvas) -> None:
        # Row 16-17: Snowy foreground verge, fence on left, little snowman on right
        for col in range(WIDTH):
            canvas.put(col, 17, "▀", WHITE)
        # Wooden snow fence on left (cols 2..18, row 16)
        fence = "┼───┼───┼───┼───┼"
        canvas.put_str(2, 16, fence, YELLOW)

        # Little snowman on right (cols 50..54, rows 15..17)
        canvas.put_str(50, 15, " ▄█▄ ", BRIGHT_BLACK)
        canvas.put_str(51, 16, "(", BRIGHT_WHITE)
        canvas.put(52, 16, "o", BRIGHT_BLACK)
        canvas.put(53, 16, ">", BRIGHT_RED)  # carrot nose
        canvas.put_str(50, 17, "(   )", BRIGHT_WHITE)

    def _draw_plough(self, canvas: Canvas) -> None:
        px = int(round(self.plough_x))
        beacon_on = (self.tick // 2) % 2 == 0
        beacon_ch = "*" if beacon_on else "+"
        beacon_col = BRIGHT_YELLOW + BOLD if beacon_on else YELLOW

        if self.plough_dir == 1:
            # Driving RIGHT on lower lane (rows 13-14)
            # Top row (row 13): salt spreader + cab + flashing beacon
            #   [████][▄▀▄]
            top_y = 13
            bot_y = 14
            canvas.put_str(px, top_y, " ████", YELLOW)
            canvas.put_str(px + 5, top_y, "▄", BRIGHT_RED)
            canvas.put(px + 6, top_y, beacon_ch, beacon_col)
            canvas.put_str(px + 7, top_y, "▄ ", BRIGHT_RED)

            # Bottom row (row 14): chassis, wheels, and angled steel blade
            canvas.put_str(px, bot_y, "▀", YELLOW)
            canvas.put(px + 1, bot_y, "O", BRIGHT_BLACK + BOLD)
            canvas.put_str(px + 2, bot_y, "▀▀▀", YELLOW)
            canvas.put(px + 5, bot_y, "O", BRIGHT_BLACK + BOLD)
            canvas.put_str(px + 6, bot_y, "▀", BRIGHT_RED)
            canvas.put(px + 7, bot_y, "═", BRIGHT_CYAN)
            canvas.put_str(px + 8, bot_y, "▌\\", BRIGHT_WHITE + BOLD)
            # Headlight glow right in front of cab
            canvas.put(px + 8, top_y, "►", BRIGHT_YELLOW + BOLD)
        else:
            # Driving LEFT on upper lane (rows 10-11)
            top_y = 10
            bot_y = 11
            canvas.put_str(px, top_y, "  ▄", BRIGHT_RED)
            canvas.put(px + 3, top_y, beacon_ch, beacon_col)
            canvas.put_str(px + 4, top_y, "▄████ ", YELLOW)

            canvas.put_str(px, bot_y, "/▐", BRIGHT_WHITE + BOLD)
            canvas.put(px + 2, bot_y, "═", BRIGHT_CYAN)
            canvas.put_str(px + 3, bot_y, "▀", BRIGHT_RED)
            canvas.put(px + 4, bot_y, "O", BRIGHT_BLACK + BOLD)
            canvas.put_str(px + 5, bot_y, "▀▀▀", YELLOW)
            canvas.put(px + 8, bot_y, "O", BRIGHT_BLACK + BOLD)
            canvas.put_str(px + 9, bot_y, "▀", YELLOW)
            # Headlight glow right in front of cab
            canvas.put(px + 1, top_y, "◄", BRIGHT_YELLOW + BOLD)

    def _draw_snowflakes(self, canvas: Canvas) -> None:
        for flake in self.flakes:
            fx = int(round(flake.x)) % WIDTH
            fy = int(round(flake.y))
            if 1 <= fy <= 16:
                color = BRIGHT_WHITE if flake.bright else CYAN
                canvas.put(fx, fy, flake.char, color)

    def _draw_spray(self, canvas: Canvas) -> None:
        for p in self.spray:
            canvas.put(int(round(p.x)), int(round(p.y)), p.char, BRIGHT_WHITE + BOLD)

    def render_frame(self, use_color: bool = True) -> str:
        """Render the current scene into a 60x18 string."""
        canvas = Canvas(WIDTH, HEIGHT)
        self._draw_sky_and_scenery(canvas)
        self._draw_road(canvas)
        self._draw_foreground(canvas)
        self._draw_snowflakes(canvas)
        self._draw_plough(canvas)
        self._draw_spray(canvas)
        self._draw_header(canvas)
        return canvas.render(use_color=use_color)


def run_once(steps: int = 44, use_color: bool = True) -> str:
    """Advance the scene to a representative mid-action frame and return it."""
    scene = SnowploughScene(seed=2026)
    for _ in range(steps):
        scene.step()
    return scene.render_frame(use_color=use_color)


def run_animation(fps: int = FPS) -> int:
    """Run the endless snowplough animation until interrupted."""
    scene = SnowploughScene(seed=2026)
    delay = 1.0 / max(1, fps)
    running = True

    def _handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    previous_handler = signal.signal(signal.SIGTERM, _handle_sigterm)
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while running:
            frame_start = time.monotonic()
            frame = scene.render_frame(use_color=True)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            scene.step()
            elapsed = time.monotonic() - frame_start
            if elapsed < delay:
                time.sleep(delay - elapsed)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A snowplough clearing a road while more snow keeps falling."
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
        print(run_once(use_color=True))
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
