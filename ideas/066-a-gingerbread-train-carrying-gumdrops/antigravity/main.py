"""A gingerbread train carrying gumdrops — terminal animation."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 18
FPS = 12

RESET = "\x1b[0m"

# 256-color ANSI foreground codes
C_SKY_STAR = "\x1b[38;5;229m"     # pale warm yellow
C_SNOW = "\x1b[38;5;255m"         # bright white
C_MOON = "\x1b[38;5;228m"         # soft moon yellow
C_PINE = "\x1b[38;5;28m"          # festive pine green
C_PINE_SNOW = "\x1b[38;5;159m"    # frosted pine tip
C_GINGER = "\x1b[38;5;172m"       # warm gingerbread brown
C_GINGER_DARK = "\x1b[38;5;130m"  # baked crust brown
C_ICING = "\x1b[38;5;231m"        # royal icing white
C_CANDY_RED = "\x1b[38;5;196m"    # peppermint red
C_CANDY_PINK = "\x1b[38;5;213m"   # sugar pink
C_GOLD = "\x1b[38;5;220m"         # headlight / brass bell
C_STEAM = "\x1b[38;5;252m"        # marshmallow steam
C_RAIL = "\x1b[38;5;248m"         # silver sugar rail
C_TIE = "\x1b[38;5;94m"           # chocolate sleeper tie
C_BANNER = "\x1b[38;5;223m"       # warm cookie text

GUMDROP_COLORS = [
    "\x1b[38;5;196m",  # cherry red
    "\x1b[38;5;46m",   # lime green
    "\x1b[38;5;226m",  # lemon yellow
    "\x1b[38;5;208m",  # tangerine orange
    "\x1b[38;5;201m",  # berry magenta
    "\x1b[38;5;51m",   # blue raspberry
    "\x1b[38;5;141m",  # grape purple
]


class Cell(NamedTuple):
    ch: str
    color: str = ""


class Canvas:
    """Fixed-size 60x18 character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell(" ") for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.grid[y][x] = Cell(ch, color)

    def put_text(self, x: int, y: int, text: str, color: str = "") -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            cur_color = ""
            for cell in row:
                if cell.color != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if cell.color:
                        parts.append(cell.color)
                    cur_color = cell.color
                parts.append(cell.ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _draw_sky_and_trees(canvas: Canvas, tick: int) -> None:
    """Draw crescent moon, twinkling stars, falling snow, and background pines."""
    # Crescent moon in top-right sky
    canvas.put_text(53, 1, "_..", C_MOON)
    canvas.put_text(52, 2, "( (", C_MOON)
    canvas.put_text(53, 3, "`''", C_MOON)

    # Twinkling stars
    stars = [
        (4, 1), (11, 2), (19, 1), (28, 2), (37, 1), (45, 2),
        (7, 4), (24, 3), (41, 4), (56, 4),
    ]
    for idx, (sx, sy) in enumerate(stars):
        phase = (tick + idx * 3) % 12
        ch = "*" if phase < 4 else ("+" if phase < 8 else "·")
        color = C_SKY_STAR if phase < 6 else C_SNOW
        canvas.put(sx, sy, ch, color)

    # Gently falling snowflakes
    flakes = [
        (2, 0, 1), (9, 3, 2), (15, 1, 1), (22, 5, 3), (31, 0, 2),
        (35, 4, 1), (43, 2, 2), (49, 0, 1), (58, 3, 2), (13, 6, 3),
        (27, 7, 1), (47, 6, 2),
    ]
    for idx, (fx0, fy0, speed) in enumerate(flakes):
        fy = (fy0 + (tick * speed) // 3) % 14
        sway = int(round(math.sin((tick + idx) * 0.35)))
        fx = (fx0 + sway) % WIDTH
        ch = "❄" if idx % 4 == 0 else ("*" if idx % 2 == 0 else "·")
        canvas.put(fx, fy, ch, C_SNOW)

    # Distant frosted pine trees (rows 10-14)
    tree_xs = [3, 17, 34, 48]
    for tx in tree_xs:
        canvas.put(tx + 2, 10, "^", C_PINE_SNOW)
        canvas.put_text(tx + 1, 11, "/^\\", C_PINE)
        canvas.put(tx + 2, 11, "^", C_PINE_SNOW)
        canvas.put_text(tx, 12, "/^^^\\", C_PINE)
        canvas.put_text(tx, 13, "/^^^\\", C_PINE)
        canvas.put(tx + 2, 14, "|", C_GINGER_DARK)


def _draw_track_and_snow(canvas: Canvas, tick: int) -> None:
    """Draw the sugar-rail track and snowy ground."""
    # Row 15: silver rails
    for x in range(WIDTH):
        canvas.put(x, 15, "═", C_RAIL)
    # Row 16: chocolate ties + snowdrifts
    for x in range(WIDTH):
        if x % 3 == 0:
            canvas.put(x, 16, "╬", C_TIE)
        else:
            canvas.put(x, 16, "▄", C_SNOW)
    # Row 17: snow bank with subtle candy sprinkles
    for x in range(WIDTH):
        if x % 11 == 4:
            canvas.put(x, 17, "●", GUMDROP_COLORS[(x // 11) % len(GUMDROP_COLORS)])
        elif x % 7 == 1:
            canvas.put(x, 17, "~", C_ICING)
        else:
            canvas.put(x, 17, "▀", C_SNOW)


def _draw_wheel(canvas: Canvas, x: int, y: int, tick: int) -> None:
    """Draw a spinning peppermint candy wheel."""
    frames = ["◉", "◎", "⊕", "⊗"]
    ch = frames[tick % len(frames)]
    color = C_CANDY_RED if (tick % 2 == 0) else C_ICING
    canvas.put(x, y, ch, color)


def _draw_gumdrop_car(
    canvas: Canvas, x: int, base_y: int, tick: int, color_offset: int
) -> None:
    """Draw a 13-char wide gingerbread gondola car piled with gumdrops."""
    # Car width = 13 (indices 0..12)
    # Pile of colorful gumdrops on top (rows base_y-4 and base_y-3)
    top_drops = [
        (3, "▲", 0), (4, "●", 1), (5, "▲", 2), (6, "●", 3),
        (7, "▲", 4), (8, "●", 5), (9, "▲", 6),
    ]
    mid_drops = [
        (2, "●", 6), (3, "▲", 2), (4, "●", 4), (5, "▲", 0),
        (6, "●", 5), (7, "▲", 1), (8, "●", 3), (9, "▲", 2), (10, "●", 4),
    ]
    for dx, ch, cidx in top_drops:
        jiggle = -1 if (tick + dx + color_offset) % 10 == 0 else 0
        color = GUMDROP_COLORS[(cidx + color_offset) % len(GUMDROP_COLORS)]
        canvas.put(x + dx, base_y - 4 + jiggle, ch, color)
    for dx, ch, cidx in mid_drops:
        color = GUMDROP_COLORS[(cidx + color_offset) % len(GUMDROP_COLORS)]
        canvas.put(x + dx, base_y - 3, ch, color)

    # Gingerbread car body with royal icing rim (rows base_y-2 and base_y-1)
    canvas.put(x, base_y - 2, "╔", C_GINGER_DARK)
    for dx in range(1, 12):
        canvas.put(x + dx, base_y - 2, "~" if dx % 2 == 1 else "═", C_ICING)
    canvas.put(x + 12, base_y - 2, "╗", C_GINGER_DARK)

    canvas.put(x, base_y - 1, "╚", C_GINGER_DARK)
    for dx in range(1, 12):
        ch = "▓" if dx % 3 != 0 else "●"
        col = C_GINGER if ch == "▓" else C_CANDY_PINK
        canvas.put(x + dx, base_y - 1, ch, col)
    canvas.put(x + 12, base_y - 1, "╝", C_GINGER_DARK)

    # Peppermint wheels on base_y (clear axle space so background doesn't poke through)
    for dx in range(2, 11):
        canvas.put(x + dx, base_y, " ")
    _draw_wheel(canvas, x + 2, base_y, tick)
    _draw_wheel(canvas, x + 10, base_y, tick)


def _draw_locomotive(canvas: Canvas, x: int, base_y: int, tick: int) -> None:
    """Draw an 18-char wide gingerbread steam locomotive."""
    # Smokestack puffing steam (above x+13, base_y-5)
    stack_x = x + 13
    for i in range(4):
        sx = stack_x - i * 2 - (tick % 2)
        sy = base_y - 6 - i
        puff = ["o", "O", "( )", "·"][i]
        if len(puff) == 1:
            canvas.put(sx, sy, puff, C_STEAM)
        else:
            canvas.put_text(sx, sy, puff, C_STEAM)

    # Cab roof & candy-cane smokestack (base_y - 5)
    canvas.put_text(x + 1, base_y - 5, "▄▄▄▄▄▄", C_ICING)
    canvas.put_text(stack_x - 1, base_y - 5, "▀█▀", C_CANDY_RED)

    # Cab & smokestack shaft (base_y - 4)
    canvas.put(x + 1, base_y - 4, "█", C_GINGER_DARK)
    canvas.put(x + 2, base_y - 4, "▓", C_GINGER)
    canvas.put(x + 3, base_y - 4, "▒", C_GOLD)
    canvas.put(x + 4, base_y - 4, "▓", C_GINGER)
    canvas.put(x + 5, base_y - 4, "█", C_GINGER_DARK)
    canvas.put(x + 12, base_y - 4, "▄", C_ICING)
    canvas.put(stack_x, base_y - 4, "║", C_CANDY_RED)
    canvas.put(x + 14, base_y - 4, "▄", C_ICING)

    # Boiler & cab middle (base_y - 3)
    canvas.put_text(x + 1, base_y - 3, "█▓▓▓█", C_GINGER)
    canvas.put_text(x + 6, base_y - 3, "╔═══════╗", C_ICING)

    # Boiler body with icing stripes (base_y - 2)
    canvas.put_text(x + 1, base_y - 2, "█▓~▓█", C_GINGER_DARK)
    canvas.put_text(x + 6, base_y - 2, "║▓▓~▓▓~▓║", C_GINGER)
    canvas.put(x + 15, base_y - 2, "◉", C_GOLD)  # Headlight!
    # Headlight beam
    beam = "»─·" if tick % 2 == 0 else "─»·"
    canvas.put_text(x + 16, base_y - 2, beam, C_GOLD)

    # Chassis & cowcatcher (base_y - 1)
    canvas.put_text(x, base_y - 1, "╚═══════════════╩═►", C_GINGER_DARK)
    canvas.put(x + 17, base_y - 1, "═", C_ICING)
    canvas.put(x + 18, base_y - 1, "►", C_CANDY_RED)

    # Peppermint wheels on base_y (clear axle space)
    for dx in range(2, 14):
        canvas.put(x + dx, base_y, " ")
    _draw_wheel(canvas, x + 2, base_y, tick)
    _draw_wheel(canvas, x + 5, base_y, tick)
    _draw_wheel(canvas, x + 9, base_y, tick)
    _draw_wheel(canvas, x + 13, base_y, tick)


def render_frame(tick: int, train_x: int | None = None) -> str:
    """Render a single 60x18 frame as an ANSI-colored string."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_trees(canvas, tick)
    _draw_track_and_snow(canvas, tick)

    # Title in top-left sky
    canvas.put_text(2, 0, "❄ Gingerbread Gumdrop Express ❄", C_BANNER)

    # Train layout: [Car 2 (13)] + [=] + [Car 1 (13)] + [=] + [Loco (18)] = 46 chars
    total_len = 46
    if train_x is None:
        # Smoothly chug from offscreen left (-total_len) to offscreen right (WIDTH)
        span = WIDTH + total_len + 4
        train_x = -total_len + (tick % span)

    base_y = 14
    _draw_gumdrop_car(canvas, train_x, base_y, tick, color_offset=0)
    canvas.put(train_x + 13, base_y - 1, "═", C_ICING)
    _draw_gumdrop_car(canvas, train_x + 14, base_y, tick, color_offset=3)
    canvas.put(train_x + 27, base_y - 1, "═", C_ICING)
    _draw_locomotive(canvas, train_x + 28, base_y, tick)

    return canvas.render()


def run_once() -> None:
    """Print one finished picture in colour (<= 60x18) and exit."""
    # Center the 46-char train nicely in the 60-column frame (x=6)
    frame = render_frame(tick=4, train_x=6)
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the endless terminal animation until Ctrl+C."""
    running = True

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _handle_sigint)

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    tick = 0
    try:
        while running:
            frame = render_frame(tick=tick)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(1.0 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A gingerbread train carrying gumdrops."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
