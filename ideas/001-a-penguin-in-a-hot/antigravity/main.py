#!/usr/bin/env python3
"""A penguin floating over a snowy village at night in a striped hot-air balloon."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 22
FPS = 12

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME_CURSOR = "\x1b[H"


def fg(color: int) -> str:
    """Return 256-color ANSI foreground escape sequence."""
    return f"\x1b[38;5;{color}m"


def bg(color: int) -> str:
    """Return 256-color ANSI background escape sequence."""
    return f"\x1b[48;5;{color}m"


# Palette (256-color ANSI)
NIGHT_BG = 17       # Deep midnight blue
SKY_LOW_BG = 18     # Slightly lighter horizon blue
STAR_BRIGHT = 230   # Pale warm starlight
STAR_DIM = 103      # Muted slate-blue star
MOON_COLOR = 229    # Soft cream-yellow moon
SNOW_LIGHT = 255    # Crisp white snow
SNOW_MID = 252      # Soft snow
SNOW_SHADOW = 153   # Icy blue-white snow shadow
PINE_DARK = 22      # Deep evergreen
PINE_LIGHT = 28     # Lit evergreen
ROOF_SNOW = 255     # Snow on roofs
WALL_WOOD = 94      # Warm dark timber
WALL_STONE = 240    # Cozy stone wall
WALL_CREAM = 180    # Warm plaster wall
DOOR_COLOR = 52     # Dark mahogany door
SMOKE_COLOR = 247   # Soft chimney smoke
PENGUIN_BLK = 233   # Penguin plumage
PENGUIN_WHT = 255   # Penguin face/belly
BEAK_ORANGE = 208   # Penguin beak
SCARF_RED = 196     # Festive scarf
BASKET_CLR = 130    # Woven wicker basket
ROPE_COLOR = 180    # Balloon rigging
FLAME_HOT = 220     # Burner yellow
FLAME_WARM = 202    # Burner orange

STRIPE_COLORS = [196, 220, 255, 39]  # Red, Gold, White, Sky-blue stripes
WINDOW_FLICKER_COLORS = [226, 220, 214, 172, 237]  # Bright gold -> warm amber -> dim


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    drift: float
    char: str
    color: int


@dataclass
class Window:
    x: int
    y: int
    phase: float
    speed: float
    char: str = "▓"


@dataclass
class House:
    x: int
    roof_y: int
    width: int
    height: int
    wall_color: int
    chimney_dx: int
    windows: list[Window]


class Canvas:
    """2D character + ANSI color buffer of fixed WIDTH x HEIGHT."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.fgs: list[list[int | None]] = [[None for _ in range(width)] for _ in range(height)]
        self.bgs: list[list[int | None]] = [[NIGHT_BG for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, fg_color: int | None = None, bg_color: int | None = None) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            if fg_color is not None:
                self.fgs[y][x] = fg_color
            if bg_color is not None:
                self.bgs[y][x] = bg_color

    def put_text(self, x: int, y: int, text: str, fg_color: int | None = None, bg_color: int | None = None) -> None:
        for i, ch in enumerate(text):
            if ch != " ":
                self.put(x + i, y, ch, fg_color, bg_color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_fg: int | None = -1
            cur_bg: int | None = -1
            for x in range(self.width):
                ch = self.chars[y][x]
                f = self.fgs[y][x]
                b = self.bgs[y][x]
                if f != cur_fg or b != cur_bg:
                    seq = ""
                    if b != cur_bg:
                        seq += bg(b) if b is not None else RESET
                        if b is None:
                            cur_fg = None
                        cur_bg = b
                    if f != cur_fg:
                        if f is not None:
                            seq += fg(f)
                        cur_fg = f
                    parts.append(seq)
                parts.append(ch)
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def build_village() -> list[House]:
    """Create a cozy row of village cottages across the snowy hills."""
    return [
        House(
            x=3,
            roof_y=15,
            width=9,
            height=4,
            wall_color=WALL_WOOD,
            chimney_dx=7,
            windows=[Window(5, 17, 0.2, 0.25), Window(9, 17, 1.7, 0.30)],
        ),
        House(
            x=17,
            roof_y=14,
            width=11,
            height=5,
            wall_color=WALL_CREAM,
            chimney_dx=2,
            windows=[
                Window(19, 16, 0.8, 0.20),
                Window(22, 16, 2.3, 0.35),
                Window(25, 16, 1.1, 0.22),
                Window(19, 18, 3.0, 0.28),
                Window(25, 18, 0.5, 0.18),
            ],
        ),
        House(
            x=33,
            roof_y=15,
            width=9,
            height=4,
            wall_color=WALL_STONE,
            chimney_dx=1,
            windows=[Window(35, 17, 2.1, 0.27), Window(39, 17, 0.9, 0.33)],
        ),
        House(
            x=47,
            roof_y=14,
            width=10,
            height=5,
            wall_color=WALL_WOOD,
            chimney_dx=7,
            windows=[
                Window(49, 16, 1.4, 0.24),
                Window(54, 16, 2.9, 0.31),
                Window(49, 18, 0.4, 0.21),
                Window(54, 18, 1.9, 0.26),
            ],
        ),
    ]


def build_stars(seed: int = 42) -> list[tuple[int, int, str, float]]:
    """Generate deterministic stars in the upper sky."""
    rng = random.Random(seed)
    stars: list[tuple[int, int, str, float]] = []
    glyphs = ["✦", "·", "*", ".", "˙"]
    for _ in range(34):
        sx = rng.randint(0, WIDTH - 1)
        sy = rng.randint(0, 12)
        # Keep clear of the crescent moon in top-right
        if sx >= 50 and sy <= 4:
            continue
        ch = rng.choice(glyphs)
        phase = rng.uniform(0.0, math.tau)
        stars.append((sx, sy, ch, phase))
    return stars


def build_snowflakes(seed: int = 7) -> list[Snowflake]:
    """Create initial snowflakes across the sky."""
    rng = random.Random(seed)
    flakes: list[Snowflake] = []
    chars = ["*", "·", ".", "˙", "·"]
    for _ in range(36):
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 2),
                speed=rng.uniform(0.28, 0.62),
                drift=rng.uniform(-0.18, 0.12),
                char=rng.choice(chars),
                color=SNOW_LIGHT if rng.random() > 0.35 else SNOW_SHADOW,
            )
        )
    return flakes


