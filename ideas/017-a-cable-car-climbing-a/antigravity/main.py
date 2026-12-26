#!/usr/bin/env python3
"""A cable car climbing a mountain at dusk — 60x18 ANSI terminal animation."""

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
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
HOME = "\x1b[H"

# 256-color palette for dusk sky, mountains, and warm lights
SKY_BG_ROWS = [
    17,   # 0: deep midnight blue
    17,   # 1
    18,   # 2: dark twilight blue
    53,   # 3: deep plum
    54,   # 4: dusk violet
    89,   # 5: muted magenta
    95,   # 6: dusty rose
    131,  # 7: warm terracotta
    166,  # 8: sunset amber
    172,  # 9: golden dusk
    137,  # 10: warm horizon haze
    95,   # 11: lower valley haze
    59,   # 12: deep slate
    236,  # 13: dark valley shadow
    235,  # 14
    234,  # 15
    233,  # 16
    233,  # 17
]

CABLE_START: Tuple[int, float] = (5, 14.0)
CABLE_END: Tuple[int, float] = (50, 4.0)

# Deterministic star positions: (x, y, phase)
STARS: List[Tuple[int, int, float]] = [
    (3, 1, 0.0),
    (11, 0, 1.2),
    (19, 2, 2.4),
    (27, 1, 0.7),
    (35, 0, 3.1),
    (42, 2, 1.8),
    (54, 1, 2.9),
    (7, 3, 4.0),
    (23, 3, 0.5),
    (31, 2, 2.1),
    (48, 0, 1.5),
]


def cable_y_at(x: float) -> float:
    """Return the vertical cable position (in row units) for column x."""
    x0, y0 = CABLE_START
    x1, y1 = CABLE_END
    t = (x - x0) / (x1 - x0)
    # Slight catenary sag in the middle for realism
    sag = 0.45 * math.sin(math.pi * max(0.0, min(1.0, t)))
    return y0 + (y1 - y0) * t + sag


def _fg_bg(fg: int | None, bg: int | None) -> str:
    parts = []
    if fg is not None:
        parts.append(f"38;5;{fg}")
    if bg is not None:
        parts.append(f"48;5;{bg}")
    return f"\x1b[{';'.join(parts)}m" if parts else ""


