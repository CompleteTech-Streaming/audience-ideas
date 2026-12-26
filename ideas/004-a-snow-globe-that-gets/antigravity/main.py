#!/usr/bin/env python3
"""A snow globe that gets shaken and slowly settles."""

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

# Globe geometry (centered in 60x18)
CX = 29.5
CY = 6.5
RX = 16.0
RY = 6.9

# ANSI color codes
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_WHITE = "\x1b[97m"
FG_SNOW_SOFT = "\x1b[37m"
FG_CYAN = "\x1b[96m"
FG_BLUE_DIM = "\x1b[34m"
FG_SKY = "\x1b[38;5;17m"
FG_GLASS = "\x1b[38;5;117m"
FG_GLASS_HI = "\x1b[38;5;195m"
FG_WOOD = "\x1b[38;5;130m"
FG_WOOD_DARK = "\x1b[38;5;94m"
FG_GOLD = "\x1b[38;5;220m"
FG_GREEN = "\x1b[38;5;34m"
FG_GREEN_DARK = "\x1b[38;5;22m"
FG_YELLOW = "\x1b[93m"
FG_RED = "\x1b[91m"
FG_GRAY = "\x1b[90m"
FG_ORANGE = "\x1b[38;5;208m"

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[H\x1b[2J"
HOME = "\x1b[H"

FLAKE_CHARS = ("*", "·", ".", "+", "∘", "°")


@dataclass
class Snowflake:
    x: float
    y: float
    vx: float
    vy: float
    char: str
    color: str
    phase: float
    settled: bool = False


def ellipse_norm(x: float, y: float, rx: float = RX, ry: float = RY) -> float:
    """Return normalized squared distance from the globe center."""
    dx = (x - CX) / rx
    dy = (y - CY) / ry
    return dx * dx + dy * dy


def inside_globe(x: float, y: float, margin: float = 0.88) -> bool:
    """Return True if (x, y) is strictly inside the glass interior."""
    return ellipse_norm(x, y) <= margin


def floor_y_at(x: float) -> float:
    """Return the snow-ground y coordinate inside the globe for a given x."""
    # Gentle rolling snow hill inside the lower dome
    hill = 0.45 * math.sin((x - CX) * 0.22)
    base_floor = 11.4 + hill
    # Also clamp to the lower glass curve
    dx = (x - CX) / (RX - 1.1)
    if abs(dx) >= 1.0:
        return 12.5
    max_y = CY + (RY - 0.6) * math.sqrt(max(0.0, 1.0 - dx * dx))
    return min(base_floor, max_y - 0.2)


class SnowGlobe:
    """Physics and ASCII/ANSI renderer for the snow globe."""

    def __init__(self, seed: int = 2026, num_flakes: int = 58) -> None:
        self.rng = random.Random(seed)
        self.flakes: list[Snowflake] = []
        self.time = 0.0
        self.shake_timer = 0.0
        self.swirl_energy = 0.0
        self.cycle_time = 0.0
        self.cycle_period = 14.0
        self._init_flakes(num_flakes)

    def _init_flakes(self, num_flakes: int) -> None:
        self.flakes.clear()
        for _ in range(num_flakes):
            for _attempt in range(50):
                x = self.rng.uniform(CX - RX + 2.0, CX + RX - 2.0)
                y = self.rng.uniform(CY - RY + 1.2, floor_y_at(x) - 0.2)
                if inside_globe(x, y, margin=0.84):
                    break
            char = self.rng.choice(FLAKE_CHARS)
            color = self.rng.choice((FG_WHITE, FG_WHITE, FG_CYAN, FG_SNOW_SOFT))
            phase = self.rng.uniform(0.0, math.tau)
            self.flakes.append(
                Snowflake(
                    x=x,
                    y=y,
                    vx=0.0,
                    vy=0.0,
                    char=char,
                    color=color,
                    phase=phase,
                    settled=False,
                )
            )

    def shake(self, duration: float = 1.6) -> None:
        """Trigger a shake event that kicks up all snowflakes."""
        self.shake_timer = max(self.shake_timer, duration)
        self.swirl_energy = 1.0
        for f in self.flakes:
            f.settled = False
            # Kick upward and into a swirl
            angle = self.rng.uniform(0.0, math.tau)
            speed = self.rng.uniform(5.0, 13.0)
            f.vx += math.cos(angle) * speed
            f.vy -= self.rng.uniform(2.5, 7.5)

    def step(self, dt: float) -> None:
        """Advance simulation by dt seconds."""
        self.time += dt
        self.cycle_time += dt

        if self.cycle_time >= self.cycle_period:
            self.cycle_time = 0.0
            self.shake()

        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            self.swirl_energy = 1.0
            # Continuous agitation while shaking
            for f in self.flakes:
                f.settled = False
                f.vx += self.rng.uniform(-18.0, 18.0) * dt
                f.vy += self.rng.uniform(-14.0, 8.0) * dt
        else:
            # Slowly decay swirl energy after shaking stops
            self.swirl_energy = max(0.0, self.swirl_energy - dt * 0.15)

        gravity = 2.1
        drag = 1.85

        for f in self.flakes:
            if f.settled:
                continue

            # Tangential swirl around globe center while swirl_energy > 0
            dx = f.x - CX
            dy = (f.y - CY) * (RX / RY)
            dist = math.hypot(dx, dy) + 0.1
            swirl = self.swirl_energy * 4.5
            tx = -dy / dist
            ty = dx / dist

            # Gentle sinusoidal flutter as flakes drift down
            flutter = math.sin(self.time * 2.6 + f.phase) * 1.4

            ax = tx * swirl + flutter - f.vx * drag
            ay = ty * (swirl * 0.45) + gravity - f.vy * drag

            f.vx += ax * dt
            f.vy += ay * dt

            nx = f.x + f.vx * dt
            ny = f.y + f.vy * dt

            # Bounce softly off inner glass wall
            if not inside_globe(nx, ny, margin=0.86):
                # Normal vector pointing inward
                ndx = (nx - CX) / RX
                ndy = (ny - CY) / RY
                nlen = math.hypot(ndx, ndy) or 1.0
                nx_u, ny_u = ndx / nlen, ndy / nlen
                dot = f.vx * nx_u + f.vy * ny_u
                if dot > 0:
                    f.vx -= 1.5 * dot * nx_u
                    f.vy -= 1.5 * dot * ny_u
                # Pull slightly inside
                scale = math.sqrt(0.84 / max(ellipse_norm(nx, ny), 0.85))
                nx = CX + (nx - CX) * scale
                ny = CY + (ny - CY) * scale

            # Check if flake reached the snowy ground
            ground = floor_y_at(nx)
            if ny >= ground and self.shake_timer <= 0.0 and self.swirl_energy < 0.45:
                ny = ground - self.rng.uniform(0.0, 0.25)
                f.vx = 0.0
                f.vy = 0.0
                f.settled = True
            elif ny >= ground:
                ny = ground - 0.15
                f.vy = -abs(f.vy) * 0.45

            f.x = nx
            f.y = ny

    def shake_offset(self) -> tuple[int, int]:
        """Return (ox, oy) screen shake offset when the globe is being shaken."""
        if self.shake_timer <= 0.0:
            return (0, 0)
        amp = min(1.0, self.shake_timer / 0.5)
        ox = round(math.sin(self.time * 36.0) * 2.0 * amp)
        oy = round(math.cos(self.time * 28.0) * 0.6 * amp)
        return (ox, oy)

    def status_text(self) -> str:
        """Return a short status line for the bottom row."""
        if self.shake_timer > 0.0:
            return "Shaking the snow globe!"
        if self.swirl_energy > 0.55:
            return "Snow swirling inside..."
        if self.swirl_energy > 0.12:
            return "Slowly settling..."
        return "Peaceful & settled"

    def render(self) -> str:
        """Render the current frame as a 60x18 ANSI-colored string."""
        # Grid of (char, color)
        grid: list[list[tuple[str, str]]] = [
            [(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)
        ]

        ox, oy = self.shake_offset()

        def put(x: int, y: int, ch: str, color: str = "") -> None:
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                grid[y][x] = (ch, color)

        def put_text(x: int, y: int, text: str, color: str = "") -> None:
            for i, ch in enumerate(text):
                put(x + i, y, ch, color)

        # 1. Fill interior sky & glass rim
        for y in range(0, 13):
            gy = y + oy
            dy = (y - CY) / RY
            if abs(dy) <= 1.0:
                half_w = RX * math.sqrt(max(0.0, 1.0 - dy * dy))
                x_left = round(CX - half_w) + ox
                x_right = round(CX + half_w) + ox
                for x in range(x_left + 1, x_right):
                    put(x, gy, " ", "")

                # Draw glass rim
                if y == 0:
                    for x in range(x_left + 1, x_right):
                        put(x, gy, "─", FG_GLASS_HI)
                    put(x_left, gy, "╭", FG_GLASS_HI)
                    put(x_right, gy, "╮", FG_GLASS)
                elif y == 12:
                    put(x_left, gy, "╰", FG_GLASS)
                    put(x_right, gy, "╯", FG_GLASS)
                else:
                    if y == 1:
                        left_ch, right_ch = "╭", "╮"
                    elif y == 2:
                        left_ch, right_ch = "/", "\\"
                    elif y == 10:
                        left_ch, right_ch = "\\", "/"
                    elif y == 11:
                        left_ch, right_ch = "╰", "╯"
                    else:
                        left_ch, right_ch = "│", "│"
                    put(x_left, gy, left_ch, FG_GLASS_HI if y < 6 else FG_GLASS)
                    put(x_right, gy, right_ch, FG_GLASS)

                # Subtle glass highlight near upper-left
                if 1 <= y <= 3:
                    put(x_left + 2, gy, "·" if y == 3 else "/", FG_GLASS_HI)

        # 2. Snow ground inside the lower dome
        for x in range(15, 45):
            if not inside_globe(float(x), 11.5, margin=0.93):
                continue
            fy = round(floor_y_at(float(x)))
            for y in range(fy, 13):
                if inside_globe(float(x), float(y), margin=0.91):
                    ch = "▄" if y == fy else "█"
                    col = FG_WHITE if y == fy else FG_SNOW_SOFT
                    put(x + ox, y + oy, ch, col)

        # 3. Miniature cozy cabin (left-of-center)
        cabin_x = 19 + ox
        cabin_y = 7 + oy
        put_text(cabin_x + 1, cabin_y, "▄███▄", FG_WHITE)
        put(cabin_x + 6, cabin_y - 1, "╥", FG_RED)
        # Chimney smoke
        smoke_shift = int(self.time * 2) % 2
        put(cabin_x + 6 + smoke_shift, cabin_y - 2, "°", FG_GRAY)
        put(cabin_x + 7 - smoke_shift, cabin_y - 3, "·", FG_GRAY)

        put_text(cabin_x, cabin_y + 1, "╱─────╲", FG_WHITE)
        put(cabin_x, cabin_y + 2, "│", FG_WOOD)
        put(cabin_x + 1, cabin_y + 2, "▓", FG_YELLOW + BOLD)
        put(cabin_x + 2, cabin_y + 2, "─", FG_WOOD)
        put(cabin_x + 3, cabin_y + 2, "▄", FG_WOOD_DARK)
        put(cabin_x + 4, cabin_y + 2, "─", FG_WOOD)
        put(cabin_x + 5, cabin_y + 2, "▓", FG_YELLOW + BOLD)
        put(cabin_x + 6, cabin_y + 2, "│", FG_WOOD)

        put_text(cabin_x, cabin_y + 3, "┕━━", FG_WOOD)
        put(cabin_x + 3, cabin_y + 3, "█", FG_WOOD_DARK)
        put_text(cabin_x + 4, cabin_y + 3, "━━┙", FG_WOOD)

        # 4. Snow-dusted pine tree (right of cabin)
        tx = 30 + ox
        ty = 5 + oy
        put(tx + 2, ty, "★", FG_GOLD + BOLD)
        put(tx + 2, ty + 1, "▲", FG_WHITE)
        put(tx + 1, ty + 2, "╱", FG_GREEN)
        put(tx + 2, ty + 2, "*", FG_WHITE)
        put(tx + 3, ty + 2, "╲", FG_GREEN)
        put(tx, ty + 3, "╱", FG_GREEN)
        put(tx + 1, ty + 3, "*", FG_WHITE)
        put(tx + 2, ty + 3, "▲", FG_GREEN)
        put(tx + 3, ty + 3, "*", FG_WHITE)
        put(tx + 4, ty + 3, "╲", FG_GREEN)
        put_text(tx, ty + 4, "▀▀▀▀▀", FG_GREEN_DARK)
        put(tx + 2, ty + 5, "║", FG_WOOD_DARK)

        # 5. Tiny snowman (right side inside dome)
        sx = 38 + ox
        sy = 8 + oy
        put(sx, sy, "o", FG_WHITE + BOLD)
        put(sx + 1, sy, "-", FG_ORANGE)
        put(sx, sy + 1, "~", FG_RED)
        put(sx, sy + 2, "O", FG_WHITE + BOLD)

        # 6. Snowflakes inside the glass (only in open sky so scene stays crisp)
        for f in self.flakes:
            fx = round(f.x) + ox
            fy = round(f.y) + oy
            if inside_globe(f.x, f.y, margin=0.86):
                if 0 <= fx < WIDTH and 0 <= fy < HEIGHT:
                    existing, _ = grid[fy][fx]
                    if existing == " ":
                        put(fx, fy, f.char, f.color)

        # 7. Wooden & brass pedestal base (rows 13..15, centered at 29.5)
        base_y = 13 + oy
        put_text(17 + ox, base_y, "╭────────────────────────╮", FG_GOLD)
        put_text(16 + ox, base_y + 1, "│   ❄   WINTER GLOBE   ❄   │", FG_WOOD)
        put_text(20 + ox, base_y + 1, "❄   WINTER GLOBE   ❄", FG_GOLD + BOLD)
        put_text(15 + ox, base_y + 2, "╰────────────────────────────╯", FG_WOOD_DARK)

        # 8. Shake motion lines when shaking
        if self.shake_timer > 0.0:
            put_text(10 + ox, 6 + oy, "((", FG_CYAN + BOLD)
            put_text(48 + ox, 6 + oy, "))", FG_CYAN + BOLD)
            put_text(9 + ox, 8 + oy, "((", FG_CYAN)
            put_text(49 + ox, 8 + oy, "))", FG_CYAN)

        # 9. Bottom status bar on row 17 (centered, <= 60 chars)
        status = f"{self.status_text()}  [Ctrl+C: quit]"
        start_x = max(0, (WIDTH - len(status)) // 2)
        put_text(start_x, HEIGHT - 1, status[:WIDTH], FG_GRAY)

        # Serialize grid with minimal ANSI transitions
        lines: list[str] = []
        for row in grid:
            # Trim trailing spaces so lines stay compact and <= 60 visible chars
            last = len(row) - 1
            while last >= 0 and row[last][0] == " " and row[last][1] == "":
                last -= 1
            if last < 0:
                lines.append("")
                continue
            parts: list[str] = []
            cur_color = ""
            for ch, col in row[: last + 1]:
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))

        return "\n".join(lines)


def build_once_frame(seed: int = 2026) -> str:
    """Create a lively mid-swirl frame for --once mode."""
    globe = SnowGlobe(seed=seed, num_flakes=60)
    globe.shake(duration=1.2)
    # Advance through the shake and into the scenic settling phase
    dt = 0.05
    for _ in range(42):
        globe.step(dt)
    return globe.render()


def run_animation(seed: int = 2026, max_frames: int | None = None) -> int:
    """Run the interactive terminal animation until Ctrl+C (or max_frames)."""
    globe = SnowGlobe(seed=seed, num_flakes=60)
    globe.shake(duration=1.5)

    interrupted = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal interrupted
        interrupted = True

    old_handler = signal.signal(signal.SIGINT, handle_sigint)
    fps = 18.0
    dt = 1.0 / fps
    frames = 0

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        while not interrupted:
            frame_start = time.monotonic()
            globe.step(dt)
            output = globe.render()
            sys.stdout.write(HOME + output)
            sys.stdout.flush()
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
            elapsed = time.monotonic() - frame_start
            sleep_time = dt - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A snow globe that gets shaken and slowly settles."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one coloured picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(build_once_frame() + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
