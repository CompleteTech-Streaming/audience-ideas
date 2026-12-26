#!/usr/bin/env python3
"""A squirrel skiing down a snowy rooftop — terminal animation."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 17
DEFAULT_FPS = 15.0

# ANSI color helpers (256-color palette for rich winter/Christmas tones)
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
HOME = "\x1b[H"
CLEAR = "\x1b[2J"


def fg(code: int) -> str:
    """Return an ANSI 256-color foreground escape sequence."""
    return f"\x1b[38;5;{code}m"


C_SKY_STAR = fg(229)     # pale starlight
C_MOON = fg(222)         # warm moon gold
C_SNOW = fg(255)         # crisp white snow
C_SNOW_DIM = fg(250)     # shaded snow / ski track
C_SMOKE = fg(246)        # chimney smoke
C_BRICK = fg(160)        # chimney brick red
C_ROOF_EDGE = fg(94)     # dark wood eaves
C_WALL = fg(52)          # cozy dark timber wall
C_WINDOW = fg(220)       # warm glowing window
C_FRAME = fg(130)        # window frame
C_PINE = fg(34)          # evergreen pine
C_TRUNK = fg(94)         # tree trunk
C_SQUIRREL = fg(208)     # chestnut-orange squirrel
C_TAIL = fg(166)         # deeper russet tail
C_BELLY = fg(223)        # cream belly / cheek
C_SCARF = fg(196)        # festive red scarf
C_SKI = fg(45)           # bright cyan skis
C_POLE = fg(252)         # silver ski pole
C_ICICLE = fg(159)       # pale ice blue
C_GROUND = fg(253)       # snowy yard

LIGHT_COLORS = (fg(196), fg(46), fg(220), fg(51), fg(201))


class Cell(NamedTuple):
    ch: str
    color: str = ""


class Canvas:
    """Fixed-size 2D character canvas with per-cell ANSI color."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell(" ", "") for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single-width character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.grid[y][x] = Cell(ch, color)

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the canvas to a string with minimal ANSI color switches."""
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            cur_color = ""
            for cell in row:
                if cell.color != cur_color:
                    if cell.color:
                        parts.append(cell.color)
                    else:
                        parts.append(RESET)
                    cur_color = cell.color
                parts.append(cell.ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def roof_y(x: int) -> float:
    """Return the y-coordinate of the snow surface on the roof at column x."""
    # Roof spans x = 5..52, sloping from y = 4.2 down to y = 13.8
    base = 4.2 + (x - 5) * 0.204
    # Add a small cozy snow jump bump around x = 33..37
    if 32 <= x <= 38:
        bump = math.sin((x - 32) / 6.0 * math.pi) * 0.9
        return base - bump
    return base


def squirrel_pose(t: float) -> tuple[float, float, bool]:
    """Return (x, y, airborne) for the squirrel at animation time t."""
    # Cycle every 60 frames (~4 seconds at 15 fps)
    cycle = 60.0
    phase = (t % cycle) / cycle
    x = 7.0 + phase * 42.0  # x goes from 7 to 49

    surface_y = roof_y(int(round(x)))
    # Little jump off the snow bump between x = 36 and x = 44
    airborne = 36.0 <= x <= 44.5
    if airborne:
        jump_t = (x - 36.0) / 8.5
        arc = math.sin(jump_t * math.pi) * 2.1
        y = surface_y - arc
    else:
        y = surface_y
    return x, y, airborne


def draw_sky(canvas: Canvas, frame: int) -> None:
    """Draw twinkling stars, crescent moon, and falling snowflakes."""
    stars = [
        (3, 1, "*"), (16, 0, "+"), (23, 2, "."), (29, 1, "*"),
        (36, 0, "."), (42, 2, "+"), (46, 1, "."), (57, 2, "*"),
        (2, 6, "."), (20, 4, "*"), (33, 4, "."), (44, 5, "*"),
    ]
    for idx, (sx, sy, ch) in enumerate(stars):
        if (frame + idx * 3) % 14 < 11:
            canvas.put(sx, sy, ch, C_SKY_STAR)

    # Crescent moon in upper right
    canvas.text(52, 1, "_", C_MOON)
    canvas.text(51, 2, "( `.", C_MOON)
    canvas.text(52, 3, "`._)", C_MOON)

    # Falling snowflakes (deterministic pseudo-random positions)
    for i in range(18):
        fx = (i * 7 + (frame // 2) + (i % 3)) % WIDTH
        fy = (i * 5 + frame) % (HEIGHT - 2)
        # Only draw snowflakes in open sky (above roof or outside house)
        if fx < 5 or fx > 52 or fy < int(roof_y(fx)) - 1:
            flake = "*" if i % 3 == 0 else "."
            canvas.put(fx, fy, flake, C_SNOW)


def draw_house_and_roof(canvas: Canvas, frame: int) -> None:
    """Draw the cozy winter house, chimney with smoke, windows, and snowy roof."""
    # Chimney on upper-left roof (x=9..12, y=1..4)
    canvas.text(9, 1, "____", C_SNOW)
    canvas.text(9, 2, "|##|", C_BRICK)
    canvas.text(9, 3, "|##|", C_BRICK)
    canvas.text(9, 4, "|##|", C_BRICK)

    # Rising chimney smoke puffs
    smoke_chars = ("o", "~", "(", ".")
    for s in range(4):
        step = (frame + s * 5) % 20
        sx = 11 + step // 3
        sy = 1 - (step // 7)
        if 0 <= sy <= 1 and sx < WIDTH:
            ch = smoke_chars[(s + step // 4) % len(smoke_chars)]
            canvas.put(sx, sy, ch, C_SMOKE)

    # House wall under the roof (x=6..51) with subtle timber framing
    for x in range(6, 52):
        ry = int(round(roof_y(x)))
        for y in range(ry + 2, HEIGHT - 2):
            if x == 6 or x == 51:
                canvas.put(x, y, "|", C_ROOF_EDGE)
            elif y % 2 == 0 and x % 4 == 0:
                canvas.put(x, y, ".", C_WALL)

    # Cozy glowing attic window (x=12..18, y=10..13)
    canvas.text(12, 10, "+--+--+", C_FRAME)
    canvas.text(12, 11, "|##|##|", C_WINDOW)
    canvas.text(12, 12, "+--+--+", C_FRAME)
    canvas.text(12, 13, "|##|##|", C_WINDOW)
    canvas.text(12, 14, "+--+--+", C_FRAME)

    # Second smaller glowing window (x=25..30, y=12..14)
    canvas.text(25, 12, "+----+", C_FRAME)
    canvas.text(25, 13, "|####|", C_WINDOW)
    canvas.text(25, 14, "+----+", C_FRAME)

    # Snow blanket on the roof + festive eaves lights
    prev_ry = int(round(roof_y(5)))
    for x in range(5, 53):
        ry = int(round(roof_y(x)))
        # Smooth snow slope: use '\\' when stepping down, '_' otherwise
        if x == 5:
            canvas.put(x, ry, "/", C_SNOW)
        elif ry > prev_ry:
            canvas.put(x, ry, "\\", C_SNOW)
        else:
            canvas.put(x, ry, "_", C_SNOW)
        prev_ry = ry

        # Eaves trim & twinkling fairy lights just below roof snow
        if ry + 1 < HEIGHT - 2:
            if x % 3 == 0:
                c = LIGHT_COLORS[(x // 3 + frame // 4) % len(LIGHT_COLORS)]
                canvas.put(x, ry + 1, "*", c)
            elif x % 3 == 1:
                canvas.put(x, ry + 1, "v", C_ICICLE)
            else:
                canvas.put(x, ry + 1, "-", C_ROOF_EDGE)


def draw_trees_and_ground(canvas: Canvas, frame: int) -> None:
    """Draw snowy ground and a festive pine tree on each side."""
    # Left small pine tree (x=0..4, y=10..15)
    canvas.text(2, 10, "*", C_SKY_STAR if frame % 6 < 4 else C_WINDOW)
    canvas.text(1, 11, "/^\\", C_PINE)
    canvas.text(1, 12, "/_\\", C_SNOW)
    canvas.text(0, 13, "/^^^\\", C_PINE)
    canvas.text(2, 14, "|", C_TRUNK)

    # Right pine tree (x=54..58, y=9..15)
    canvas.text(56, 9, "*", C_WINDOW if frame % 8 < 5 else C_SKY_STAR)
    canvas.text(55, 10, "/^\\", C_PINE)
    canvas.text(54, 11, "/^^^\\", C_PINE)
    canvas.text(54, 12, "/_ _\\", C_SNOW)
    canvas.text(53, 13, "/^^^^^\\", C_PINE)
    canvas.text(56, 14, "|", C_TRUNK)

    # Snowy ground at y=15 and y=16
    for x in range(WIDTH):
        canvas.put(x, HEIGHT - 2, "~" if x % 4 == 0 else "_", C_GROUND)
        canvas.put(x, HEIGHT - 1, "." if (x + 1) % 5 == 0 else " ", C_SNOW_DIM)


def draw_ski_tracks(canvas: Canvas, sq_x: float) -> None:
    """Draw twin ski tracks carved into the roof snow behind the squirrel."""
    end_x = min(int(sq_x), 36)
    for x in range(7, end_x):
        ry = int(round(roof_y(x)))
        canvas.put(x, ry, "=", C_SNOW_DIM)


def draw_squirrel(canvas: Canvas, sq_x: float, sq_y: float, airborne: bool, frame: int) -> None:
    """Draw the skiing squirrel with fluffy tail, red scarf, and skis."""
    bx = int(round(sq_x))
    by = int(round(sq_y))

    # Tail (fluffy, curled up behind)
    canvas.put(bx - 3, by - 2, "_", C_TAIL)
    canvas.put(bx - 4, by - 1, "(", C_TAIL)
    canvas.put(bx - 3, by - 1, "\\", C_TAIL)
    canvas.put(bx - 2, by - 1, "_", C_TAIL)
    canvas.put(bx - 4, by, "`", C_TAIL)

    # Fluttering red scarf
    scarf_wave = "~" if (frame % 4) < 2 else "-"
    canvas.put(bx - 3, by, scarf_wave, C_SCARF)
    canvas.put(bx - 2, by, "-", C_SCARF)

    # Squirrel head & ears
    canvas.put(bx, by - 2, "/", C_SQUIRREL)
    canvas.put(bx + 1, by - 2, "\\", C_SQUIRREL)
    canvas.put(bx - 1, by - 1, "/", C_SQUIRREL)
    canvas.put(bx, by - 1, "o", C_BELLY)
    canvas.put(bx + 1, by - 1, ".", C_SQUIRREL)
    canvas.put(bx + 2, by - 1, ">", C_BELLY)

    # Body & ski pole
    canvas.put(bx - 1, by, "(", C_SQUIRREL)
    canvas.put(bx, by, "_", C_BELLY)
    canvas.put(bx + 1, by, "_", C_BELLY)
    canvas.put(bx + 2, by, ")", C_SQUIRREL)
    canvas.put(bx + 3, by, "\\", C_POLE)

    # Skis
    ski_y = by + 1
    if airborne:
        # Tilted upward/level mid-jump!
        canvas.text(bx - 1, ski_y, "\\====", C_SKI)
        # Joyful snow spray under skis
        canvas.put(bx - 2, ski_y + 1, "*", C_SNOW)
        canvas.put(bx + 1, ski_y + 1, ".", C_SNOW)
    else:
        canvas.text(bx - 1, ski_y, "\\===\\", C_SKI)
        # Snow spray behind tail of skis
        if frame % 2 == 0:
            canvas.put(bx - 2, ski_y, "*", C_SNOW)
        else:
            canvas.put(bx - 2, ski_y, "'", C_SNOW)


def render_frame(frame: int) -> str:
    """Build and render a complete 60x17 frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    sq_x, sq_y, airborne = squirrel_pose(float(frame))

    draw_sky(canvas, frame)
    draw_house_and_roof(canvas, frame)
    draw_trees_and_ground(canvas, frame)
    draw_ski_tracks(canvas, sq_x)
    draw_squirrel(canvas, sq_x, sq_y, airborne, frame)

    return canvas.render()


def run_once() -> None:
    """Print one finished color picture and exit."""
    # Frame 43 puts the squirrel mid-jump off the snow bump with full ski tracks!
    print(render_frame(43))


def run_animation(fps: float = DEFAULT_FPS) -> None:
    """Run the looping terminal animation until Ctrl+C."""
    delay = 1.0 / max(1.0, fps)
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, handle_sigint)

    sys.stdout.write(HIDE_CURSOR + CLEAR)
    sys.stdout.flush()
    frame = 0
    try:
        while running:
            output = HOME + render_frame(frame)
            sys.stdout.write(output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A squirrel skiing down a snowy rooftop."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=DEFAULT_FPS,
        help="Animation frames per second (default: 15).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation(fps=args.fps)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
