#!/usr/bin/env python3
"""Advent Calendar Door 23: A chimney with Santa's boots disappearing into it."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# ANSI foreground colours
C_DIM_BLUE = "\x1b[90m"
C_STAR_GOLD = "\x1b[93m"
C_MOON = "\x1b[1;93m"
C_SNOW_BRIGHT = "\x1b[1;97m"
C_SNOW_SOFT = "\x1b[37m"
C_ICE = "\x1b[96m"
C_ICE_DIM = "\x1b[36m"
C_BRICK = "\x1b[31m"
C_BRICK_BRIGHT = "\x1b[91m"
C_MORTAR = "\x1b[37m"
C_SOOT = "\x1b[90m"
C_SUIT_RED = "\x1b[1;91m"
C_FUR_WHITE = "\x1b[1;97m"
C_BOOT_DARK = "\x1b[90m"
C_BOOT_SHINE = "\x1b[37m"
C_BUCKLE_GOLD = "\x1b[1;93m"
C_ROOF_WOOD = "\x1b[33m"
C_DOOR_BADGE = "\x1b[36m"

CHIMNEY_LEFT = 22
CHIMNEY_RIGHT = 38  # exclusive -> 16 chars wide (dx 0..15)
CHIMNEY_TOP = 11
ROOF_START_Y = 12


class Canvas:
    """Fixed 60x18 character and ANSI-colour cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        for i, ch in enumerate(s):
            if ch != " ":
                self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            parts: list[str] = []
            active_color = ""
            for x in range(self.width):
                ch = row_chars[x]
                col = "" if ch == " " else row_colors[x]
                if col != active_color:
                    if active_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    active_color = col
                parts.append(ch)
            if active_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


STARS: list[tuple[int, int, str, int]] = [
    (3, 1, "✦", 0),
    (14, 2, "·", 1),
    (18, 0, "*", 2),
    (26, 1, "·", 3),
    (34, 0, "✦", 4),
    (43, 2, "*", 5),
    (49, 1, "·", 6),
    (55, 2, "✦", 7),
    (11, 5, "*", 8),
    (46, 5, "·", 9),
    (53, 6, "*", 10),
    (4, 7, "·", 11),
    (57, 4, "·", 12),
]

SNOWFLAKES: list[tuple[int, int, int, str]] = [
    (2, 0, 1, "*"),
    (9, 3, 2, "·"),
    (16, 1, 1, "❄"),
    (21, 4, 2, "·"),
    (29, 2, 1, "*"),
    (39, 0, 2, "·"),
    (44, 3, 1, "❄"),
    (51, 1, 2, "*"),
    (58, 5, 1, "·"),
    (7, 6, 2, "*"),
    (15, 7, 1, "·"),
    (41, 7, 2, "*"),
    (48, 8, 1, "·"),
    (54, 9, 2, "*"),
]


def draw_sky(canvas: Canvas, tick: int) -> None:
    """Draw crescent moon, twinkling stars, and subtle Door 23 badge."""
    moon_lines = [
        " ▄██▄",
        "███▀ ",
        "▀██▄ ",
    ]
    for dy, line in enumerate(moon_lines):
        canvas.text(5, 1 + dy, line, C_MOON)

    for sx, sy, ch, phase in STARS:
        twinkle = (tick + phase * 3) % 12
        if twinkle < 3:
            col = C_STAR_GOLD
        elif twinkle < 8:
            col = C_SNOW_SOFT
        else:
            col = C_DIM_BLUE
        canvas.put(sx, sy, ch, col)

    canvas.text(WIDTH - 8, 0, "Door 23", C_DOOR_BADGE)