def draw_sky_and_moon(canvas: Canvas, stars: list[tuple[int, int, str, float]], frame: int) -> None:
    """Paint the night sky gradient, twinkling stars, and crescent moon."""
    for y in range(HEIGHT):
        row_bg = SKY_LOW_BG if 11 <= y <= 15 else NIGHT_BG
        for x in range(WIDTH):
            canvas.bgs[y][x] = row_bg

    for sx, sy, ch, phase in stars:
        twinkle = math.sin(frame * 0.18 + phase)
        color = STAR_BRIGHT if twinkle > 0.25 else STAR_DIM
        canvas.put(sx, sy, ch, fg_color=color)

    # Crescent moon in top-right
    moon = [
        (53, 1, "▄██▀"),
        (52, 2, "██▀"),
        (52, 3, "██▄"),
        (53, 4, "▀██▄"),
    ]
    for mx, my, text in moon:
        canvas.put_text(mx, my, text, fg_color=MOON_COLOR)


def draw_snow_hills(canvas: Canvas) -> None:
    """Draw rolling snow-covered hills at the bottom of the scene."""
    hill_profile = [
        19, 19, 19, 19, 19, 19, 19, 19, 19, 19,
        19, 19, 19, 19, 19, 19, 19, 19, 19, 19,
        19, 19, 19, 19, 19, 19, 19, 19, 19, 19,
        19, 19, 19, 19, 19, 19, 19, 19, 19, 19,
        19, 19, 19, 19, 19, 19, 19, 19, 19, 19,
        19, 19, 19, 19, 19, 19, 19, 19, 19, 19,
    ]
    for x in range(WIDTH):
        top_y = hill_profile[x]
        # Gentle snowdrift texture along the ground line
        ch = "▀" if (x % 7 in (0, 1)) else " "
        canvas.put(x, top_y, ch, fg_color=SNOW_LIGHT, bg_color=SNOW_MID)
        for y in range(top_y + 1, HEIGHT):
            bg_c = SNOW_SHADOW if y == HEIGHT - 1 else SNOW_MID
            canvas.put(x, y, " ", fg_color=SNOW_LIGHT, bg_color=bg_c)


def draw_pine_tree(canvas: Canvas, cx: int, base_y: int, height: int = 4) -> None:
    """Draw a snow-dusted pine tree centered at cx."""
    if height >= 4:
        canvas.put(cx, base_y - 3, "▲", fg_color=SNOW_LIGHT)
        canvas.put_text(cx - 1, base_y - 2, "/▲\\", fg_color=PINE_LIGHT)
        canvas.put_text(cx - 2, base_y - 1, "/▲▲▲\\", fg_color=PINE_DARK)
        canvas.put(cx, base_y, "│", fg_color=WALL_WOOD, bg_color=SNOW_MID)
    else:
        canvas.put(cx, base_y - 2, "▲", fg_color=SNOW_LIGHT)
        canvas.put_text(cx - 1, base_y - 1, "/▲\\", fg_color=PINE_LIGHT)
        canvas.put(cx, base_y, "│", fg_color=WALL_WOOD, bg_color=SNOW_MID)


