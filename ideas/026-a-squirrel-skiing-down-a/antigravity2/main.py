"""Squirrel skiing down a snowy rooftop — 60x18 ANSI terminal animation."""

from __future__ import annotations

import argparse
import math
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
HERO_TICK = 18
FPS = 12

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# ANSI 256-color foreground codes
SKY_STAR = "\x1b[38;5;229m"
MOON_COLOR = "\x1b[38;5;228m"
SNOW_WHITE = "\x1b[97m"
SNOW_SHADOW = "\x1b[38;5;153m"
ROOF_SHINGLE = "\x1b[38;5;130m"
ROOF_DARK = "\x1b[38;5;94m"
CHIMNEY_BRICK = "\x1b[38;5;167m"
SMOKE_COLOR = "\x1b[38;5;250m"
WALL_WOOD = "\x1b[38;5;137m"
WINDOW_FRAME = "\x1b[38;5;94m"
WINDOW_GLOW = "\x1b[38;5;220m"
PINE_GREEN = "\x1b[38;5;28m"
PINE_TRUNK = "\x1b[38;5;94m"
SQUIRREL_FUR = "\x1b[38;5;208m"
SQUIRREL_TAIL = "\x1b[38;5;166m"
SQUIRREL_EYE = "\x1b[97m"
SCARF_RED = "\x1b[91m"
SKI_BLUE = "\x1b[96m"
LIGHT_COLORS = (
    "\x1b[91m",  # red
    "\x1b[92m",  # green
    "\x1b[93m",  # yellow
    "\x1b[96m",  # cyan
)

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

# Deterministic star positions in the night sky (x, y, phase)
STARS = (
    (3, 1, 0),
    (11, 0, 2),
    (19, 2, 1),
    (27, 0, 3),
    (36, 1, 0),
    (44, 2, 2),
    (56, 1, 1),
)

# Deterministic snowflurry seeds (x0, y0, speed_x, speed_y, glyph)
SNOWFLAKES = (
    (2, 0, 1, 1, "*"),
    (8, 3, 0, 1, "."),
    (15, 1, 1, 1, "*"),
    (22, 4, 0, 1, "·"),
    (29, 2, 1, 1, "*"),
    (35, 0, 0, 1, "."),
    (41, 3, 1, 1, "·"),
    (47, 1, 0, 1, "*"),
    (53, 4, 1, 1, "."),
    (58, 2, 0, 1, "*"),
    (12, 5, 1, 1, "·"),
    (32, 6, 0, 1, "*"),
)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def roof_surface_y(x: int) -> int | None:
    """Return the y-row of the snowy roof surface for x in [2, 43], else None."""
    if 2 <= x <= 43:
        # Gentle slope from y=4 at x=2 down to y=13 at x=43
        return 4 + round((x - 2) * 9 / 41)
    return None


def squirrel_pose(tick: int) -> tuple[int, int, str]:
    """Compute (x, y, mode) for the skiing squirrel at a given tick.

    Returns top-left x, baseline ski y, and pose mode ('ski' or 'jump').
    """
    cycle = 56
    t = tick % cycle
    if t < 35:
        # Skiing down the roof from x=4 to x=38
        x = 4 + t
        y = roof_surface_y(min(x + 6, 43)) or 13
        return x, y, "ski"
    # Launching off the roof eave into a snowy landing
    air_t = t - 35  # 0..20
    x = 39 + air_t
    # Parabolic arc from y=13 peaking slightly and landing at y=15
    progress = air_t / 20.0
    arc = -2.4 * math.sin(math.pi * progress)
    y = round(13 + 2 * progress + arc)
    return x, min(y, HEIGHT - 2), "jump"