def build_frame(frame_idx: int, total_frames: int = 120) -> List[str]:
    """Render one 60x18 frame as a list of ANSI-colored strings."""
    # Grid stores (char, fg_color, bg_color)
    grid: List[List[Tuple[str, int | None, int | None]]] = [
        [(" ", None, SKY_BG_ROWS[y]) for _ in range(WIDTH)] for y in range(HEIGHT)
    ]

    def put(x: int, y: int, ch: str, fg: int | None = None, bg: int | None = None) -> None:
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            old_ch, old_fg, old_bg = grid[y][x]
            grid[y][x] = (
                ch if ch != "" else old_ch,
                fg if fg is not None else old_fg,
                bg if bg is not None else old_bg,
            )

    t_anim = (frame_idx % total_frames) / float(total_frames)

    # 1. Stars and crescent moon in upper sky
    for sx, sy, phase in STARS:
        twinkle = math.sin(t_anim * 2 * math.pi * 2 + phase)
        if twinkle > 0.55:
            put(sx, sy, "✦", fg=230)
        elif twinkle > -0.2:
            put(sx, sy, "·", fg=252)
        else:
            put(sx, sy, "·", fg=244)

    # Crescent moon
    put(14, 1, "☾", fg=229)

    # Soft dusk clouds
    cloud_shift = int(t_anim * 6) % 6
    for cx, cy in ((20 + cloud_shift // 2, 5), (36 - cloud_shift // 3, 4)):
        for dx, ch in enumerate("░▒▓▒░"):
            put(cx + dx, cy, ch, fg=175)

    # 2. Distant mountain silhouettes (background peaks)
    distant_profile = [
        11, 11, 10, 10, 9, 9, 8, 8, 9, 9, 10, 10, 9, 8, 7, 7, 8, 9, 10, 10,
        9, 8, 8, 7, 6, 6, 7, 8, 9, 9, 8, 7, 7, 8, 8, 9, 8, 7, 6, 5,
        5, 4, 4, 5, 5, 4, 3, 3, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10,
    ]
    for x in range(WIDTH):
        peak_y = distant_profile[x]
        mtn_bg = 60 if peak_y < 10 else 237
        for y in range(peak_y, HEIGHT):
            if y == peak_y:
                if peak_y <= 4 and x >= 39:
                    put(x, y, "▄", fg=254)
                else:
                    put(x, y, "▄", fg=mtn_bg)
            elif y <= 6 and x >= 39:
                # Snow-dusted upper slopes
                put(x, y, "▒" if (x + y) % 2 == 0 else "░", fg=251, bg=60)
            else:
                put(x, y, " ", bg=60 if y < 11 else 237)

    # 3. Foreground mountain slope (stays cleanly below cable & gondola until summit)
    for x in range(WIDTH):
        if x >= 50:
            slope_y = 5
        else:
            # Rise from y=16 on left to y=9 at x=45, then up to y=5 at x=50
            if x <= 45:
                slope_y = int(round(16.2 - 6.5 * (x / 45.0) ** 1.1))
            else:
                slope_y = int(round(9.7 - 4.7 * ((x - 45) / 5.0)))
        slope_y = max(5, min(HEIGHT - 1, slope_y))
        for y in range(slope_y, HEIGHT):
            if y == slope_y:
                if x >= 47:
                    put(x, y, "▀", fg=255, bg=238)
                elif x % 3 == 0:
                    put(x, y, "▲", fg=22, bg=SKY_BG_ROWS[y])
                else:
                    put(x, y, "▄", fg=235)
            else:
                # Pine trees dotted along lower slopes
                if y == slope_y + 1 and x < 44 and x % 4 == 1:
                    put(x, y, "▲", fg=22, bg=235)
                elif y >= 15 and (x + frame_idx // 3) % 7 == 0 and x < 24:
                    # Gentle valley mist
                    put(x, y, "░", fg=246, bg=234)
                else:
                    put(x, y, " ", bg=235 if y < 15 else 234)

    # 4. Mid-slope support pylon at x=24
    pylon_x = 24
    pylon_top = int(round(cable_y_at(pylon_x)))
    for py in range(pylon_top, HEIGHT - 2):
        if py == pylon_top:
            put(pylon_x - 1, py, "─", fg=248)
            put(pylon_x, py, "┬", fg=252)
            put(pylon_x + 1, py, "─", fg=248)
        else:
            put(pylon_x, py, "│", fg=245)

    # 5. Main haul cable from valley to summit
    prev_cy = None
    for x in range(CABLE_START[0], CABLE_END[0] + 1):
        cy = int(round(cable_y_at(x)))
        if prev_cy is not None and cy < prev_cy:
            put(x, cy, "╱", fg=252)
        else:
            put(x, cy, "─", fg=250)
        prev_cy = cy

    # 6. Valley station (bottom-left) & Summit station (top-right)
    # Valley station
    put(1, 14, "┌", fg=250, bg=236)
    put(2, 14, "─", fg=250, bg=236)
    put(3, 14, "─", fg=250, bg=236)
    put(4, 14, "┐", fg=250, bg=236)
    put(1, 15, "│", fg=250, bg=236)
    put(2, 15, "▪", fg=220, bg=236)
    put(3, 15, "▪", fg=220, bg=236)
    put(4, 15, "│", fg=250, bg=236)

    # Summit station
    put(50, 3, "┌", fg=255, bg=238)
    put(51, 3, "─", fg=255, bg=238)
    put(52, 3, "─", fg=255, bg=238)
    put(53, 3, "─", fg=255, bg=238)
    put(54, 3, "┐", fg=255, bg=238)
    put(50, 4, "┤", fg=255, bg=238)
    put(51, 4, "▪", fg=226, bg=238)
    put(52, 4, " ", fg=255, bg=238)
    put(53, 4, "▪", fg=226, bg=238)
    put(54, 4, "│", fg=255, bg=238)
    # Warm summit beacon
    beacon_fg = 226 if (frame_idx // 4) % 2 == 0 else 214
    put(52, 2, "✦", fg=beacon_fg)

    # 7. Climbing cable car (gondola)
    # Smooth ease-in-out climb from x=8 to x=45, brief pause at top
    if t_anim < 0.85:
        climb_u = t_anim / 0.85
        eased = 0.5 - 0.5 * math.cos(math.pi * climb_u)
    else:
        eased = 1.0
    car_x = int(round(8 + (45 - 8) * eased))
    car_cable_y = int(round(cable_y_at(car_x)))

    # Pulley & hanger arm
    put(car_x, car_cable_y, "•", fg=229)
    put(car_x, car_cable_y + 1, "│", fg=252)

    # Gondola cabin (5 wide x 3 tall)
    top_y = car_cable_y + 2
    if top_y + 2 < HEIGHT:
        # Roof
        put(car_x - 2, top_y, "┌", fg=224, bg=124)
        put(car_x - 1, top_y, "─", fg=224, bg=124)
        put(car_x, top_y, "┴", fg=252, bg=124)
        put(car_x + 1, top_y, "─", fg=224, bg=124)
        put(car_x + 2, top_y, "┐", fg=224, bg=124)
        # Warm glowing cabin windows
        put(car_x - 2, top_y + 1, "│", fg=224, bg=160)
        put(car_x - 1, top_y + 1, "▪", fg=226, bg=160)
        put(car_x, top_y + 1, " ", fg=226, bg=160)
        put(car_x + 1, top_y + 1, "▪", fg=226, bg=160)
        put(car_x + 2, top_y + 1, "│", fg=224, bg=160)
        # Cabin floor
        put(car_x - 2, top_y + 2, "└", fg=224, bg=124)
        put(car_x - 1, top_y + 2, "─", fg=224, bg=124)
        put(car_x, top_y + 2, "─", fg=224, bg=124)
        put(car_x + 1, top_y + 2, "─", fg=224, bg=124)
        put(car_x + 2, top_y + 2, "┘", fg=224, bg=124)

    # 8. Convert grid to compact ANSI lines
    lines: List[str] = []
    for row in grid:
        parts: List[str] = []
        cur_fg: int | None = None
        cur_bg: int | None = None
        for ch, fg, bg in row:
            if fg != cur_fg or bg != cur_bg:
                parts.append(_fg_bg(fg, bg))
                cur_fg, cur_bg = fg, bg
            parts.append(ch)
        parts.append(RESET)
        lines.append("".join(parts))
    return lines


def render_once() -> str:
    """Return a single hero frame (mid-ascent at dusk) as a printable string."""
    # Frame 55 of 120 places the cable car climbing in the warm dusk band
    return "\n".join(build_frame(frame_idx=55, total_frames=120))


def run_animation(fps: float = 12.0) -> int:
    """Run the continuous terminal animation until Ctrl+C."""
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.signal(signal.SIGINT, handle_sigint)
    frame_delay = 1.0 / fps
    frame_idx = 0

    try:
        sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR)
        sys.stdout.flush()
        while running:
            start = time.monotonic()
            lines = build_frame(frame_idx=frame_idx, total_frames=120)
            sys.stdout.write(HOME + "\n".join(lines))
            sys.stdout.flush()
            frame_idx += 1
            elapsed = time.monotonic() - start
            sleep_time = frame_delay - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        sys.stdout.flush()
    return 0


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A cable car climbing a mountain at dusk (60x18 ANSI animation)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_once() + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
