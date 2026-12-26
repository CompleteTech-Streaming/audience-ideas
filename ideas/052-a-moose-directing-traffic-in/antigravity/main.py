#!/usr/bin/env python3
"""A moose directing traffic in a snowstorm (60x18 terminal animation)."""

from __future__ import annotations

import argparse
import random
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# Standard ANSI escape codes
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

WHITE = "\033[97m"
GRAY = "\033[90m"
CYAN = "\033[96m"
BLUE = "\033[34m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[92m"
YELLOW = "\033[33m"
BRIGHT_YELLOW = "\033[93m"
RED = "\033[91m"
ORANGE = "\033[38;5;208m"
BROWN = "\033[38;5;130m"
DARK_BROWN = "\033[38;5;94m"
ROAD_BG = "\033[48;5;236m"
NIGHT_BG = "\033[48;5;17m"


class Canvas:
    """Fixed-size character buffer with per-cell ANSI styling."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.styles: list[list[str]] = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, text: str, style: str = "") -> None:
        """Draw text starting at (x, y), clipped to canvas bounds."""
        if not (0 <= y < self.height):
            return
        for idx, ch in enumerate(text):
            cx = x + idx
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.styles[y][cx] = style

    def fill_rect(self, x: int, y: int, w: int, h: int, ch: str = " ", style: str = "") -> None:
        """Fill a rectangle with a character and style."""
        for row in range(y, y + h):
            if 0 <= row < self.height:
                for col in range(x, x + w):
                    if 0 <= col < self.width:
                        self.chars[row][col] = ch
                        self.styles[row][col] = style

    def get_char(self, x: int, y: int) -> str:
        """Return the character at (x, y) or space if out of bounds."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.chars[y][x]
        return " "

    def render(self, use_color: bool = True) -> str:
        """Render the canvas to a string with at most `width` visible chars per line."""
        lines: list[str] = []
        for y in range(self.height):
            if not use_color:
                lines.append("".join(self.chars[y]))
                continue
            parts: list[str] = []
            current_style = ""
            for x in range(self.width):
                st = self.styles[y][x]
                if st != current_style:
                    if current_style:
                        parts.append(RESET)
                    if st:
                        parts.append(st)
                    current_style = st
                parts.append(self.chars[y][x])
            if current_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


@dataclass
class Snowflake:
    """A single snowflake drifting diagonally in the blizzard."""

    x: float
    y: float
    speed_x: float
    speed_y: float
    glyph: str
    style: str


@dataclass
class Vehicle:
    """A vehicle on the snowy road."""

    x: float
    direction: int  # 1 = left-to-right, -1 = right-to-left
    kind: str  # "car" or "plow"
    color: str


def create_snowflakes(count: int = 42, seed: int = 2026) -> list[Snowflake]:
    """Create a deterministic list of snowflakes for the storm."""
    rng = random.Random(seed)
    glyphs = ["*", ".", "·", "'", "❄"]
    styles = [WHITE + BOLD, WHITE, CYAN, GRAY]
    flakes: list[Snowflake] = []
    for _ in range(count):
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH),
                y=rng.uniform(0, HEIGHT - 1),
                speed_x=rng.uniform(-1.1, -0.4),
                speed_y=rng.uniform(0.35, 0.75),
                glyph=rng.choice(glyphs[:4]),  # keep single-width ASCII/dot glyphs
                style=rng.choice(styles),
            )
        )
    return flakes


def step_snowflakes(flakes: list[Snowflake], wind_gust: float = 0.0) -> None:
    """Advance all snowflakes by one frame, wrapping around screen edges."""
    for flake in flakes:
        flake.x = (flake.x + flake.speed_x + wind_gust) % WIDTH
        flake.y = (flake.y + flake.speed_y) % (HEIGHT - 1)