class Canvas:
    """Fixed-size 60x18 character + color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" " for _ in range(width)] for _ in range(height)]
        self.colors = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_text(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a string horizontally, skipping spaces if desired? No, writes all."""
        for idx, ch in enumerate(text):
            self.put(x + idx, y, ch, color)

    def render(self) -> list[str]:
        """Render the buffer to a list of ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                color = self.colors[y][x]
                ch = self.chars[y][x]
                if color != current_color:
                    if current_color:
                        parts.append(RESET)
                    if color:
                        parts.append(color)
                    current_color = color
                parts.append(ch)
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def _draw_sky_and_moon(canvas: Canvas, tick: int) -> None:
    """Draw twinkling stars and a crescent moon in the night sky."""
    for sx, sy, phase in STARS:
        twinkle = (tick + phase) % 6
        ch = "✦" if twinkle in (0, 1) else ("*" if twinkle in (2, 3) else "·")
        canvas.put(sx, sy, ch, SKY_STAR)

    # Crescent moon in upper right
    canvas.put_text(50, 1, " _.._", MOON_COLOR)
    canvas.put_text(50, 2, "(   '", MOON_COLOR)
    canvas.put_text(50, 3, " `''-", MOON_COLOR)


def _draw_chimney_and_smoke(canvas: Canvas, tick: int) -> None:
    """Draw a brick chimney on the upper roof with rising smoke puffs."""
    for cy in range(2, 5):
        canvas.put_text(8, cy, "▓▓▓", CHIMNEY_BRICK)
    canvas.put_text(8, 2, "▄▄▄", SNOW_WHITE)

    # Rising smoke curls
    for i in range(4):
        step = (tick // 2 + i) % 4
        sy = 1 - (step // 2)
        sx = 9 + step
        ch = "o" if step < 2 else "~"
        if 0 <= sy < HEIGHT:
            canvas.put(sx, sy, ch, SMOKE_COLOR)


def _draw_house_and_roof(canvas: Canvas, tick: int) -> None:
    """Draw the snow-covered sloped roof, cottage wall, glowing windows, and lights."""
    # Ground snowbank across bottom two rows
    for x in range(WIDTH):
        canvas.put(x, HEIGHT - 1, "█", SNOW_SHADOW)
        if x >= 42:
            # Smooth snowy landing drift on the right
            if 44 <= x <= 55:
                canvas.put(x, HEIGHT - 2, "█", SNOW_WHITE)
                if 46 <= x <= 51:
                    canvas.put(x, HEIGHT - 3, "▄", SNOW_WHITE)
            else:
                canvas.put(x, HEIGHT - 2, "▄", SNOW_WHITE)
        else:
            canvas.put(x, HEIGHT - 2, "▀", SNOW_WHITE)

    # House wall under the roof (x from 4 to 40)
    for x in range(4, 41):
        ry = roof_surface_y(x)
        if ry is None:
            continue
        for y in range(ry + 2, HEIGHT - 2):
            canvas.put(x, y, "▒", WALL_WOOD)

    # Warm glowing cottage windows (positioned cleanly below the roof eave)
    for wx, wy in ((8, 11), (20, 12)):
        canvas.put_text(wx, wy, "┌─┬─┐", WINDOW_FRAME)
        canvas.put(wx, wy + 1, "│", WINDOW_FRAME)
        canvas.put(wx + 1, wy + 1, "▓", WINDOW_GLOW)
        canvas.put(wx + 2, wy + 1, "│", WINDOW_FRAME)
        canvas.put(wx + 3, wy + 1, "▓", WINDOW_GLOW)
        canvas.put(wx + 4, wy + 1, "│", WINDOW_FRAME)
        canvas.put_text(wx, wy + 2, "└─┴─┘", WINDOW_FRAME)

    # Sloped roof: thick snow layer on top, warm shingles underneath
    for x in range(2, 44):
        ry = roof_surface_y(x)
        if ry is None:
            continue
        canvas.put(x, ry, "▄", SNOW_WHITE)
        canvas.put(x, ry + 1, "▓", ROOF_SHINGLE)
        if ry + 2 < HEIGHT - 2:
            canvas.put(x, ry + 2, "▀", ROOF_DARK)

    # Festive twinkling lights along the roof eave
    for idx, x in enumerate(range(5, 42, 4)):
        ry = roof_surface_y(x)
        if ry is not None and ry + 2 < HEIGHT - 2:
            color = LIGHT_COLORS[(idx + tick // 3) % len(LIGHT_COLORS)]
            canvas.put(x, ry + 2, "*", color)


def _draw_pine_tree(canvas: Canvas) -> None:
    """Draw a snow-dusted pine tree on the far right."""
    tx = 53
    canvas.put_text(tx + 2, 10, "^", SNOW_WHITE)
    canvas.put_text(tx + 1, 11, "/▲\\", PINE_GREEN)
    canvas.put_text(tx, 12, "/▲▲▲\\", PINE_GREEN)
    canvas.put_text(tx - 1, 13, "/▲▲▲▲▲\\", PINE_GREEN)
    canvas.put(tx + 2, 14, "║", PINE_TRUNK)
    canvas.put(tx + 2, 15, "║", PINE_TRUNK)


def _draw_squirrel(canvas: Canvas, tick: int) -> None:
    """Draw the skiing squirrel, its red scarf, skis, and snow spray."""
    sx, sy, mode = squirrel_pose(tick)

    # Base of skis sits cleanly just above the roof snow
    ski_y = sy - 1 if mode == "ski" else sy

    # Fluffy curled tail (3 rows high on left)
    tail_rows = (
        " ,@@ ",
        "(@@@)",
        " '@@ ",
    )
    for dy, row in enumerate(tail_rows):
        for dx, ch in enumerate(row):
            if ch != " ":
                canvas.put(sx + dx, ski_y - 3 + dy, ch, SQUIRREL_TAIL)

    # Body, head, pointy ear, eye, and nose
    canvas.put_text(sx + 6, ski_y - 3, "/\\_", SQUIRREL_FUR)
    canvas.put(sx + 5, ski_y - 2, "(", SQUIRREL_FUR)
    canvas.put(sx + 6, ski_y - 2, " ", SQUIRREL_FUR)
    canvas.put(sx + 7, ski_y - 2, "'", SQUIRREL_FUR)
    canvas.put(sx + 8, ski_y - 2, "o", SQUIRREL_EYE)
    canvas.put(sx + 9, ski_y - 2, ")", SQUIRREL_FUR)
    canvas.put(sx + 10, ski_y - 2, ">", SQUIRREL_FUR)

    # Trailing scarf fluttering in the breeze
    scarf_wave = "~" if tick % 4 < 2 else "-"
    canvas.put(sx + 5, ski_y - 1, scarf_wave, SCARF_RED)
    canvas.put(sx + 6, ski_y - 1, "(", SQUIRREL_FUR)
    canvas.put(sx + 7, ski_y - 1, " ", SQUIRREL_FUR)
    canvas.put(sx + 8, ski_y - 1, ")", SQUIRREL_FUR)
    canvas.put(sx + 9, ski_y - 1, scarf_wave, SCARF_RED)

    # Skis
    if mode == "ski":
        canvas.put_text(sx + 4, ski_y, "==\\===\\=", SKI_BLUE)
        # Snow spray kicked up behind skis in the air
        spray = ("*", ".", "'")
        for i in range(3):
            px = sx + 2 - i
            py = ski_y - 1 - (i % 2)
            canvas.put(px, py, spray[(tick + i) % len(spray)], SNOW_WHITE)
    else:
        # Mid-air angled skis
        canvas.put_text(sx + 4, ski_y, "//==//==", SKI_BLUE)


def _draw_snowfall(canvas: Canvas, tick: int) -> None:
    """Overlay gentle falling snowflakes in empty sky cells."""
    for x0, y0, sx, sy, glyph in SNOWFLAKES:
        fx = (x0 + tick * sx) % WIDTH
        fy = (y0 + tick * sy) % (HEIGHT - 3)
        if canvas.chars[fy][fx] == " ":
            canvas.put(fx, fy, glyph, SNOW_WHITE)


def render_frame(tick: int = HERO_TICK) -> list[str]:
    """Render one 60x18 ANSI-colored frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_moon(canvas, tick)
    _draw_chimney_and_smoke(canvas, tick)
    _draw_house_and_roof(canvas, tick)
    _draw_pine_tree(canvas)
    _draw_squirrel(canvas, tick)
    _draw_snowfall(canvas, tick)
    return canvas.render()


def run_once(stream=None) -> None:
    """Print a single finished frame in colour."""
    out = stream if stream is not None else sys.stdout
    frame = render_frame(HERO_TICK)
    out.write("\n".join(frame) + "\n")
    out.flush()


def run_animation(stream=None, max_frames: int | None = None) -> None:
    """Run the 60x18 terminal animation until Ctrl+C (or max_frames)."""
    out = stream if stream is not None else sys.stdout
    tick = 0
    out.write(HIDE_CURSOR + CLEAR_HOME)
    out.flush()
    try:
        while max_frames is None or tick < max_frames:
            frame = render_frame(tick)
            out.write(HOME + "\n".join(frame) + "\n")
            out.flush()
            tick += 1
            time.sleep(1.0 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A squirrel skiing down a snowy rooftop (60x18 ANSI animation)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0

    def _handle_sigint(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, _handle_sigint)
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
