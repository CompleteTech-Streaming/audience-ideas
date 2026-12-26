#!/usr/bin/env python3
"""A snow-covered fountain with ice skaters in a Christmas market."""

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

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# ANSI 256-color helpers for rich winter evening palette
def fg(code: int) -> str:
    return f"\x1b[38;5;{code}m"


def fg_bg(fg_code: int, bg_code: int) -> str:
    return f"\x1b[38;5;{fg_code};48;5;{bg_code}m"


C_SKY = fg(17)        # deep night blue
C_STAR = fg(229)      # pale warm starlight
C_MOON = fg(230)      # soft moon cream
C_SNOW = fg(255)      # bright white snow
C_SNOW_DIM = fg(251)  # soft shaded snow
C_ICE = fg(159)       # pale ice cyan
C_ICE_DARK = fg(117)  # deeper rink blue
C_ICE_SHINE = fg(195) # icy highlight
C_STONE = fg(245)     # fountain stone grey
C_STONE_DK = fg(240)  # darker stone
C_WATER = fg(81)      # sparkling fountain water
C_SPRAY = fg(195)     # misty water spray
C_TREE = fg(22)       # pine green
C_TREE_LT = fg(28)    # lighter pine
C_GOLD = fg(220)      # warm lantern / fairy light
C_AMBER = fg(214)     # warm glow
C_RED = fg(196)       # festive red coat/scarf
C_GREEN = fg(40)      # festive green coat
C_BLUE = fg(39)       # winter blue coat
C_PINK = fg(213)      # berry scarf
C_SKIN = fg(223)      # warm face
C_WOOD = fg(130)      # lantern post / stall wood
C_ROOF = fg(52)       # market roof burgundy


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    drift: float
    char: str


@dataclass
class Skater:
    phase: float
    speed: float
    rx: float
    ry: float
    coat_color: str
    scarf_color: str
    hat_color: str
    facing_right: bool = True


