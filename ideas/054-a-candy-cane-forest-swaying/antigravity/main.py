#!/usr/bin/env python3
"""A candy cane forest swaying in the wind (60x18 ANSI terminal animation)."""

from __future__ import annotations

import argparse
import math
import sys
import time

WIDTH = 60
HEIGHT = 18
FPS = 15

# ANSI 256-color palette
RESET = "\x1b[0m"
BG_SKY = 17       # Deep midnight blue
BG_SKY_LOW = 18   # Slightly lighter horizon blue
BG_SNOW = 255     # Crisp snow white
BG_SNOW_SHADE = 153  # Icy blue snow shadow

FG_STAR_BRIGHT = 229
FG_STAR_DIM = 146
FG_MOON = 228
FG_SNOW = 255
FG_ICE = 159
FG_WIND = 117

# Candy cane palettes: (red_fg, white_fg)
PALETTE_FRONT = (196, 255)   # Bright peppermint red & crisp white
PALETTE_MID = (160, 253)     # Classic red & soft white
PALETTE_BACK = (124, 249)    # Muted distant red & light gray


class Canvas:
    """A 60x18 character + 256-color cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" " for _ in range(width)] for _ in range(height)]
        self.fg = [[FG_SNOW for _ in range(width)] for _ in range(height)]
        self.bg = [[BG_SKY for _ in range(width)] for _ in range(height)]

    def set_cell(
        self,
        x: int,
        y: int,
        ch: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        """Set a cell if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            if fg is not None:
                self.fg[y][x] = fg
            if bg is not None:
                self.bg[y][x] = bg

    def render(self) -> str:
        """Render the canvas to an ANSI-colored string of exact dimensions."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            prev_fg: int | None = None
            prev_bg: int | None = None
            for x in range(self.width):
                fg = self.fg[y][x]
                bg = self.bg[y][x]
                if fg != prev_fg or bg != prev_bg:
                    parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                    prev_fg = fg
                    prev_bg = bg
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def wind_at(t: float, x: float) -> float:
    """Compute horizontal wind sway strength at time t and position x."""
    gust = (
        1.15 * math.sin(t * 1.25 - x * 0.06)
        + 0.55 * math.sin(t * 2.4 - x * 0.11 + 0.8)
        + 0.35 * math.cos(t * 0.55 + 0.3)
    )
    # Prevailing breeze blows gently to the right, with gusts
    return 0.75 + gust


def snow_height_at(x: int) -> int:
    """Return the top row index of the snowy ground at column x."""
    hill = 0.9 * math.sin(x * 0.13 + 0.5) + 0.5 * math.cos(x * 0.27)
    return 15 if hill < 0.35 else 14


def draw_sky(canvas: Canvas, t: float) -> None:
    """Draw the night sky gradient, twinkling stars, and crescent moon."""
    for y in range(canvas.height):
        bg = BG_SKY if y < 10 else BG_SKY_LOW
        for x in range(canvas.width):
            canvas.set_cell(x, y, " ", FG_SNOW, bg)

    # Crescent moon in upper right
    moon_cells = [
        (51, 1, "▄"), (52, 1, "█"), (53, 1, "▀"),
        (50, 2, "█"), (51, 2, "█"),
        (51, 3, "▀"), (52, 3, "█"), (53, 3, "▄"),
    ]
    for mx, my, mch in moon_cells:
        canvas.set_cell(mx, my, mch, FG_MOON)

    # Twinkling stars
    stars = [
        (4, 1, 0.0), (11, 2, 1.3), (18, 0, 2.5), (26, 2, 0.7),
        (34, 1, 3.1), (42, 0, 1.9), (47, 3, 2.2), (57, 2, 0.4),
        (8, 4, 2.9), (22, 4, 1.1), (38, 3, 0.2), (56, 5, 1.7),
    ]
    for sx, sy, phase in stars:
        twinkle = math.sin(t * 2.2 + phase)
        if twinkle > 0.45:
            ch, fg = "✦", FG_STAR_BRIGHT
        elif twinkle > -0.3:
            ch, fg = "·", FG_STAR_BRIGHT
        else:
            ch, fg = "·", FG_STAR_DIM
        canvas.set_cell(sx, sy, ch, fg)


def draw_thin_cane(
    canvas: Canvas,
    base_x: int,
    base_y: int,
    height: int,
    sway: float,
    palette: tuple[int, int],
    facing: int = 1,
    stripe_offset: int = 0,
) -> None:
    """Draw a slender swaying candy cane (background / midground)."""
    red_fg, white_fg = palette
    prev_x = float(base_x)
    top_x = base_x
    top_y = base_y - height + 1

    for i in range(height):
        u = i / max(1, height - 1)
        cur_x = base_x + sway * (u ** 1.65)
        ix = round(cur_x)
        iy = base_y - i
        dx = cur_x - prev_x
        prev_x = cur_x

        if i == height - 1:
            top_x = ix
            top_y = iy
            break

        if dx > 0.28:
            ch = "╱"
        elif dx < -0.28:
            ch = "╲"
        else:
            ch = "│"

        fg = red_fg if (i + stripe_offset) % 2 == 0 else white_fg
        canvas.set_cell(ix, iy, ch, fg)

    # Curved hook at the top
    if facing >= 0:
        hook = [
            (top_x, top_y, "╭", 0),
            (top_x + 1, top_y, "─", 1),
            (top_x + 2, top_y, "╮", 2),
            (top_x + 2, top_y + 1, "╷", 3),
        ]
    else:
        hook = [
            (top_x, top_y, "╮", 0),
            (top_x - 1, top_y, "─", 1),
            (top_x - 2, top_y, "╭", 2),
            (top_x - 2, top_y + 1, "╷", 3),
        ]

    for hx, hy, hch, step in hook:
        fg = red_fg if (height + step + stripe_offset) % 2 == 0 else white_fg
        canvas.set_cell(hx, hy, hch, fg)


def draw_thick_cane(
    canvas: Canvas,
    base_x: int,
    base_y: int,
    height: int,
    sway: float,
    palette: tuple[int, int],
    facing: int = 1,
    stripe_offset: int = 0,
) -> None:
    """Draw a bold 2-column swaying candy cane (foreground)."""
    red_fg, white_fg = palette
    top_x = base_x
    top_y = base_y - height + 1

    for i in range(height - 1):
        u = i / max(1, height - 1)
        ix = round(base_x + sway * (u ** 1.65))
        iy = base_y - i
        fg_left = red_fg if (i + stripe_offset) % 2 == 0 else white_fg
        fg_right = white_fg if (i + stripe_offset) % 2 == 0 else red_fg
        # Diagonal peppermint stripe illusion across the 2-column stalk
        canvas.set_cell(ix, iy, "█", fg_left)
        canvas.set_cell(ix + 1, iy, "█", fg_right)
        top_x = ix
        top_y = iy - 1

    # Rounded hook at top
    if facing >= 0:
        hook_cells = [
            (top_x, top_y + 1, "█", 0),
            (top_x + 1, top_y + 1, "█", 1),
            (top_x + 1, top_y, "▄", 1),
            (top_x + 2, top_y, "█", 2),
            (top_x + 3, top_y, "█", 3),
            (top_x + 4, top_y, "▄", 4),
            (top_x + 4, top_y + 1, "█", 5),
            (top_x + 5, top_y + 1, "█", 5),
            (top_x + 4, top_y + 2, "▀", 6),
        ]
    else:
        hook_cells = [
            (top_x, top_y + 1, "█", 0),
            (top_x + 1, top_y + 1, "█", 1),
            (top_x, top_y, "▄", 1),
            (top_x - 1, top_y, "█", 2),
            (top_x - 2, top_y, "█", 3),
            (top_x - 3, top_y, "▄", 4),
            (top_x - 3, top_y + 1, "█", 5),
            (top_x - 4, top_y + 1, "█", 5),
            (top_x - 3, top_y + 2, "▀", 6),
        ]

    for hx, hy, hch, step in hook_cells:
        fg = red_fg if (height + step + stripe_offset) % 2 == 0 else white_fg
        canvas.set_cell(hx, hy, hch, fg)


def draw_snow_ground(canvas: Canvas) -> None:
    """Draw rolling snowdrifts at the bottom of the forest."""
    for x in range(canvas.width):
        top = snow_height_at(x)
        # Soft snow crest transitioning from sky to snow
        canvas.set_cell(x, top, "▄", FG_SNOW)
        for y in range(top + 1, canvas.height):
            shimmer = (x + y * 5) % 11 == 0 and y >= 16
            ch = "·" if shimmer else " "
            canvas.set_cell(x, y, ch, BG_SNOW_SHADE, BG_SNOW)


def draw_wind_and_snow(canvas: Canvas, t: float) -> None:
    """Draw drifting snowflakes and wind gusts blowing across the forest."""
    # Wind wisps
    wisps = [
        (3, 5, 0.0, "~~"),
        (17, 7, 1.4, "~─~"),
        (33, 4, 2.7, "~~"),
        (45, 9, 0.9, "─~~"),
        (10, 11, 2.1, "~~"),
        (28, 12, 3.4, "~─"),
    ]
    for wx0, wy, phase, text in wisps:
        speed = 7.5
        wx = int((wx0 + t * speed) % (canvas.width + 8)) - 4
        vis = math.sin(t * 1.8 + phase)
        if vis > -0.25:
            for j, ch in enumerate(text):
                x = wx + j
                if 0 <= x < canvas.width and wy < snow_height_at(x):
                    # Only draw wind in empty sky cells so canes stay crisp
                    if canvas.chars[wy][x] == " ":
                        canvas.set_cell(x, wy, ch, FG_WIND)

    # Falling & blowing snowflakes
    flakes = [
        (2, 1, 1.0, "*"), (9, 3, 1.3, "·"), (15, 0, 0.8, "+"),
        (21, 5, 1.5, "*"), (27, 2, 1.1, "·"), (31, 6, 1.4, "·"),
        (37, 1, 0.9, "*"), (43, 4, 1.2, "·"), (49, 0, 1.6, "+"),
        (55, 3, 1.0, "*"), (6, 8, 1.2, "·"), (14, 10, 0.9, "*"),
        (24, 9, 1.4, "·"), (39, 8, 1.1, "*"), (52, 7, 1.3, "·"),
        (19, 12, 1.0, "·"), (46, 11, 1.5, "*"), (58, 10, 0.8, "·"),
    ]
    for fx0, fy0, spd, ch in flakes:
        fy = int((fy0 + t * spd * 2.2) % 15)
        fx = int((fx0 + t * spd * 5.2 + math.sin(t + fy0) * 1.2) % canvas.width)
        if fy < snow_height_at(fx) and canvas.chars[fy][fx] == " ":
            fg = FG_SNOW if ch == "*" else FG_ICE
            canvas.set_cell(fx, fy, ch, fg)


def render_frame(t: float) -> str:
    """Compose and render a single 60x18 frame at animation time t."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky(canvas, t)
    draw_snow_ground(canvas)

    # Back-to-front candy canes: (base_x, height, layer, facing, stripe_offset)
    back_canes = [
        (2, 5, 1, 0),
        (17, 6, -1, 1),
        (24, 5, 1, 0),
        (34, 6, 1, 1),
        (41, 5, -1, 0),
        (50, 6, 1, 1),
    ]
    mid_canes = [
        (6, 8, 1, 1),
        (21, 9, 1, 0),
        (38, 9, -1, 1),
        (54, 8, -1, 0),
    ]
    front_canes = [
        (11, 11, 1, 0),
        (28, 12, 1, 1),
        (45, 11, -1, 0),
    ]

    for base_x, height, facing, offset in back_canes:
        base_y = snow_height_at(base_x)
        w = wind_at(t, float(base_x))
        draw_thin_cane(
            canvas, base_x, base_y, height, w * 1.15, PALETTE_BACK, facing, offset
        )

    for base_x, height, facing, offset in mid_canes:
        base_y = min(HEIGHT - 2, snow_height_at(base_x) + 1)
        w = wind_at(t, float(base_x))
        draw_thin_cane(
            canvas, base_x, base_y, height, w * 1.6, PALETTE_MID, facing, offset
        )

    # Snowflakes and wind gusts drift behind the foreground canes
    draw_wind_and_snow(canvas, t)

    for base_x, height, facing, offset in front_canes:
        base_y = HEIGHT - 2
        w = wind_at(t, float(base_x))
        draw_thick_cane(
            canvas, base_x, base_y, height, w * 2.0, PALETTE_FRONT, facing, offset
        )

    return canvas.render()


def run_once(t: float = 0.6) -> None:
    """Print one finished 60x18 picture in colour and exit."""
    print(render_frame(t))


def run_animation() -> None:
    """Run the continuous candy cane forest animation until Ctrl+C."""
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    start = time.monotonic()
    frame_delay = 1.0 / FPS
    try:
        while True:
            t = time.monotonic() - start
            frame = render_frame(t)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="A candy cane forest swaying in the wind."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print a single frame and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
