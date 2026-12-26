"""A husky pulling a sled past pine trees in the winter snow."""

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

# ANSI 256-color / standard foreground codes for rich winter palette
C_NIGHT = "\x1b[38;5;24m"       # deep twilight blue
C_STAR = "\x1b[38;5;229m"       # pale warm starlight
C_MOON = "\x1b[38;5;223m"       # soft moon glow
C_SNOW = "\x1b[38;5;255m"       # bright white snow
C_SNOW_DIM = "\x1b[38;5;250m"   # shaded snow
C_ICE = "\x1b[38;5;159m"        # icy cyan-white
C_PINE = "\x1b[38;5;28m"        # deep pine green
C_PINE_LT = "\x1b[38;5;34m"     # lighter pine green
C_TRUNK = "\x1b[38;5;94m"       # warm bark brown
C_SLED_RED = "\x1b[38;5;160m"   # festive sled red
C_SLED_WOOD = "\x1b[38;5;130m"  # sled runners / wood
C_GOLD = "\x1b[38;5;220m"       # lantern / bell gold
C_HUSKY_FUR = "\x1b[38;5;246m"  # silver-grey husky coat
C_HUSKY_DARK = "\x1b[38;5;238m" # dark ear/back markings
C_HUSKY_WHT = "\x1b[38;5;255m"  # white muzzle / belly / paws
C_HARNESS = "\x1b[38;5;196m"    # bright red harness
C_BREATH = "\x1b[38;5;195m"     # frosty breath puff

Cell = Tuple[str, str]