class Canvas:
    """Fixed 60x18 character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.colors: list[list[str]] = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "", skip_space: bool = True) -> None:
        for i, ch in enumerate(s):
            if skip_space and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            last_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != last_color:
                    parts.append(col if col else RESET)
                    last_color = col
                parts.append(ch)
            if last_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def make_snowflakes(seed: int = 42, count: int = 34) -> list[Snowflake]:
    rng = random.Random(seed)
    chars = ["*", "·", "˙", "❄", "•"]
    weights = [0.28, 0.36, 0.22, 0.08, 0.06]
    flakes: list[Snowflake] = []
    for _ in range(count):
        ch = rng.choices(chars, weights=weights, k=1)[0]
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 3),
                speed=rng.uniform(0.22, 0.55),
                drift=rng.uniform(-0.18, 0.18),
                char=ch,
            )
        )
    return flakes


def make_skaters() -> list[Skater]:
    return [
        Skater(phase=0.55, speed=0.11, rx=17.5, ry=2.9, coat_color=C_RED, scarf_color=C_GOLD, hat_color=C_RED),
        Skater(phase=2.75, speed=0.095, rx=19.0, ry=3.2, coat_color=C_GREEN, scarf_color=C_RED, hat_color=C_GREEN),
        Skater(phase=4.65, speed=0.125, rx=14.5, ry=2.3, coat_color=C_BLUE, scarf_color=C_PINK, hat_color=C_SNOW),
    ]


def draw_sky_and_market_backdrop(canvas: Canvas, frame: int) -> None:
    # Crescent moon and twinkling stars
    canvas.text(7, 1, "☾", C_MOON)
    stars = [
        (3, 1, "✦"), (14, 0, "·"), (20, 2, "✧"), (26, 0, "·"),
        (34, 0, "✦"), (41, 1, "·"), (48, 0, "✧"), (55, 1, "✦"),
        (11, 3, "·"), (45, 3, "·"),
    ]
    for idx, (sx, sy, sch) in enumerate(stars):
        twinkle = (frame + idx * 3) % 10
        ch = "✦" if twinkle == 0 and sch == "·" else sch
        col = C_STAR if twinkle < 7 else C_SNOW_DIM
        canvas.put(sx, sy, ch, col)

    # Left & right snow-dusted pine trees
    canvas.text(2, 6, "▲", C_TREE_LT)
    canvas.text(1, 7, "▄█▄", C_TREE)
    canvas.text(1, 8, "▀█▀", C_SNOW)
    canvas.text(0, 9, "▄███▄", C_TREE)
    canvas.text(0, 10, "░███░", C_SNOW_DIM)
    canvas.put(2, 11, "┃", C_WOOD)

    canvas.text(55, 6, "▲", C_TREE_LT)
    canvas.text(54, 7, "▄█▄", C_TREE)
    canvas.text(54, 8, "▀█▀", C_SNOW)
    canvas.text(53, 9, "▄███▄", C_TREE)
    canvas.text(53, 10, "░███░", C_SNOW_DIM)
    canvas.put(55, 11, "┃", C_WOOD)

    # Warm Christmas market garlands / fairy lights in upper corners
    lights_left = [(0, 2), (1, 3), (3, 3), (5, 4)]
    lights_right = [(59, 2), (58, 3), (56, 3), (54, 4)]
    for i, (lx, ly) in enumerate(lights_left + lights_right):
        on = (frame // 2 + i) % 3 != 0
        col = C_GOLD if (i % 2 == 0 and on) else (C_RED if on else C_AMBER)
        canvas.put(lx, ly, "•", col)


def draw_lanterns(canvas: Canvas, frame: int) -> None:
    """Draw warm glowing street lanterns flanking the rink."""
    for lx in (6, 53):
        glow = C_GOLD if (frame // 3 + lx) % 4 != 0 else C_AMBER
        canvas.put(lx, 10, "▄", C_SNOW)
        canvas.put(lx, 11, "◉", glow)
        canvas.put(lx, 12, "┃", C_WOOD)
        canvas.put(lx, 13, "┃", C_WOOD)
        canvas.put(lx, 14, "┻", C_WOOD)


def draw_rink(canvas: Canvas, frame: int) -> None:
    """Draw the frozen oval ice rink centered at (29.5, 13.0)."""
    cx, cy = 29.5, 13.0
    rx, ry = 22.5, 3.9
    for y in range(9, HEIGHT):
        for x in range(WIDTH):
            dx = (x - cx) / rx
            dy = (y - cy) / ry
            dist = dx * dx + dy * dy
            if dist <= 1.0:
                if dist > 0.87:
                    ch = "░" if (x + y) % 2 == 0 else "▒"
                    canvas.put(x, y, ch, C_SNOW_DIM)
                else:
                    shimmer = (x * 3 + y * 5 + frame) % 19
                    if shimmer == 0:
                        canvas.put(x, y, "·", C_ICE_SHINE)
                    elif (x + y * 2) % 11 == 0 and y > 11:
                        canvas.put(x, y, "~", C_ICE_DARK)
                    else:
                        canvas.put(x, y, " ", C_ICE)
            elif y >= 15:
                ch = "▄" if y == 17 and (x % 6 == 0) else ("░" if (x + y) % 3 == 0 else " ")
                canvas.put(x, y, ch, C_SNOW_DIM)


def draw_fountain(canvas: Canvas, frame: int) -> None:
    """Draw the snow-covered tiered stone fountain at center (x=29)."""
    cx = 29

    # Animated water spray arching from top finial
    spray_phase = frame % 4
    if spray_phase in (0, 2):
        canvas.text(cx - 2, 1, "· * ·", C_SPRAY)
        canvas.text(cx - 3, 2, "╱  │  ╲", C_WATER)
    else:
        canvas.text(cx - 2, 1, "* · *", C_SPRAY)
        canvas.text(cx - 3, 2, "╭  │  ╮", C_WATER)

    # Top spire with snow cap
    canvas.text(cx - 1, 3, "▄▲▄", C_SNOW)
    canvas.put(cx, 4, "█", C_STONE)

    # Upper snow-covered basin + icicles
    canvas.text(cx - 4, 5, "▄▀▀▀▀▀▀▀▄", C_SNOW)
    canvas.text(cx - 4, 6, "▀▄▄▄▄▄▄▄▀", C_STONE)
    canvas.text(cx - 4, 7, "│ ╽   ╽ │", C_ICE_SHINE)

    # Central pedestal
    canvas.text(cx - 1, 7, "▓█▓", C_STONE_DK)
    canvas.text(cx - 7, 8, "               ", "", skip_space=False)
    canvas.text(cx - 1, 8, "▓█▓", C_STONE_DK)

    # Lower wide snow-covered basin
    canvas.text(cx - 7, 8, "▄", C_SNOW)
    canvas.text(cx + 7, 8, "▄", C_SNOW)
    canvas.text(cx - 7, 9, "███████████████", C_SNOW)
    canvas.text(cx - 7, 10, "▀▄▄▄▄▄▄▄▄▄▄▄▄▄▀", C_STONE)
    # Icicles & frozen splashes on lower rim
    canvas.text(cx - 6, 11, "╽ │ ╽     ╽ │ ╽", C_ICE)
    canvas.text(cx - 2, 11, "▄███▄", C_STONE_DK)
    canvas.text(cx - 3, 12, "▄█████▄", C_SNOW_DIM)


def skater_position(skater: Skater, frame: int) -> tuple[float, float, float]:
    """Return (x, y, vx) for a skater on their elliptical rink path."""
    angle = skater.phase + frame * skater.speed
    cx, cy = 29.5, 13.1
    x = cx + math.cos(angle) * skater.rx
    y = cy + math.sin(angle) * skater.ry
    vx = -math.sin(angle) * skater.rx * skater.speed
    return x, y, vx


def draw_skater(canvas: Canvas, skater: Skater, x: float, y: float, vx: float, frame: int) -> None:
    ix = int(round(x))
    iy = int(round(y))
    facing_right = vx >= 0
    stride = (frame // 2) % 2

    # Tiny skate sparkle / ice trail behind the skater
    trail_dx = -2 if facing_right else 2
    canvas.put(ix + trail_dx, iy, "·" if stride == 0 else "~", C_ICE_SHINE)

    # 3-row cute winter skater sprite:
    # row -2: hat / head
    # row -1: coat + trailing scarf
    # row  0: skating legs/blades
    canvas.put(ix, iy - 2, "●", skater.hat_color)
    canvas.put(ix, iy - 1, "█", skater.coat_color)
    if facing_right:
        canvas.put(ix - 1, iy - 1, "~", skater.scarf_color)
        canvas.put(ix + 1, iy - 1, "›", C_SKIN)
        legs = "/╲" if stride == 0 else "╱│"
        canvas.put(ix, iy, legs[0], C_STONE_DK)
        canvas.put(ix + 1, iy, legs[1], C_ICE_SHINE)
    else:
        canvas.put(ix + 1, iy - 1, "~", skater.scarf_color)
        canvas.put(ix - 1, iy - 1, "‹", C_SKIN)
        legs = "╱\\" if stride == 0 else "│╲"
        canvas.put(ix - 1, iy, legs[0], C_ICE_SHINE)
        canvas.put(ix, iy, legs[1], C_STONE_DK)


def draw_snow(canvas: Canvas, snowflakes: list[Snowflake], frame: int) -> None:
    for flake in snowflakes:
        fx = int(round(flake.x + math.sin(frame * 0.15 + flake.y) * 0.6)) % WIDTH
        fy = int(round(flake.y))
        if 0 <= fy < HEIGHT - 1:
            col = C_SNOW if flake.char in ("*", "❄") else C_SNOW_DIM
            canvas.put(fx, fy, flake.char, col)


def step_snow(snowflakes: list[Snowflake]) -> None:
    for flake in snowflakes:
        flake.y += flake.speed
        flake.x = (flake.x + flake.drift) % WIDTH
        if flake.y >= HEIGHT - 1:
            flake.y = 0.0


def render_frame(frame: int, snowflakes: list[Snowflake], skaters: list[Skater]) -> str:
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_market_backdrop(canvas, frame)
    draw_rink(canvas, frame)
    draw_lanterns(canvas, frame)

    # Compute skater positions and depth-sort around the fountain (y ≈ 12.0)
    positioned = []
    for sk in skaters:
        x, y, vx = skater_position(sk, frame)
        positioned.append((y, x, vx, sk))
    positioned.sort(key=lambda item: item[0])

    # Draw skaters behind the fountain first
    for y, x, vx, sk in positioned:
        if y < 12.0:
            draw_skater(canvas, sk, x, y, vx, frame)

    draw_fountain(canvas, frame)

    # Draw skaters in front of the fountain
    for y, x, vx, sk in positioned:
        if y >= 12.0:
            draw_skater(canvas, sk, x, y, vx, frame)

    draw_snow(canvas, snowflakes, frame)
    return canvas.render()


def run_once(frame: int = 8) -> str:
    snowflakes = make_snowflakes()
    for _ in range(frame):
        step_snow(snowflakes)
    skaters = make_skaters()
    return render_frame(frame, snowflakes, skaters)


def run_animation(fps: float = 10.0) -> int:
    snowflakes = make_snowflakes()
    skaters = make_skaters()
    delay = 1.0 / fps
    frame = 0
    stop = False

    def handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_sigterm = signal.signal(signal.SIGTERM, handle_sigterm)
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        while not stop:
            output = render_frame(frame, snowflakes, skaters)
            sys.stdout.write(HOME + output)
            sys.stdout.flush()
            step_snow(snowflakes)
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, prev_sigterm)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Snow-covered fountain with ice skaters in a Christmas market."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print a single 60x18 color frame and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(run_once() + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
