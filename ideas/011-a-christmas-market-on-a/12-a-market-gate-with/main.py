#!/usr/bin/env python3
"""A Christmas market gate with blinking lights and falling snow."""

from __future__ import annotations

import argparse
import random
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI color helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

FG_WHITE = "\x1b[97m"
FG_SNOW = "\x1b[38;5;255m"
FG_ICE = "\x1b[38;5;153m"
FG_BLUE_NIGHT = "\x1b[38;5;68m"
FG_GOLD = "\x1b[38;5;220m"
FG_WARM_AMBER = "\x1b[38;5;214m"
FG_ORANGE = "\x1b[38;5;208m"
FG_RED = "\x1b[38;5;196m"
FG_GREEN = "\x1b[38;5;34m"
FG_DARK_GREEN = "\x1b[38;5;28m"
FG_PINE = "\x1b[38;5;22m"
FG_WOOD = "\x1b[38;5;130m"
FG_DARK_WOOD = "\x1b[38;5;94m"
FG_STONE = "\x1b[38;5;244m"
FG_DARK_STONE = "\x1b[38;5;239m"
FG_CYAN = "\x1b[38;5;51m"
FG_MAGENTA = "\x1b[38;5;201m"
FG_DIM_GOLD = "\x1b[38;5;136m"
FG_DIM_RED = "\x1b[38;5;88m"
FG_DIM_GREEN = "\x1b[38;5;22m"
FG_DIM_CYAN = "\x1b[38;5;23m"

LIGHT_PALETTE = [
    (FG_RED, FG_DIM_RED),
    (FG_GOLD, FG_DIM_GOLD),
    (FG_GREEN, FG_DIM_GREEN),
    (FG_CYAN, FG_DIM_CYAN),
    (FG_WARM_AMBER, FG_DIM_GOLD),
    (FG_MAGENTA, FG_DIM_RED),
]


@dataclass
class Snowflake:
    """Represents a single falling snowflake."""

    x: float
    y: float
    speed_y: float
    drift_x: float
    char: str
    color: str


@dataclass(frozen=True)
class LightBulb:
    """A blinking light position on the gate or trees."""

    row: int
    col: int
    palette_idx: int
    phase: int
    char_on: str = "●"
    char_off: str = "·"


