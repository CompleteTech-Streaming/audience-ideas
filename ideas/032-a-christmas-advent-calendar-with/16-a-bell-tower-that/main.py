"""A bell tower that rings in the snow (Advent Calendar Door 16)."""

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

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
ALT_SCREEN_ON = "\033[?1049h"
ALT_SCREEN_OFF = "\033[?1049l"
CLEAR_HOME = "\033[2J\033[H"
HOME = "\033[H"

# ANSI color palette (standard & bright 16-color codes for broad compatibility)
C_STAR_DIM = "\033[37m"
C_STAR_BRIGHT = "\033[97;1m"
C_MOON = "\033[93m"
C_SNOW_BRIGHT = "\033[97;1m"
C_SNOW_SOFT = "\033[96m"
C_SPIRE = "\033[94m"
C_SNOW_CAP = "\033[97;1m"
C_WALL = "\033[37m"
C_WALL_SHADE = "\033[90m"
C_BELL = "\033[93;1m"
C_CLAPPER = "\033[91;1m"
C_WINDOW = "\033[93;1m"
C_DOOR = "\033[33m"
C_PLAQUE = "\033[91;1m"
C_PINE = "\033[32m"
C_PINE_BRIGHT = "\033[92m"
C_TRUNK = "\033[33m"
C_LANTERN = "\033[93;1m"
C_CHIME_1 = "\033[93;1m"
C_CHIME_2 = "\033[96;1m"
C_GROUND = "\033[97m"
C_BANNER = "\033[96m"


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    phase: float
    char: str
    color: str
    foreground: bool


