#!/usr/bin/env python3
"""A cable car climbing a mountain at dusk in a 60x18 terminal."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import List, Tuple

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
HOME = "\x1b[H"
CLEAR = "\x1b[2J\x1b[H"


def fg(color: int) -> str:
    return f"\x1b[38;5;{color}m"


def bg(color: int) -> str:
    return f"\x1b[48;5;{color}m"


# Sky background gradient from top (row 0) to bottom (row 17)
SKY_BG = [
    17,   # 0: deep midnight blue
    17,   # 1: deep midnight blue
    18,   # 2: twilight indigo
    54,   # 3: dusk violet
    53,   # 4: deep plum
    90,   # 5: dusk magenta-purple
    126,  # 6: rose dusk
    132,  # 7: dusty rose
    167,  # 8: warm coral
    173,  # 9: sunset terracotta
    209,  # 10: warm amber-peach
    215,  # 11: golden horizon
    173,  # 12: below horizon
    95,   # 13: valley shadow
    59,   # 14: deep valley
    236,  # 15: dark slate
    235,  # 16: night ground
    234,  # 17: night ground
]

# Stars: (x, y, phase_offset, symbol)
STARS: List[Tuple[int, int, float, str]] = [
    (4, 0, 0.0, "✦"),
    (12, 1, 1.3, "·"),
    (19, 0, 2.5, "*"),
    (27, 1, 0.8, "·"),
    (34, 0, 3.1, "✦"),
    (41, 2, 1.9, "·"),
    (48, 0, 4.2, "*"),
    (55, 1, 2.1, "·"),
    (8, 2, 3.7, "·"),
    (23, 2, 0.4, "·"),
    (37, 3, 2.9, "·"),
]

# Distant mountain ridge height (y-coordinate of ridge top for each x)
def distant_ridge_y(x: int) -> int:
    # Twin peaks in the distance with a saddle around x=26 for the setting sun
    p1 = 3.8 * math.exp(-((x - 14) / 7.5) ** 2)
    p2 = 3.4 * math.exp(-((x - 38) / 8.5) ** 2)
    p3 = 1.8 * math.exp(-((x - 3) / 5.0) ** 2)
    val = 12.2 - (p1 + p2 + p3)
    return max(7, min(14, round(val)))


# Foreground mountain slope (rises from valley on left to summit on right)
def foreground_slope_y(x: int) -> int:
    if x < 6:
        return 15
    if x >= 50:
        return 7
    t = (x - 6) / 44.0
    ridge = 15.0 - 8.0 * (t ** 1.08)
    return max(7, min(15, round(ridge)))


# Cable path: valley (x=6, y=12.5) -> pylon (x=27, y=7.6) -> summit (x=50, y=4.6)
def cable_y(x: float) -> float:
    if x <= 27.0:
        t = (x - 6.0) / 21.0
        linear = 12.5 + t * (7.6 - 12.5)
        sag = 0.35 * math.sin(math.pi * max(0.0, min(1.0, t)))
        return linear + sag
    t = (x - 27.0) / 23.0
    linear = 7.6 + t * (4.6 - 7.6)
    sag = 0.35 * math.sin(math.pi * max(0.0, min(1.0, t)))
    return linear + sag


class Canvas:
    """60x18 character + color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: List[List[str]] = [[" "] * width for _ in range(height)]
        self.fgs: List[List[int]] = [[255] * width for _ in range(height)]
        self.bgs: List[List[int]] = [[SKY_BG[y]] * width for y in range(height)]

    def put(self, x: int, y: int, ch: str, fg_color: int, bg_color: int | None = None) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            self.fgs[y][x] = fg_color
            if bg_color is not None:
                self.bgs[y][x] = bg_color

    def render(self) -> str:
        lines: List[str] = []
        for y in range(self.height):
            parts: List[str] = []
            cur_fg = -1
            cur_bg = -1
            for x in range(self.width):
                f = self.fgs[y][x]
                b = self.bgs[y][x]
                if f != cur_fg or b != cur_bg:
                    parts.append(f"{fg(f)}{bg(b)}")
                    cur_fg = f
                    cur_bg = b
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def draw_sky_and_sun(canvas: Canvas, frame: int) -> None:
    # Crescent moon in upper left
    canvas.put(9, 1, "☽", 229)

    # Twinkling stars
    for sx, sy, phase, sym in STARS:
        twinkle = math.sin(frame * 0.25 + phase)
        if twinkle > -0.35:
            color = 231 if twinkle > 0.45 else 250
            canvas.put(sx, sy, sym, color)

    # Drifting wispy clouds high in the dusk sky
    cloud_x = (14 + frame // 5) % (WIDTH + 12) - 6
    for i, ch in enumerate("░▒▓▓▒░"):
        cx = cloud_x + i
        if 0 <= cx < WIDTH:
            canvas.put(cx, 3, ch, 175)

    cloud2_x = (36 + frame // 7) % (WIDTH + 10) - 5
    for i, ch in enumerate("░▒▓▒░"):
        cx = cloud2_x + i
        if 0 <= cx < WIDTH:
            canvas.put(cx, 2, ch, 139)

    # Setting sun glow nestled in the distant mountain saddle (x=24..28, y=9..11)
    sun_glow = [
        (25, 9, "▄", 221),
        (26, 9, "█", 227),
        (27, 9, "▄", 221),
        (24, 10, "░", 215),
        (25, 10, "█", 220),
        (26, 10, "█", 228),
        (27, 10, "█", 220),
        (28, 10, "░", 215),
        (25, 11, "▀", 214),
        (26, 11, "█", 220),
        (27, 11, "▀", 214),
    ]
    for x, y, ch, col in sun_glow:
        canvas.put(x, y, ch, col)


def draw_mountains(canvas: Canvas) -> None:
    # Distant silhouette mountains
    for x in range(WIDTH):
        ry = distant_ridge_y(x)
        for y in range(ry, HEIGHT):
            if y == ry:
                # Warm rim light along the distant ridge
                canvas.put(x, y, "▄", 96, SKY_BG[y])
            elif y < 12:
                canvas.put(x, y, " ", 60, 60)
            else:
                canvas.put(x, y, " ", 59, 59)

    # Foreground mountain slope
    for x in range(WIDTH):
        fy = foreground_slope_y(x)
        for y in range(fy, HEIGHT):
            if y == fy:
                # Alpenglow snow cap near summit, dark pine ridge lower down
                if x >= 40:
                    canvas.put(x, y, "▄", 224, canvas.bgs[y][x])
                else:
                    canvas.put(x, y, "▄", 23, canvas.bgs[y][x])
            elif y == fy + 1 and x >= 42:
                canvas.put(x, y, "▓", 182, 237)
            else:
                # Deep pine/rocky slope
                if (x + y) % 9 == 0 and y > fy + 1:
                    canvas.put(x, y, "·", 239, 236)
                else:
                    canvas.put(x, y, " ", 236, 236)

    # Pine trees on the foreground slope
    tree_xs = [8, 11, 15, 19, 23, 31, 35, 39]
    for tx in tree_xs:
        ty = foreground_slope_y(tx)
        canvas.put(tx, ty - 1, "▲", 22)
        if tx % 2 == 0:
            canvas.put(tx, ty, "▲", 28, 236)


def draw_stations_and_pylon(canvas: Canvas, frame: int) -> None:
    # Valley station (bottom left: x=1..6, y=13..16)
    station = [
        " ▄██▄ ",
        "██████",
        "█▪██▪█",
        "██████",
    ]
    for dy, row in enumerate(station):
        for dx, ch in enumerate(row):
            x = 1 + dx
            y = 13 + dy
            if ch == " ":
                continue
            if ch == "▪":
                canvas.put(x, y, "▪", 221, 94)
            elif dy == 0:
                canvas.put(x, y, ch, 130)
            else:
                canvas.put(x, y, ch, 94, 94)

    # Mid-slope support pylon at x=27
    pylon_top = 8
    pylon_bot = foreground_slope_y(27)
    canvas.put(26, pylon_top, "─", 248)
    canvas.put(27, pylon_top, "┬", 250)
    canvas.put(28, pylon_top, "─", 248)
    for y in range(pylon_top + 1, pylon_bot + 1):
        canvas.put(27, y, "║", 245, 236 if y >= pylon_bot else None)
    # Small red aviation beacon on pylon
    beacon_col = 196 if (frame // 4) % 2 == 0 else 88
    canvas.put(27, pylon_top - 1, "•", beacon_col)

    # Summit station (top right: x=50..56, y=4..6, sitting on summit y=7)
    summit = [
        " ▄███▄ ",
        "███████",
        "█▪███▪█",
    ]
    for dy, row in enumerate(summit):
        for dx, ch in enumerate(row):
            x = 50 + dx
            y = 4 + dy
            if ch == " ":
                continue
            if ch == "▪":
                canvas.put(x, y, "▪", 220, 95)
            elif dy == 0:
                canvas.put(x, y, ch, 167)
            else:
                canvas.put(x, y, ch, 95, 95)


def draw_cable(canvas: Canvas) -> None:
    for x in range(6, 50):
        cy = cable_y(float(x))
        iy = int(round(cy))
        ch = "─"
        if x > 6:
            prev_iy = int(round(cable_y(float(x - 1))))
            if iy < prev_iy:
                ch = "╱"
            elif iy > prev_iy:
                ch = "╲"
        canvas.put(x, iy, ch, 250)


def draw_cable_car(canvas: Canvas, car_x: float) -> None:
    cx = int(round(car_x))
    cy = int(round(cable_y(car_x)))

    # Carriage wheel on the cable
    canvas.put(cx - 1, cy, "═", 252)
    canvas.put(cx, cy, "╦", 255)
    canvas.put(cx + 1, cy, "═", 252)

    # Hanger arm
    canvas.put(cx, cy + 1, "│", 250)

    # Cabin (5 wide, 3 tall) centered on cx, below hanger
    top_y = cy + 2
    cabin = [
        ("┌─┴─┐", 203, 52),
        ("│▪ ▪│", 203, 52),
        ("└───┘", 160, 52),
    ]
    for dy, (row, fg_col, bg_col) in enumerate(cabin):
        y = top_y + dy
        for dx, ch in enumerate(row):
            x = cx - 2 + dx
            if ch == "▪":
                canvas.put(x, y, "▪", 228, bg_col)
            else:
                canvas.put(x, y, ch, fg_col, bg_col)


def draw_hud(canvas: Canvas, progress: float) -> None:
    elev = int(1240 + progress * 980)
    label = f" Alpine Dusk Tramway · {elev:,}m "
    start_x = 1
    y = HEIGHT - 1
    for i, ch in enumerate(label):
        if start_x + i < WIDTH:
            canvas.put(start_x + i, y, ch, 252, 234)


def build_frame(frame: int, total_climb_frames: int = 90) -> str:
    canvas = Canvas()
    # Smooth ease-in-out climb from x=9 to x=48, with brief pause at top
    cycle = frame % (total_climb_frames + 20)
    if cycle <= total_climb_frames:
        t = cycle / total_climb_frames
        # Smoothstep easing
        progress = t * t * (3.0 - 2.0 * t)
    else:
        progress = 1.0

    car_x = 9.0 + progress * (48.0 - 9.0)

    draw_sky_and_sun(canvas, frame)
    draw_mountains(canvas)
    draw_stations_and_pylon(canvas, frame)
    draw_cable(canvas)
    draw_cable_car(canvas, car_x)
    draw_hud(canvas, progress)
    return canvas.render()


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A cable car climbing a mountain at dusk."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        # Render a scenic mid-climb frame above the pylon
        sys.stdout.write(build_frame(frame=62) + "\n")
        sys.stdout.flush()
        return 0

    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    sys.stdout.write(HIDE_CURSOR + CLEAR)
    sys.stdout.flush()
    frame = 0
    try:
        while running:
            sys.stdout.write(HOME + build_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