def build_base_scene() -> list[list[tuple[str, str]]]:
    """Build the 60x18 static scene grid of (char, ansi_color)."""
    grid: list[list[tuple[str, str]]] = [
        [(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)
    ]

    def put(r: int, c: int, ch: str, color: str = "") -> None:
        if 0 <= r < HEIGHT and 0 <= c < WIDTH:
            grid[r][c] = (ch, color)

    def put_str(r: int, c: int, text: str, color: str = "") -> None:
        for i, ch in enumerate(text):
            put(r, c + i, ch, color)

    # Stars & crescent moon in the night sky
    stars = [
        (0, 3, "·"), (0, 14, "✦"), (0, 46, "·"), (0, 56, "·"),
        (1, 7, "·"), (1, 20, "·"), (1, 51, "✦"), (2, 2, "·"),
        (2, 57, "·"), (3, 6, "·"), (3, 53, "·"),
    ]
    for r, c, ch in stars:
        put(r, c, ch, FG_ICE if ch == "·" else FG_GOLD)
    put_str(1, 54, "☾", FG_GOLD)

    # Gate pitched roof / arch top (centered around col 30)
    # Row 1: Peak star
    put(1, 30, "★", FG_GOLD)
    # Row 2: Snow-topped gable (cols 24..36, center 30)
    put_str(2, 24, "╭───────────╮", FG_SNOW)
    put_str(2, 25, "▄▄▄▄▄▄▄▄▄▄▄", FG_SNOW)
    # Row 3: Upper arch beam with snow (cols 15..45, center 30)
    put_str(3, 15, "╭────────╯", FG_SNOW)
    put_str(3, 25, "░░░░░░░░░░░", FG_WOOD)
    put_str(3, 36, "╰────────╮", FG_SNOW)
    # Row 4: Festive signboard frame (cols 9..51, width 43)
    put_str(4, 9, "╭───┴───────────────────────────────────┴───╮", FG_WOOD)
    # Row 5: Signboard text (cols 9..51, width 43)
    put_str(5, 9, "│", FG_WOOD)
    put_str(5, 10, "  ✦  C H R I S T M A S   M A R K E T  ✦  ", FG_GOLD)
    put_str(5, 51, "│", FG_WOOD)
    # Row 6: Lower arch lintel + evergreen garland (cols 9..51)
    put_str(6, 9, "╰─┬───────────────────────────────────────┬─╯", FG_WOOD)
    put_str(6, 14, "≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈", FG_GREEN)

    # Gate pillars (left: cols 9..13, right: cols 47..51)
    for r in range(7, 15):
        put_str(r, 9, "║▓█▓║", FG_STONE)
        put_str(r, 47, "║▓█▓║", FG_STONE)
    # Pillar bases
    put_str(15, 8, "▄█████▄", FG_DARK_STONE)
    put_str(15, 46, "▄█████▄", FG_DARK_STONE)

    # Hanging lanterns on inner gate pillars (rows 8..10)
    for c in (14, 44):
        put_str(7, c, "─┬─", FG_DARK_STONE)
        put_str(8, c, "╭─╮", FG_DARK_STONE)
        put(9, c, "│", FG_DARK_STONE)
        put(9, c + 1, "☼", FG_WARM_AMBER)
        put(9, c + 2, "│", FG_DARK_STONE)
        put_str(10, c, "╰─╯", FG_DARK_STONE)

    # Open wrought-iron gate leaves (swung inward at sides)
    for r in range(11, 15):
        put_str(r, 14, "┼─┼", FG_DARK_STONE)
        put_str(r, 44, "┼─┼", FG_DARK_STONE)

    # Distant cozy Christmas market seen through the archway (cols 18..42, rows 8..14)
    # Tiny distant market stalls
    put_str(10, 20, "╱▲▲▲╲", FG_RED)
    put_str(11, 20, "│▒▓▒│", FG_WARM_AMBER)
    put_str(12, 20, "┴───┴", FG_DARK_WOOD)

    put_str(10, 36, "╱▲▲▲╲", FG_RED)
    put_str(11, 36, "│▒▓▒│", FG_WARM_AMBER)
    put_str(12, 36, "┴───┴", FG_DARK_WOOD)

    # Distant market Christmas tree in center plaza
    put(8, 30, "★", FG_GOLD)
    put_str(9, 29, "╱▲╲", FG_GREEN)
    put_str(10, 28, "╱▲▲▲╲", FG_GREEN)
    put_str(11, 27, "╱▲▲▲▲▲╲", FG_DARK_GREEN)
    put(12, 30, "║", FG_DARK_WOOD)

    # Perspective snowy cobblestone path through the gate
    put_str(13, 25, "╱░░░░░░░╲", FG_ICE)
    put_str(14, 22, "╱░░░░░░░░░░░░░╲", FG_ICE)
    put_str(15, 19, "╱░░░░░░░░░░░░░░░░░░░╲", FG_ICE)

    # Left & Right snow-laden pine trees
    def draw_pine(base_row: int, center_col: int) -> None:
        put(base_row - 5, center_col, "▲", FG_SNOW)
        put_str(base_row - 4, center_col - 1, "╱▲╲", FG_GREEN)
        put_str(base_row - 3, center_col - 2, "╱▲▲▲╲", FG_GREEN)
        put_str(base_row - 2, center_col - 3, "╱▲▲▲▲▲╲", FG_DARK_GREEN)
        put_str(base_row - 1, center_col - 3, "▀▀▀▀▀▀▀", FG_SNOW)
        put(base_row, center_col, "║", FG_DARK_WOOD)

    draw_pine(14, 4)
    draw_pine(14, 55)

    # Snowy ground & drifts (rows 15..17)
    for c in range(WIDTH):
        if c < 19 or c > 40:
            put(15, c, "▂" if c % 3 == 0 else "▄", FG_SNOW)
        if 17 <= c <= 43:
            put(16, c, "░" if c % 5 != 0 else "·", FG_ICE)
        else:
            put(16, c, "▓" if c % 4 == 0 else "█", FG_SNOW)
        put(17, c, "▀" if (16 <= c <= 44 and c % 3 == 0) else "▄", FG_ICE if c % 2 == 0 else FG_SNOW)

    # Re-stamp pillar bases over ground row 15 so they sit cleanly
    put_str(15, 8, "▄█████▄", FG_DARK_STONE)
    put_str(15, 46, "▄█████▄", FG_DARK_STONE)

    return grid


def build_lights() -> list[LightBulb]:
    """Create blinking light positions along the gate arch, pillars, and trees."""
    lights: list[LightBulb] = []

    # Garland lights across the main arch (row 6, cols 14..47)
    for idx, col in enumerate(range(14, 48, 2)):
        lights.append(
            LightBulb(
                row=6,
                col=col,
                palette_idx=idx % len(LIGHT_PALETTE),
                phase=idx % 4,
                char_on="●",
                char_off="○",
            )
        )

    # Upper arch lights (row 3)
    for idx, col in enumerate([16, 19, 22, 38, 41, 44]):
        lights.append(
            LightBulb(
                row=3,
                col=col,
                palette_idx=(idx + 1) % len(LIGHT_PALETTE),
                phase=(idx + 2) % 4,
                char_on="✦",
                char_off="·",
            )
        )

    # Pillar spiral lights
    for idx, row in enumerate(range(7, 14, 2)):
        lights.append(LightBulb(row=row, col=10, palette_idx=idx % len(LIGHT_PALETTE), phase=idx % 3))
        lights.append(LightBulb(row=row + 1, col=12, palette_idx=(idx + 2) % len(LIGHT_PALETTE), phase=(idx + 1) % 3))
        lights.append(LightBulb(row=row, col=48, palette_idx=(idx + 1) % len(LIGHT_PALETTE), phase=idx % 3))
        lights.append(LightBulb(row=row + 1, col=50, palette_idx=(idx + 3) % len(LIGHT_PALETTE), phase=(idx + 2) % 3))

    # Distant market tree lights
    lights.append(LightBulb(row=10, col=30, palette_idx=0, phase=0, char_on="*", char_off="·"))
    lights.append(LightBulb(row=11, col=28, palette_idx=1, phase=1, char_on="*", char_off="·"))
    lights.append(LightBulb(row=11, col=32, palette_idx=3, phase=2, char_on="*", char_off="·"))

    # Side pine tree ornaments
    lights.append(LightBulb(row=11, col=4, palette_idx=0, phase=0, char_on="●", char_off="·"))
    lights.append(LightBulb(row=12, col=3, palette_idx=1, phase=1, char_on="●", char_off="·"))
    lights.append(LightBulb(row=12, col=5, palette_idx=3, phase=2, char_on="●", char_off="·"))
    lights.append(LightBulb(row=11, col=55, palette_idx=1, phase=1, char_on="●", char_off="·"))
    lights.append(LightBulb(row=12, col=54, palette_idx=0, phase=2, char_on="●", char_off="·"))
    lights.append(LightBulb(row=12, col=56, palette_idx=3, phase=0, char_on="●", char_off="·"))

    return lights


def init_snowflakes(count: int = 26, seed: int = 2026) -> list[Snowflake]:
    """Initialize a deterministic set of snowflakes."""
    rng = random.Random(seed)
    chars = ["*", "·", "❄", ".", "·", "*"]
    colors = [FG_WHITE, FG_SNOW, FG_ICE, FG_SNOW, FG_ICE, FG_WHITE]
    flakes: list[Snowflake] = []
    for _ in range(count):
        idx = rng.randrange(len(chars))
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 2),
                speed_y=rng.uniform(0.35, 0.85),
                drift_x=rng.uniform(-0.25, 0.35),
                char=chars[idx],
                color=colors[idx],
            )
        )
    return flakes