class Canvas:
    """Fixed-size 60x18 character buffer with per-cell ANSI colors."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def draw_text(self, x: int, y: int, text: str, color: str = "") -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            row_parts: list[str] = []
            active_color = ""
            for x in range(self.width):
                ch = self.chars[y][x]
                col = self.colors[y][x]
                if col != active_color:
                    if active_color:
                        row_parts.append(RESET)
                    if col:
                        row_parts.append(col)
                    active_color = col
                row_parts.append(ch)
            if active_color:
                row_parts.append(RESET)
            lines.append("".join(row_parts))
        return "\n".join(lines)

    def render_plain(self) -> list[str]:
        return ["".join(row) for row in self.chars]


def make_stars(seed: int = 16) -> list[tuple[int, int, int]]:
    """Create deterministic night-sky star positions (x, y, phase_offset)."""
    rng = random.Random(seed)
    stars: list[tuple[int, int, int]] = []
    occupied: set[tuple[int, int]] = set()
    for _ in range(28):
        x = rng.randint(1, WIDTH - 2)
        y = rng.randint(0, 10)
        # Keep clear of the moon (left) and tower spire (center)
        if (x < 9 and y < 4) or (22 <= x <= 37):
            continue
        if (x, y) not in occupied:
            occupied.add((x, y))
            stars.append((x, y, rng.randint(0, 15)))
    return stars


def make_snowflakes(seed: int = 2026) -> list[Snowflake]:
    """Create initial snowflakes distributed across the sky."""
    rng = random.Random(seed)
    flakes: list[Snowflake] = []
    glyphs = ["*", "·", "•", "°"]
    for i in range(34):
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 3),
                speed=rng.uniform(0.22, 0.48),
                phase=rng.uniform(0, math.tau),
                char=glyphs[i % len(glyphs)],
                color=C_SNOW_BRIGHT if i % 2 == 0 else C_SNOW_SOFT,
                foreground=(i % 5 == 0),
            )
        )
    return flakes


def advance_snowflakes(flakes: list[Snowflake], tick: int, rng: random.Random) -> None:
    """Move snowflakes downward with gentle horizontal drift."""
    for flake in flakes:
        flake.y += flake.speed
        flake.x += math.sin(tick * 0.15 + flake.phase) * 0.25
        if flake.y >= HEIGHT - 2:
            flake.y = 0.0
            flake.x = rng.uniform(0, WIDTH - 1)
        if flake.x < 0:
            flake.x += WIDTH
        elif flake.x >= WIDTH:
            flake.x -= WIDTH


def draw_sky(canvas: Canvas, stars: list[tuple[int, int, int]], tick: int) -> None:
    """Draw twinkling stars and a crescent moon."""
    for x, y, phase in stars:
        step = (tick + phase) % 16
        if step < 2:
            canvas.put(x, y, "✦", C_STAR_BRIGHT)
        elif step < 6:
            canvas.put(x, y, "+", C_STAR_BRIGHT)
        else:
            canvas.put(x, y, "·", C_STAR_DIM)

    # Crescent moon in upper left
    canvas.draw_text(4, 1, "╭─", C_MOON)
    canvas.draw_text(3, 2, "│ ", C_MOON)
    canvas.draw_text(4, 3, "╰─", C_MOON)


def draw_pine_tree(canvas: Canvas, cx: int, base_y: int, height_tiers: int, tick: int) -> None:
    """Draw a snow-dusted evergreen tree centered at cx."""
    # Star or snow tip
    canvas.put(cx, base_y - height_tiers - 1, "▲", C_SNOW_CAP)
    for tier in range(height_tiers):
        y = base_y - height_tiers + tier
        half_w = tier + 1
        canvas.put(cx - half_w, y, "╱", C_PINE_BRIGHT)
        canvas.put(cx + half_w, y, "╲", C_PINE_BRIGHT)
        for dx in range(-half_w + 1, half_w):
            # Snow patches on upper/outer boughs
            if (tier + dx + tick // 12) % 4 == 0 and tier < height_tiers - 1:
                canvas.put(cx + dx, y, "░", C_SNOW_CAP)
            else:
                canvas.put(cx + dx, y, "▓", C_PINE)
    canvas.put(cx, base_y, "║", C_TRUNK)


def draw_lantern(canvas: Canvas, x: int, ground_y: int, tick: int) -> None:
    """Draw a warm glowing village lantern post."""
    glow = "◈" if (tick // 4) % 2 == 0 else "◆"
    canvas.put(x, ground_y - 3, "▄", C_WALL_SHADE)
    canvas.put(x, ground_y - 2, glow, C_LANTERN)
    canvas.put(x, ground_y - 1, "│", C_WALL_SHADE)
    canvas.put(x, ground_y, "┴", C_WALL_SHADE)


def draw_bell_and_chimes(canvas: Canvas, swing: int, ringing: bool, tick: int) -> None:
    """Draw the swinging golden bell inside the belfry and outward chime waves.

    swing: -1 (left), 0 (center), +1 (right)
    """
    # Belfry inner cols are 25..34 (width 10).
    # Bell base x: left=26, center=27, right=29
    if swing < 0:
        bx = 26
        clapper_dx = 1
    elif swing > 0:
        bx = 29
        clapper_dx = 3
    else:
        bx = 27
        clapper_dx = 2

    canvas.draw_text(bx + 1, 4, "_▄_", C_BELL)
    canvas.draw_text(bx, 5, "/▓▓▓\\", C_BELL)
    canvas.draw_text(bx, 6, "‾‾‾‾‾", C_BELL)
    canvas.put(bx + clapper_dx, 6, "●", C_CLAPPER)

    if ringing:
        # Sound waves radiating outward from both sides of the belfry
        pulse = (tick // 2) % 2
        canvas.put(22 - pulse, 4, "(", C_CHIME_1)
        canvas.put(21 - pulse, 5, "(", C_CHIME_2)
        canvas.put(22 - pulse, 6, "(", C_CHIME_1)
        canvas.put(18 - pulse, 4, "♪", C_CHIME_1)
        canvas.put(19, 6, "♫", C_CHIME_2)

        canvas.put(37 + pulse, 4, ")", C_CHIME_1)
        canvas.put(38 + pulse, 5, ")", C_CHIME_2)
        canvas.put(37 + pulse, 6, ")", C_CHIME_1)
        canvas.put(41 + pulse, 4, "♫", C_CHIME_1)
        canvas.put(40, 6, "♪", C_CHIME_2)


def draw_tower(canvas: Canvas, swing: int, ringing: bool, tick: int) -> None:
    """Draw the snow-capped bell tower centered at cols 24..35."""
    # Finial & spire
    canvas.put(29, 0, "✦", C_BELL)
    canvas.put(30, 0, "·", C_STAR_BRIGHT if tick % 6 < 3 else C_STAR_DIM)
    canvas.draw_text(29, 1, "╱╲", C_SPIRE)
    canvas.draw_text(28, 2, "╱▓▓╲", C_SPIRE)
    canvas.draw_text(27, 3, "╱▓▓▓▓╲", C_SPIRE)

    # Snow on spire edges
    canvas.put(27, 3, "▄", C_SNOW_CAP)
    canvas.put(32, 3, "▄", C_SNOW_CAP)

    # Belfry roof eaves (continuous snow-covered eaves)
    canvas.draw_text(24, 3, "▄▄▄", C_SNOW_CAP)
    canvas.draw_text(33, 3, "▄▄▄", C_SNOW_CAP)

    # Belfry open chamber (rows 4..6)
    for y in (4, 5, 6):
        canvas.put(24, y, "│", C_WALL)
        canvas.put(35, y, "│", C_WALL)

    draw_bell_and_chimes(canvas, swing=swing, ringing=ringing, tick=tick)

    # Belfry floor / cornice
    canvas.put(23, 7, "▄", C_SNOW_CAP)
    canvas.draw_text(24, 7, "├──────────┤", C_WALL)
    canvas.put(36, 7, "▄", C_SNOW_CAP)

    # Upper tower body with Advent Door 16 plaque (rows 8..10)
    for y in (8, 9, 10, 11, 12, 13):
        canvas.put(24, y, "│", C_WALL)
        canvas.put(35, y, "│", C_WALL)
        for x in range(25, 35):
            canvas.put(x, y, "░", C_WALL_SHADE)

    # Advent 16 plaque
    canvas.draw_text(26, 8, "╭──16──╮", C_PLAQUE)
    canvas.draw_text(26, 9, "╰──────╯", C_PLAQUE)

    # Warm glowing lancet window
    canvas.draw_text(28, 10, "╭──╮", C_WALL)
    canvas.draw_text(28, 11, "└▓▓┘", C_WINDOW)

    # Arched wooden door at base
    canvas.draw_text(27, 12, "╭────╮", C_DOOR)
    canvas.draw_text(27, 13, "│▓▓▓▓│", C_DOOR)

    # Stone foundation & snowy steps
    canvas.draw_text(23, 14, "▄╧══════════╧▄", C_SNOW_CAP)


def draw_ground(canvas: Canvas, ringing: bool, swing: int, tick: int) -> None:
    """Draw snowy ground, warm door light spill, and festive chime banner."""
    for x in range(WIDTH):
        drift = "▀" if (x + 1) % 7 == 0 else "▄"
        canvas.put(x, 15, drift, C_GROUND)
        canvas.put(x, 16, " ", C_GROUND)
        canvas.put(x, 17, "─", C_SNOW_SOFT)

    # Warm light spilling from the tower door onto the snow
    canvas.draw_text(26, 15, "░░░░░░░░", C_WINDOW)

    # Bottom banner
    if ringing:
        if swing < 0:
            msg = " ♪  D I N G !  ·  Advent Door 16  ·  ♪ "
        else:
            msg = " ♫  D O N G !  ·  Advent Door 16  ·  ♫ "
        col = C_CHIME_1 if (tick // 2) % 2 == 0 else C_CHIME_2
    else:
        msg = " *  Silent Snow · Advent Door 16  * "
        col = C_BANNER

    start_x = (WIDTH - len(msg)) // 2
    canvas.draw_text(start_x, 16, msg, col)


def render_frame(
    tick: int,
    stars: list[tuple[int, int, int]],
    flakes: list[Snowflake],
) -> Canvas:
    """Compose one complete 60x18 frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)

    # Swing cycle: 16 ticks per full chime cycle
    # 0..3: left (-1, ringing), 4..6: center (0), 7..10: right (+1, ringing), 11..13: center (0), 14..15: pause
    phase = tick % 16
    if phase < 4:
        swing = -1
        ringing = True
    elif phase < 7:
        swing = 0
        ringing = False
    elif phase < 11:
        swing = 1
        ringing = True
    else:
        swing = 0
        ringing = False

    draw_sky(canvas, stars, tick)

    # Background snowflakes
    for flake in flakes:
        if not flake.foreground:
            canvas.put(int(flake.x), int(flake.y), flake.char, flake.color)

    # Pine trees & village lanterns
    draw_pine_tree(canvas, cx=6, base_y=14, height_tiers=4, tick=tick)
    draw_pine_tree(canvas, cx=15, base_y=14, height_tiers=3, tick=tick)
    draw_lantern(canvas, x=20, ground_y=14, tick=tick)

    draw_lantern(canvas, x=39, ground_y=14, tick=tick)
    draw_pine_tree(canvas, cx=44, base_y=14, height_tiers=3, tick=tick)
    draw_pine_tree(canvas, cx=53, base_y=14, height_tiers=4, tick=tick)

    draw_tower(canvas, swing=swing, ringing=ringing, tick=tick)
    draw_ground(canvas, ringing=ringing, swing=swing, tick=tick)

    # Foreground snowflakes drifting across the scene (keep belfry clear)
    for flake in flakes:
        if flake.foreground:
            fx, fy = int(flake.x), int(flake.y)
            if 24 <= fx <= 35 and 3 <= fy <= 7:
                continue
            canvas.put(fx, fy, flake.char, flake.color)

    return canvas


def run_once() -> None:
    """Print a single finished mid-chime frame in colour and exit."""
    stars = make_stars()
    flakes = make_snowflakes()
    rng = random.Random(42)
    # Advance a few ticks so snowflakes are nicely spread and bell is mid-chime
    for t in range(2):
        advance_snowflakes(flakes, t, rng)
    canvas = render_frame(tick=2, stars=stars, flakes=flakes)
    sys.stdout.write(canvas.render() + "\n")
    sys.stdout.flush()


def run_animation(frame_delay: float = 0.11) -> None:
    """Run the endless bell-tower-in-the-snow animation until Ctrl+C."""
    stars = make_stars()
    flakes = make_snowflakes()
    rng = random.Random(99)
    running = True

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    previous_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    try:
        sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        tick = 0
        while running:
            canvas = render_frame(tick=tick, stars=stars, flakes=flakes)
            sys.stdout.write(HOME + canvas.render())
            sys.stdout.flush()
            advance_snowflakes(flakes, tick, rng)
            tick += 1
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A bell tower that rings in the snow (60x18 terminal scene)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