def draw_roof(canvas: Canvas) -> None:
    """Draw a snow-draped sloped roof and snowy eaves behind/around the chimney."""
    for y in range(ROOF_START_Y, HEIGHT):
        offset = y - ROOF_START_Y
        left_edge = max(0, 14 - offset * 3)
        right_edge = min(WIDTH, 46 + offset * 3)

        for x in range(left_edge, right_edge):
            if y == ROOF_START_Y or x < left_edge + 3 or x >= right_edge - 3:
                canvas.put(x, y, "▓", C_SNOW_BRIGHT)
            elif y == ROOF_START_Y + 1:
                canvas.put(x, y, "░", C_ICE)
            elif y == HEIGHT - 1:
                ch = "▄" if (x % 4 == 0) else "█"
                canvas.put(x, y, ch, C_SNOW_BRIGHT)
            else:
                ch = "═" if (x + y) % 3 == 0 else "─"
                canvas.put(x, y, ch, C_ROOF_WOOD)

    # Small icicles hanging off the outer snow eaves
    for ix, iy, ch in [(10, ROOF_START_Y + 2, "▾"), (49, ROOF_START_Y + 2, "▾")]:
        canvas.put(ix, iy, ch, C_ICE)


def santa_pose(tick: int, once: bool = False) -> tuple[int, int, int, bool]:
    """Return (sink_rows, left_kick, right_kick, show_poof) for the animation frame."""
    if once:
        # Iconic mid-disappearing pose: boots & fur cuffs kicking as he slides in
        return (2, 0, 1, True)

    cycle = tick % 36
    if cycle < 8:
        # Perched high, kicking boots
        sink = 0
        left_kick = 1 if (cycle % 4 < 2) else 0
        right_kick = 0 if (cycle % 4 < 2) else 1
        poof = False
    elif cycle < 22:
        # Shimmying down into the chimney
        step = cycle - 8
        sink = min(6, step // 2)
        left_kick = 1 if (cycle % 3 == 0) else 0
        right_kick = 1 if (cycle % 3 == 1) else 0
        poof = step % 3 == 0
    elif cycle < 28:
        # Just the boot tips peeking, then gone!
        sink = 6 + (cycle - 22) // 2
        left_kick = 0
        right_kick = 0
        poof = cycle < 26
    else:
        # Gone inside, brief pause before next loop
        sink = 9
        left_kick = 0
        right_kick = 0
        poof = cycle < 31

    return (sink, left_kick, right_kick, poof)


def draw_santa_boots(
    canvas: Canvas,
    sink_rows: int,
    left_kick: int,
    right_kick: int,
) -> None:
    """Draw Santa's legs and boots above the chimney rim (occluded below CHIMNEY_TOP)."""
    base_y = 3 + sink_rows

    def draw_leg(x0: int, y0: int, is_left: bool) -> None:
        if is_left:
            rows = [
                ("▄▄▄▄▄", C_BOOT_SHINE),
                ("▀████", C_BOOT_DARK),
                (" ████", C_BOOT_DARK),
                ("░▓▓▓░", C_FUR_WHITE),
                (" ███ ", C_SUIT_RED),
                (" ███ ", C_SUIT_RED),
            ]
            buckle_dx, buckle_dy = 2, 2
        else:
            rows = [
                ("▄▄▄▄▄", C_BOOT_SHINE),
                ("████▀", C_BOOT_DARK),
                ("████ ", C_BOOT_DARK),
                ("░▓▓▓░", C_FUR_WHITE),
                (" ███ ", C_SUIT_RED),
                (" ███ ", C_SUIT_RED),
            ]
            buckle_dx, buckle_dy = 2, 2

        for dy, (txt, col) in enumerate(rows):
            ry = y0 + dy
            # Clip at CHIMNEY_TOP so boots disappear *into* the chimney
            if ry >= CHIMNEY_TOP:
                continue
            canvas.text(x0, ry, txt, col)

        by = y0 + buckle_dy
        if by < CHIMNEY_TOP:
            canvas.put(x0 + buckle_dx, by, "▄", C_BUCKLE_GOLD)

    draw_leg(24, base_y - left_kick, is_left=True)
    draw_leg(31, base_y - right_kick, is_left=False)


def draw_chimney(canvas: Canvas) -> None:
    """Draw the snow-rimmed brick chimney in the foreground."""
    # Back rim / side caps on row CHIMNEY_TOP - 1 so Santa's legs sit inside the flue
    canvas.put(CHIMNEY_LEFT - 1, CHIMNEY_TOP - 1, "▄", C_SNOW_BRIGHT)
    canvas.put(CHIMNEY_LEFT, CHIMNEY_TOP - 1, "▓", C_SNOW_BRIGHT)
    canvas.put(CHIMNEY_RIGHT - 1, CHIMNEY_TOP - 1, "▓", C_SNOW_BRIGHT)
    canvas.put(CHIMNEY_RIGHT, CHIMNEY_TOP - 1, "▄", C_SNOW_BRIGHT)

    # Snow-capped front lip on row CHIMNEY_TOP
    rim_left = CHIMNEY_LEFT - 1
    rim_right = CHIMNEY_RIGHT + 1
    for x in range(rim_left, rim_right):
        if x in (rim_left, rim_right - 1):
            canvas.put(x, CHIMNEY_TOP, "▀", C_SNOW_BRIGHT)
        elif x % 4 == 0:
            canvas.put(x, CHIMNEY_TOP, "▓", C_ICE)
        else:
            canvas.put(x, CHIMNEY_TOP, "▓", C_SNOW_BRIGHT)

    # Brick body below rim with clean staggered mortar
    for y in range(CHIMNEY_TOP + 1, HEIGHT):
        mortar_cols = (0, 5, 10, 15) if (y % 2 == 0) else (0, 3, 8, 13, 15)
        for dx in range(CHIMNEY_RIGHT - CHIMNEY_LEFT):
            x = CHIMNEY_LEFT + dx
            if dx in mortar_cols:
                canvas.put(x, y, "│", C_MORTAR)
            else:
                col = C_BRICK_BRIGHT if (dx + y) % 5 == 0 else C_BRICK
                canvas.put(x, y, "▓", col)


def draw_poof_and_snow(canvas: Canvas, tick: int, show_poof: bool) -> None:
    """Draw falling snowflakes and little soot/snow puffs around the chimney rim."""
    for fx, fy0, speed, ch in SNOWFLAKES:
        sy = (fy0 + (tick * speed) // 2) % (HEIGHT - 1)
        sway = int(round(math.sin((tick + fx) * 0.35)))
        sx = (fx + sway) % WIDTH
        # Don't overwrite the chimney interior/bricks or crowd Santa's boots
        if CHIMNEY_LEFT - 1 <= sx <= CHIMNEY_RIGHT and sy >= 2:
            continue
        if canvas.chars[sy][sx] == " ":
            canvas.put(sx, sy, ch, C_SNOW_BRIGHT if ch == "❄" else C_SNOW_SOFT)

    if show_poof:
        puffs = [
            (CHIMNEY_LEFT - 3, CHIMNEY_TOP - 1, "*", C_SNOW_BRIGHT),
            (CHIMNEY_LEFT - 4, CHIMNEY_TOP, "·", C_SOOT),
            (CHIMNEY_RIGHT + 2, CHIMNEY_TOP - 1, "*", C_SNOW_BRIGHT),
            (CHIMNEY_RIGHT + 3, CHIMNEY_TOP, "·", C_SOOT),
        ]
        if tick % 2 == 0:
            puffs.append((CHIMNEY_LEFT - 2, CHIMNEY_TOP - 2, "°", C_SNOW_SOFT))
            puffs.append((CHIMNEY_RIGHT + 1, CHIMNEY_TOP - 2, "°", C_SNOW_SOFT))
        for px, py, ch, col in puffs:
            if 0 <= px < WIDTH and 0 <= py < HEIGHT and canvas.chars[py][px] == " ":
                canvas.put(px, py, ch, col)


def render_frame(tick: int = 0, once: bool = False) -> str:
    """Build and render one complete 60x18 frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky(canvas, tick)
    draw_roof(canvas)
    sink, left_kick, right_kick, show_poof = santa_pose(tick, once=once)
    draw_santa_boots(canvas, sink, left_kick, right_kick)
    draw_chimney(canvas)
    draw_poof_and_snow(canvas, tick, show_poof)
    return canvas.render()


def run_animation(fps: float = 6.0) -> None:
    """Run the endless terminal animation until Ctrl+C / SIGTERM."""
    running = True

    def handle_stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_stop)
    signal.signal(signal.SIGTERM, handle_stop)

    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    tick = 0
    delay = 1.0 / fps
    try:
        while running:
            frame = render_frame(tick=tick, once=False)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Advent Calendar Door 23: Santa's boots disappearing into a chimney."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 colour picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(render_frame(tick=4, once=True))
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