def step_snowflakes(flakes: list[Snowflake], rng: random.Random) -> None:
    """Advance snowflake positions by one animation frame."""
    for flake in flakes:
        flake.y += flake.speed_y
        flake.x = (flake.x + flake.drift_x) % WIDTH
        if flake.y >= HEIGHT - 1:
            flake.y = 0.0
            flake.x = rng.uniform(0, WIDTH - 1)


def render_frame(
    base_grid: list[list[tuple[str, str]]],
    lights: list[LightBulb],
    flakes: list[Snowflake],
    tick: int,
) -> str:
    """Render one 60x18 frame with ANSI color codes."""
    frame = [row[:] for row in base_grid]

    # Twinkle lights: each light cycles on/off with its phase
    for bulb in lights:
        is_on = ((tick + bulb.phase) % 4) != 0
        on_color, off_color = LIGHT_PALETTE[bulb.palette_idx]
        ch = bulb.char_on if is_on else bulb.char_off
        color = on_color if is_on else off_color
        frame[bulb.row][bulb.col] = (ch, color)

    # Pulse lantern flames subtly
    lantern_char = "☼" if tick % 2 == 0 else "✦"
    lantern_color = FG_GOLD if tick % 2 == 0 else FG_WARM_AMBER
    frame[9][15] = (lantern_char, lantern_color)
    frame[9][45] = (lantern_char, lantern_color)

    # Overlay falling snow (preserve signboard text and lantern flames)
    for flake in flakes:
        r = int(flake.y)
        c = int(flake.x) % WIDTH
        if 0 <= r < HEIGHT - 1:
            if r == 5 and 9 <= c <= 51:
                continue
            if 8 <= r <= 10 and (14 <= c <= 16 or 44 <= c <= 46):
                continue
            frame[r][c] = (flake.char, flake.color)

    lines: list[str] = []
    for row in frame:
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


def run_once() -> str:
    """Render a single finished frame and return it."""
    base_grid = build_base_scene()
    lights = build_lights()
    flakes = init_snowflakes(count=26, seed=2026)
    return render_frame(base_grid, lights, flakes, tick=2)


def run_animation(fps: float = 6.0) -> None:
    """Run the terminal animation until Ctrl+C."""
    base_grid = build_base_scene()
    lights = build_lights()
    flakes = init_snowflakes(count=26, seed=2026)
    rng = random.Random(42)
    delay = 1.0 / fps

    def handle_sigterm(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, handle_sigterm)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    tick = 0
    try:
        while True:
            output = render_frame(base_grid, lights, flakes, tick)
            sys.stdout.write(HOME_CURSOR + output)
            sys.stdout.flush()
            time.sleep(delay)
            step_snowflakes(flakes, rng)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A Christmas market gate with blinking lights and snow."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        print(run_once())
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