class Canvas:
    """Fixed-size 60x18 character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: List[List[Cell]] = [
            [(" ", "") for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.grid[y][x] = (ch[0], color)

    def put_text(self, x: int, y: int, text: str, color: str = "", skip_space: bool = True) -> None:
        for i, ch in enumerate(text):
            if skip_space and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def render_lines(self) -> List[str]:
        lines: List[str] = []
        for row in self.grid:
            parts: List[str] = []
            cur_color = ""
            for ch, color in row:
                if ch == " " and color == "":
                    if cur_color:
                        parts.append(RESET)
                        cur_color = ""
                    parts.append(" ")
                else:
                    if color != cur_color:
                        parts.append(color if color else RESET)
                        cur_color = color
                    parts.append(ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines

    def render(self) -> str:
        return "\n".join(self.render_lines())


def _draw_sky(canvas: Canvas, frame: int) -> None:
    # Crescent moon in upper left-center
    moon_x, moon_y = 8, 1
    canvas.put_text(moon_x, moon_y, "_.-.", C_MOON)
    canvas.put_text(moon_x - 1, moon_y + 1, "(  (", C_MOON)
    canvas.put_text(moon_x, moon_y + 2, "`-'", C_MOON)

    # Twinkling stars in upper sky
    stars = [
        (3, 1), (18, 0), (26, 2), (34, 1), (42, 0),
        (50, 2), (56, 1), (15, 3), (38, 3), (47, 1),
    ]
    for idx, (sx, sy) in enumerate(stars):
        phase = (frame + idx * 3) % 12
        ch = "*" if phase < 4 else ("+" if phase < 8 else ".")
        color = C_STAR if phase < 8 else C_NIGHT
        canvas.put(sx, sy, ch, color)

    # Distant rolling snow hills (rows 4-5, behind the trees)
    for x in range(WIDTH):
        hill_y = 4 + round(math.sin((x + frame * 0.25) * 0.16) * 0.8)
        canvas.put(x, hill_y, "_", C_NIGHT)


def _draw_pine_tree(canvas: Canvas, base_x: int, base_y: int, size: int) -> None:
    """Draw a snow-dusted pine tree with its trunk base at (base_x, base_y)."""
    if size == 2:
        rows = [
            (0, "^", C_SNOW),
            (-1, "/^\\", C_PINE_LT),
            (-2, "/~*~\\", C_PINE),
            (-3, "/_~_~_\\", C_PINE_LT),
            (-4, "/___~___\\", C_PINE),
            (0, "|", C_TRUNK),
        ]
        for dy, (dx, text, color) in enumerate(rows):
            y = base_y - (len(rows) - 1 - dy)
            canvas.put_text(base_x + dx, y, text, color, skip_space=False)
        canvas.put(base_x - 2, base_y - 3, "/", C_SNOW)
        canvas.put(base_x + 2, base_y - 3, "\\", C_SNOW)
        canvas.put(base_x - 4, base_y - 1, "/", C_SNOW)
        canvas.put(base_x + 4, base_y - 1, "\\", C_SNOW)
    else:
        rows = [
            (0, "^", C_SNOW),
            (-1, "/_\\", C_PINE_LT),
            (-2, "/~_~\\", C_PINE),
            (-3, "/_____\\", C_PINE_LT),
            (0, "|", C_TRUNK),
        ]
        for dy, (dx, text, color) in enumerate(rows):
            y = base_y - (len(rows) - 1 - dy)
            canvas.put_text(base_x + dx, y, text, color, skip_space=False)
        canvas.put(base_x - 2, base_y - 2, "/", C_SNOW)
        canvas.put(base_x + 2, base_y - 2, "\\", C_SNOW)


def _draw_trees(canvas: Canvas, frame: int) -> None:
    # Trees scroll left as the husky pulls the sled right
    tree_specs = [
        (5, 9, 1),
        (17, 10, 2),
        (29, 9, 1),
        (43, 10, 2),
        (55, 9, 1),
        (67, 10, 2),
    ]
    wrap = 72
    offset = frame % wrap
    for start_x, base_y, size in tree_specs:
        tx = ((start_x - offset) % wrap) - 6
        _draw_pine_tree(canvas, tx, base_y, size)


def _draw_ground(canvas: Canvas, frame: int) -> None:
    # Snowy horizon at y=10 (below/at tree bases), trail at y=11..14, foreground at y=15..17
    for x in range(WIDTH):
        cur_ch, _ = canvas.grid[10][x]
        if cur_ch == " ":
            canvas.put(x, 10, "_", C_SNOW_DIM)
        # Subtle moving snow texture in foreground and distant field
        if (x + frame) % 9 == 0:
            canvas.put(x, 11, "~", C_SNOW_DIM)
        if (x + frame * 2) % 11 == 0:
            canvas.put(x, 15, ".", C_ICE)
        if (x + frame * 2 + 5) % 13 == 0:
            canvas.put(x, 16, "~", C_SNOW_DIM)
        if (x + frame * 2 + 2) % 17 == 0:
            canvas.put(x, 17, "*", C_SNOW)

    # Sled runner tracks behind the sled (cols 0..14)
    for x in range(0, 15):
        ch = "=" if (x + frame) % 3 != 0 else "-"
        canvas.put(x, 14, ch, C_ICE)


def _draw_sled(canvas: Canvas, x: int, y: int, frame: int) -> None:
    """Draw the wooden/red sled at (x, y) where y is the top of the cargo."""
    # Lantern glow flicker & festive parcel
    lantern_ch = "*" if frame % 4 < 2 else "+"
    canvas.put(x, y, lantern_ch, C_GOLD)
    canvas.put_text(x + 2, y, "[#]", C_GOLD)
    canvas.put_text(x + 5, y, "_", C_SLED_RED)

    # Sled body
    canvas.put_text(x, y + 1, "|\\_____\\", C_SLED_RED, skip_space=False)
    canvas.put_text(x + 1, y + 2, "|=====|_", C_SLED_WOOD, skip_space=False)
    # Curved runners
    canvas.put_text(x, y + 3, "`=========/", C_SLED_WOOD, skip_space=False)


def _draw_harness(canvas: Canvas, sled_x: int, husky_x: int, y: int) -> None:
    # Connect sled front to husky harness
    for cx in range(sled_x + 9, husky_x + 1):
        canvas.put(cx, y + 2, "-", C_HARNESS)


def _draw_husky(canvas: Canvas, x: int, y: int, frame: int) -> None:
    """Draw an animated husky at (x, y) pulling rightward."""
    stride = frame % 4
    tail_up = frame % 2 == 0

    # Tail & ears (row y)
    tail = "(" if tail_up else "~"
    canvas.put(x - 1, y, tail, C_HUSKY_FUR)
    canvas.put_text(x + 7, y, "/\\", C_HUSKY_DARK)

    # Back, harness, and head (row y+1)
    canvas.put_text(x, y + 1, "\\____", C_HUSKY_FUR)
    canvas.put(x + 5, y + 1, "|", C_HARNESS)
    canvas.put_text(x + 6, y + 1, "/o\\", C_HUSKY_WHT)
    canvas.put(x + 7, y + 1, "o", C_ICE)  # bright husky eye
    canvas.put(x + 9, y + 1, ">", C_HUSKY_WHT)  # snout

    # Belly & chest (row y+2)
    canvas.put_text(x + 1, y + 2, "|____|", C_HUSKY_WHT, skip_space=False)
    canvas.put(x + 6, y + 2, "|", C_HARNESS)

    # Animated running legs (row y+3)
    leg_frames = [
        "/  \\  \\ ",
        "|  |  | ",
        "\\  /  / ",
        "/  |  \\ ",
    ]
    canvas.put_text(x + 1, y + 3, leg_frames[stride], C_HUSKY_WHT)

    # Kicked-up snow puffs behind paws (below harness)
    if stride in (0, 2):
        canvas.put(x - 1, y + 3, "*", C_SNOW)
        canvas.put(x - 2, y + 3, ".", C_ICE)

    # Frosty breath puff in front of snout
    breath_offset = frame % 3
    canvas.put(x + 10 + breath_offset, y, "o" if breath_offset < 2 else ".", C_BREATH)


def _draw_falling_snow(canvas: Canvas, frame: int) -> None:
    # Deterministic gentle snowfall across the whole scene
    flakes = [
        (4, 2, 1), (12, 5, 2), (21, 1, 1), (28, 7, 2), (35, 4, 1),
        (44, 6, 2), (52, 3, 1), (58, 8, 2), (9, 10, 1), (24, 12, 2),
        (39, 11, 1), (49, 13, 2), (16, 15, 1), (54, 16, 2),
    ]
    for idx, (fx, fy, speed) in enumerate(flakes):
        y = (fy + frame * speed // 2) % HEIGHT
        x = (fx - frame // 2 + (idx % 3)) % WIDTH
        # Don't overwrite the husky or sled body if possible, only open sky/ground
        cur_ch, _ = canvas.grid[y][x]
        if cur_ch == " ":
            ch = "*" if idx % 2 == 0 else "."
            canvas.put(x, y, ch, C_SNOW if idx % 2 == 0 else C_ICE)


def render_frame(frame: int) -> str:
    """Render a single 60x18 ANSI-colored frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky(canvas, frame)
    _draw_trees(canvas, frame)
    _draw_ground(canvas, frame)

    sled_x = 14
    sled_y = 11
    husky_x = 29
    husky_y = 11

    _draw_sled(canvas, sled_x, sled_y, frame)
    _draw_harness(canvas, sled_x, husky_x, sled_y)
    _draw_husky(canvas, husky_x, husky_y, frame)
    _draw_falling_snow(canvas, frame)
    return canvas.render()


def run_animation(fps: float = 10.0) -> int:
    """Run the terminal animation until Ctrl+C."""
    running = True

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / max(fps, 1.0)
    frame = 0
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        sys.stdout.flush()
        while running:
            sys.stdout.write("\x1b[H" + render_frame(frame) + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A husky pulling a sled past pine trees."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one colored frame and exit.",
    )
    parser.add_argument(
        "--frame",
        type=int,
        default=12,
        help="Frame number to render with --once (default: 12).",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_frame(args.frame) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