def draw_village(canvas: Canvas, houses: list[House], frame: int) -> None:
    """Draw cottages, chimneys with rising smoke, flickering windows, and pine trees."""
    # Pine trees tucked between cottages
    draw_pine_tree(canvas, 14, 19, height=4)
    draw_pine_tree(canvas, 30, 19, height=3)
    draw_pine_tree(canvas, 44, 19, height=4)
    draw_pine_tree(canvas, 58, 19, height=3)

    for house in houses:
        hx = house.x
        ry = house.roof_y
        w = house.width
        cx = hx + house.chimney_dx

        # Chimney & rising smoke
        canvas.put(cx, ry, "▄", fg_color=WALL_STONE)
        for step in range(1, 4):
            sy = ry - step
            sx = cx + int(round(math.sin(frame * 0.25 + step + hx) * 0.8))
            smoke_ch = "°" if step == 1 else ("o" if step == 2 else "·")
            if (frame + step) % 3 != 0 or step == 1:
                canvas.put(sx, sy, smoke_ch, fg_color=SMOKE_COLOR)

        # Snowy pitched roof
        canvas.put(hx, ry + 1, "/", fg_color=ROOF_SNOW)
        for i in range(1, w - 1):
            canvas.put(hx + i, ry + 1, "▀", fg_color=ROOF_SNOW, bg_color=house.wall_color)
        canvas.put(hx + w - 1, ry + 1, "\\", fg_color=ROOF_SNOW)

        # Cottage walls
        for wy in range(ry + 2, ry + house.height):
            for wx in range(hx + 1, hx + w - 1):
                wall_ch = "│" if wx in (hx + 1, hx + w - 2) else " "
                canvas.put(wx, wy, wall_ch, fg_color=WALL_CREAM, bg_color=house.wall_color)

        # Door in the center-bottom
        door_x = hx + w // 2
        door_y = ry + house.height - 1
        canvas.put(door_x, door_y, "█", fg_color=DOOR_COLOR, bg_color=house.wall_color)

        # Flickering windows
        for win in house.windows:
            wave = math.sin(frame * win.speed + win.phase) + 0.4 * math.sin(frame * win.speed * 2.3 + win.phase)
            if wave > 0.65:
                w_color = WINDOW_FLICKER_COLORS[0]
                w_char = "█"
            elif wave > 0.1:
                w_color = WINDOW_FLICKER_COLORS[1]
                w_char = "▓"
            elif wave > -0.45:
                w_color = WINDOW_FLICKER_COLORS[2]
                w_char = "▓"
            elif wave > -0.95:
                w_color = WINDOW_FLICKER_COLORS[3]
                w_char = "▒"
            else:
                w_color = WINDOW_FLICKER_COLORS[4]
                w_char = "░"
            canvas.put(win.x, win.y, w_char, fg_color=w_color, bg_color=house.wall_color)