def draw_pine_tree(canvas: Canvas, x: int, top_y: int) -> None:
    """Draw a snow-dusted pine tree."""
    layers = [
        (0, "^", WHITE + BOLD),
        (1, "/^\\", GREEN + BOLD),
        (2, "/*\\", WHITE),
        (3, "//*\\\\", GREEN),
        (4, "/~~~\\", GREEN + BOLD),
    ]
    for dy, text, style in layers:
        canvas.put(x + (2 - len(text) // 2), top_y + dy, text, style)
    canvas.put(x + 2, top_y + 5, "|", DARK_BROWN)


def draw_streetlamp(canvas: Canvas, x: int, top_y: int, frame: int) -> None:
    """Draw a glowing streetlamp illuminating the crossing."""
    canvas.put(x, top_y, ",-.", BRIGHT_YELLOW + BOLD)
    canvas.put(x, top_y + 1, "|*", BRIGHT_YELLOW + BOLD)
    for dy in range(2, 6):
        canvas.put(x, top_y + dy, "|", GRAY)
    # Warm light cone
    cone_style = BRIGHT_YELLOW if (frame % 6 != 0) else YELLOW
    canvas.put(x + 1, top_y + 2, "\\", cone_style + DIM)
    canvas.put(x + 2, top_y + 3, ".", cone_style + DIM)


def draw_backdrop(canvas: Canvas, frame: int) -> None:
    """Draw night sky, snowbanks, pine trees, streetlamp, and snowy road."""
    # Sky
    canvas.fill_rect(0, 0, WIDTH, 6, " ", NIGHT_BG)
    # Distant snow-covered hills / snowbank top
    canvas.put(0, 5, "~" * WIDTH, WHITE + NIGHT_BG)

    # Pine trees on left and right
    draw_pine_tree(canvas, 2, 0)
    draw_pine_tree(canvas, 9, 1)
    draw_pine_tree(canvas, 48, 1)
    draw_pine_tree(canvas, 54, 0)

    # Streetlamp near center-left
    draw_streetlamp(canvas, 20, 1, frame)

    # Upper road shoulder (snowbank)
    canvas.fill_rect(0, 6, WIDTH, 1, "_", WHITE)
    canvas.put(0, 6, "▄▄▄  ▄▄▄▄   ▄▄▄", WHITE + BOLD)
    canvas.put(44, 6, "▄▄▄  ▄▄▄▄▄  ▄▄▄", WHITE + BOLD)

    # Road surface (rows 7..15)
    canvas.fill_rect(0, 7, WIDTH, 9, " ", ROAD_BG)

    # Crosswalk stripes around moose (cols 23..36)
    for row in (8, 10, 12, 14):
        canvas.put(23, row, "══", WHITE + BOLD + ROAD_BG)
        canvas.put(35, row, "══", WHITE + BOLD + ROAD_BG)

    # Dashed center lane divider (row 11)
    for col in range(0, WIDTH, 6):
        if col + 3 <= 21 or col >= 38:
            canvas.put(col, 11, "───", BRIGHT_YELLOW + ROAD_BG)

    # Lower snowbank (row 16)
    canvas.fill_rect(0, 16, WIDTH, 1, "▀", WHITE + BOLD)
    canvas.put(18, 16, "  MOOSE XING  ", BRIGHT_YELLOW + BOLD)


def draw_car(canvas: Canvas, vehicle: Vehicle, stopped: bool) -> None:
    """Draw a car or snowplow on the road."""
    x = int(round(vehicle.x))
    if vehicle.direction == 1:
        # Upper-ish or lower lane: left-to-right on row 13..15
        y = 13
        if vehicle.kind == "plow":
            canvas.put(x, y, " ▄▄▄▄▄ ", WHITE + BOLD + ROAD_BG)
            canvas.put(x, y + 1, "[▓▓▓▓▓]\\", vehicle.color + BOLD + ROAD_BG)
            canvas.put(x, y + 2, " o   o  \\", GRAY + ROAD_BG)
            # Headlight beam
            beam = "==>" if not stopped else ">"
            canvas.put(x + 9, y + 1, beam, BRIGHT_YELLOW + BOLD + ROAD_BG)
        else:
            canvas.put(x, y, "  ▄▄▄  ", WHITE + BOLD + ROAD_BG)
            canvas.put(x, y + 1, "▄[███]▄", vehicle.color + BOLD + ROAD_BG)
            canvas.put(x, y + 2, " o   o ", GRAY + ROAD_BG)
            # Taillight & headlight
            canvas.put(x, y + 1, "*", RED + BOLD + ROAD_BG)
            beam = ">>" if not stopped else ">"
            canvas.put(x + 7, y + 1, beam, BRIGHT_YELLOW + BOLD + ROAD_BG)
    else:
        # Right-to-left on row 7..9
        y = 7
        canvas.put(x, y, "  ▄▄▄  ", WHITE + BOLD + ROAD_BG)
        canvas.put(x, y + 1, "▄[███]▄", vehicle.color + BOLD + ROAD_BG)
        canvas.put(x, y + 2, " o   o ", GRAY + ROAD_BG)
        beam = "<<" if not stopped else "<"
        canvas.put(x - len(beam), y + 1, beam, BRIGHT_YELLOW + BOLD + ROAD_BG)
        canvas.put(x + 6, y + 1, "*", RED + BOLD + ROAD_BG)


def draw_moose(canvas: Canvas, phase: str, frame: int) -> None:
    """Draw the moose in the center of the crossing wearing a high-vis vest.

    phase:
      - "STOP_LEFT": holds STOP sign toward left lane, waves right lane through
      - "STOP_RIGHT": holds STOP sign toward right lane, waves left lane through
    """
    mx = 26
    my = 7

    # Wide palmate antlers
    canvas.put(mx - 2, my, "\\_/\\_", BROWN + BOLD + ROAD_BG)
    canvas.put(mx + 5, my, "_/\\_/", BROWN + BOLD + ROAD_BG)
    canvas.put(mx - 1, my + 1, "\\___\\_/___/", BROWN + BOLD + ROAD_BG)

    # Moose head, ears & long snout
    canvas.put(mx + 1, my + 2, "(o o)", DARK_BROWN + BOLD + ROAD_BG)
    canvas.put(mx + 2, my + 2, "o o", WHITE + BOLD + ROAD_BG)
    canvas.put(mx + 1, my + 3, "(───)", BROWN + BOLD + ROAD_BG)

    # High-vis reflective traffic vest (bright orange & neon yellow stripes)
    canvas.put(mx, my + 4, "╔═════╗", BRIGHT_YELLOW + BOLD + ROAD_BG)
    canvas.put(mx, my + 5, "║▓▒▒▒▓║", ORANGE + BOLD + ROAD_BG)
    canvas.put(mx, my + 6, "╚═════╝", BRIGHT_YELLOW + BOLD + ROAD_BG)

    # Legs / hooves
    canvas.put(mx + 1, my + 7, "|| ||", DARK_BROWN + BOLD + ROAD_BG)

    # Traffic signals in hooves
    if phase == "STOP_LEFT":
        # Left hoof holds red STOP paddle; right hoof waves green GO baton
        canvas.put(mx - 7, my + 3, "[STOP]", RED + BOLD + ROAD_BG)
        canvas.put(mx - 1, my + 4, "\\", BROWN + BOLD + ROAD_BG)
        wave = "/" if frame % 2 == 0 else "-"
        canvas.put(mx + 7, my + 4, wave, BROWN + BOLD + ROAD_BG)
        canvas.put(mx + 8, my + 3, "(GO)", BRIGHT_GREEN + BOLD + ROAD_BG)
    else:
        # Right hoof holds red STOP paddle; left hoof waves green GO baton
        wave = "\\" if frame % 2 == 0 else "-"
        canvas.put(mx - 1, my + 4, wave, BROWN + BOLD + ROAD_BG)
        canvas.put(mx - 5, my + 3, "(GO)", BRIGHT_GREEN + BOLD + ROAD_BG)
        canvas.put(mx + 7, my + 4, "/", BROWN + BOLD + ROAD_BG)
        canvas.put(mx + 8, my + 3, "[STOP]", RED + BOLD + ROAD_BG)


def draw_snow(canvas: Canvas, flakes: list[Snowflake]) -> None:
    """Overlay snowflakes onto sky and empty road cells without obscuring text."""
    for flake in flakes:
        fx = int(flake.x) % WIDTH
        fy = int(flake.y) % (HEIGHT - 1)
        # Keep the moose and its signs crisp in the center crossing
        if 19 <= fx <= 39 and 7 <= fy <= 15:
            continue
        existing = canvas.get_char(fx, fy)
        if existing in (" ", "~"):
            bg = ROAD_BG if 7 <= fy <= 15 else (NIGHT_BG if fy <= 5 else "")
            canvas.put(fx, fy, flake.glyph, flake.style + bg)


def draw_status_bar(canvas: Canvas, phase: str) -> None:
    """Draw the bottom status banner on row 17."""
    if phase == "STOP_LEFT":
        msg = " * BLIZZARD XING *  [STOP] Eastbound | [GO] Westbound  ^C "
    else:
        msg = " * BLIZZARD XING *  [GO] Eastbound | [STOP] Westbound  ^C "
    padded = msg[:WIDTH].ljust(WIDTH)
    canvas.put(0, HEIGHT - 1, padded, CYAN + BOLD)


def update_vehicles(vehicles: list[Vehicle], phase: str) -> dict[int, bool]:
    """Move vehicles according to the moose's traffic signal; return stopped map."""
    stopped: dict[int, bool] = {}
    for idx, v in enumerate(vehicles):
        if v.direction == 1:
            # Eastbound stops before crosswalk around x=13..15 when STOP_LEFT
            at_stop_line = 11.0 <= v.x <= 15.0
            is_stopped = (phase == "STOP_LEFT") and at_stop_line
            stopped[idx] = is_stopped
            if not is_stopped:
                v.x += 1.2
                if v.x > WIDTH + 2:
                    v.x = -9.0
        else:
            # Westbound stops before crosswalk around x=38..42 when STOP_RIGHT
            at_stop_line = 37.0 <= v.x <= 42.0
            is_stopped = (phase == "STOP_RIGHT") and at_stop_line
            stopped[idx] = is_stopped
            if not is_stopped:
                v.x -= 1.2
                if v.x < -10:
                    v.x = WIDTH + 2.0
    return stopped


def render_frame(
    frame: int,
    flakes: list[Snowflake],
    vehicles: list[Vehicle],
    use_color: bool = True,
) -> str:
    """Build and render a single 60x18 frame."""
    phase = "STOP_LEFT" if (frame // 14) % 2 == 0 else "STOP_RIGHT"
    stopped = update_vehicles(vehicles, phase)

    canvas = Canvas(WIDTH, HEIGHT)
    draw_backdrop(canvas, frame)
    for idx, vehicle in enumerate(vehicles):
        draw_car(canvas, vehicle, stopped[idx])
    draw_moose(canvas, phase, frame)
    draw_snow(canvas, flakes)
    draw_status_bar(canvas, phase)
    return canvas.render(use_color=use_color)


def build_once_scene(use_color: bool = True) -> str:
    """Return a deterministic, composed 60x18 snapshot for --once mode."""
    flakes = create_snowflakes(count=46, seed=2026)
    for _ in range(10):
        step_snowflakes(flakes, wind_gust=-0.2)

    vehicles = [
        Vehicle(x=13.0, direction=1, kind="car", color=CYAN),
        Vehicle(x=44.0, direction=-1, kind="car", color=BRIGHT_YELLOW),
    ]
    # Frame 6 is in STOP_LEFT phase: eastbound car is stopped at crosswalk,
    # westbound car is rolling past the moose's green GO signal.
    return render_frame(frame=6, flakes=flakes, vehicles=vehicles, use_color=use_color)


def run_animation(fps: float = 8.0) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    flakes = create_snowflakes(count=46, seed=2026)
    vehicles = [
        Vehicle(x=4.0, direction=1, kind="car", color=CYAN),
        Vehicle(x=48.0, direction=-1, kind="car", color=BRIGHT_YELLOW),
    ]
    delay = 1.0 / fps
    frame = 0
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while True:
            wind = -0.35 if (frame // 10) % 3 == 0 else -0.1
            step_snowflakes(flakes, wind_gust=wind)
            output = render_frame(frame, flakes, vehicles, use_color=True)
            sys.stdout.write("\033[H" + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="A moose directing traffic in a snowstorm."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one coloured 60x18 picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(build_once_scene(use_color=True))
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