def draw_balloon(canvas: Canvas, bx: int, by: int, frame: int) -> None:
    """Draw the striped hot-air balloon and the penguin passenger."""
    # Envelope rows relative to (bx, by)
    envelope = [
        (4, ".-------."),
        (2, ".'█████████'."),
        (1, "/███████████\\"),
        (0, "|█████████████|"),
        (0, "|█████████████|"),
        (1, "\\███████████/"),
        (2, "'.███████.'"),
    ]
    for dy, row in enumerate(envelope):
        dx_start, pattern = row
        for i, ch in enumerate(pattern):
            px = bx + dx_start + i
            py = by + dy
            if ch in (".", "'", "-", "/", "\\", "|"):
                canvas.put(px, py, ch, fg_color=STRIPE_COLORS[2])
            else:
                stripe_idx = (px - bx) // 2 % len(STRIPE_COLORS)
                canvas.put(px, py, ch, fg_color=STRIPE_COLORS[stripe_idx])

    # Rigging ropes & flickering burner flame
    canvas.put(bx + 3, by + 7, "\\", fg_color=ROPE_COLOR)
    canvas.put(bx + 11, by + 7, "/", fg_color=ROPE_COLOR)
    flame_ch = "^" if frame % 2 == 0 else "*"
    flame_clr = FLAME_HOT if frame % 3 != 0 else FLAME_WARM
    canvas.put(bx + 7, by + 7, flame_ch, fg_color=flame_clr)

    canvas.put(bx + 4, by + 8, "\\", fg_color=ROPE_COLOR)
    canvas.put(bx + 10, by + 8, "/", fg_color=ROPE_COLOR)

    # Penguin peeking out of the basket!
    # Head & eyes & orange beak
    canvas.put(bx + 5, by + 8, "(", fg_color=PENGUIN_BLK)
    canvas.put(bx + 6, by + 8, "•", fg_color=PENGUIN_WHT, bg_color=PENGUIN_BLK)
    canvas.put(bx + 7, by + 8, "▾", fg_color=BEAK_ORANGE, bg_color=PENGUIN_BLK)
    canvas.put(bx + 8, by + 8, "•", fg_color=PENGUIN_WHT, bg_color=PENGUIN_BLK)
    canvas.put(bx + 9, by + 8, ")", fg_color=PENGUIN_BLK)

    # Scarf & basket rim
    canvas.put(bx + 4, by + 9, "┌", fg_color=BASKET_CLR)
    canvas.put(bx + 5, by + 9, "─", fg_color=BASKET_CLR)
    canvas.put(bx + 6, by + 9, "═", fg_color=SCARF_RED)
    canvas.put(bx + 7, by + 9, "═", fg_color=SCARF_RED)
    canvas.put(bx + 8, by + 9, "═", fg_color=SCARF_RED)
    canvas.put(bx + 9, by + 9, "─", fg_color=BASKET_CLR)
    canvas.put(bx + 10, by + 9, "┐", fg_color=BASKET_CLR)

    # Basket body
    canvas.put_text(bx + 4, by + 10, "└─────┘", fg_color=BASKET_CLR)


def step_snowflakes(flakes: list[Snowflake], rng: random.Random) -> None:
    """Advance snowflake positions with gentle wind sway."""
    for flake in flakes:
        flake.y += flake.speed
        flake.x += flake.drift
        if flake.x < 0:
            flake.x += WIDTH
        elif flake.x >= WIDTH:
            flake.x -= WIDTH
        if flake.y >= HEIGHT - 1:
            flake.y = 0.0
            flake.x = rng.uniform(0, WIDTH - 1)


def draw_snowflakes(canvas: Canvas, flakes: list[Snowflake]) -> None:
    """Render falling snowflakes onto the canvas."""
    for flake in flakes:
        sx = int(flake.x) % WIDTH
        sy = int(flake.y)
        if 0 <= sy < HEIGHT - 1:
            canvas.put(sx, sy, flake.char, fg_color=flake.color)


def render_frame(
    frame: int,
    stars: list[tuple[int, int, str, float]],
    houses: list[House],
    flakes: list[Snowflake],
) -> str:
    """Compose a complete 60x22 frame and return its ANSI string."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_moon(canvas, stars, frame)
    draw_snow_hills(canvas)
    draw_village(canvas, houses, frame)

    # Draw snowflakes behind the balloon so the balloon & penguin stay crisp
    draw_snowflakes(canvas, flakes)

    # Gentle horizontal drift + soft vertical bobbing for the balloon
    bx = int(round(20 + 11 * math.sin(frame * 0.035)))
    by = int(round(2 + 1.2 * math.sin(frame * 0.09)))
    draw_balloon(canvas, bx, by, frame)

    return canvas.render()


def run_once() -> int:
    """Print one finished hero frame and exit cleanly."""
    stars = build_stars()
    houses = build_village()
    flakes = build_snowflakes()
    rng = random.Random(99)
    for _ in range(18):
        step_snowflakes(flakes, rng)
    output = render_frame(18, stars, houses, flakes)
    sys.stdout.write(output + "\n")
    sys.stdout.flush()
    return 0


def run_animation() -> int:
    """Run the live terminal animation until Ctrl+C."""
    stars = build_stars()
    houses = build_village()
    flakes = build_snowflakes()
    rng = random.Random(99)

    def handle_sigterm(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, handle_sigterm)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    frame = 0
    try:
        while True:
            rendered = render_frame(frame, stars, houses, flakes)
            sys.stdout.write(HOME_CURSOR + rendered)
            sys.stdout.flush()
            step_snowflakes(flakes, rng)
            frame += 1
            time.sleep(1.0 / FPS)
    except (KeyboardInterrupt, BrokenPipeError):
        return 0
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A penguin in a striped hot-air balloon over a snowy village."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        return run_once()
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
