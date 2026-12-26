"""A roasted almond stall with a turning pan at a snowy Christmas market."""

from __future__ import annotations

import argparse
import math
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# 256-color and standard ANSI helpers for rich, warm market tones
RESET = "\x1b[0m"
SKY_STAR = "\x1b[38;5;250m"
SNOW_BRIGHT = "\x1b[97m"
SNOW_SOFT = "\x1b[38;5;153m"
SNOW_GROUND = "\x1b[38;5;195m"
WOOD_DARK = "\x1b[38;5;94m"
WOOD_MID = "\x1b[38;5;130m"
WOOD_WARM = "\x1b[38;5;172m"
SIGN_BG = "\x1b[38;5;220;48;5;52m"
SIGN_BORDER = "\x1b[38;5;214m"
COPPER_BRIGHT = "\x1b[38;5;208m"
COPPER_RIM = "\x1b[38;5;214m"
COPPER_DARK = "\x1b[38;5;166m"
ALMOND_DARK = "\x1b[38;5;94m"
ALMOND_GLAZE = "\x1b[38;5;178m"
ALMOND_SUGAR = "\x1b[38;5;222m"
PADDLE_COLOR = "\x1b[38;5;252m"
EMBER_RED = "\x1b[38;5;196m"
EMBER_ORANGE = "\x1b[38;5;202m"
EMBER_YELLOW = "\x1b[38;5;226m"
STEAM_WARM = "\x1b[38;5;254m"
STEAM_DIM = "\x1b[38;5;244m"
LANTERN_GLOW = "\x1b[38;5;220m"
CONE_PAPER = "\x1b[38;5;223m"
CONE_STRIPE = "\x1b[38;5;167m"
HAT_RED = "\x1b[38;5;196m"
SKIN_TONE = "\x1b[38;5;216m"
COAT_GREEN = "\x1b[38;5;28m"
GLOW_GROUND = "\x1b[38;5;179m"

LIGHT_COLORS = [
    "\x1b[38;5;196m",  # red
    "\x1b[38;5;220m",  # gold
    "\x1b[38;5;46m",   # green
    "\x1b[38;5;229m",  # warm white
]


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


class Canvas:
    """A fixed-size 60x18 character + color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color at (x, y)."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the canvas into newline-separated ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


# Deterministic snowflake seeds: (start_x, start_y, speed_div, glyph)
SNOWFLAKES = [
    (2, 0, 2, "*"), (7, 3, 3, "."), (12, 1, 2, "·"), (17, 5, 4, "*"),
    (23, 0, 3, "."), (29, 2, 2, "·"), (35, 1, 3, "*"), (41, 4, 2, "."),
    (47, 0, 4, "*"), (53, 2, 2, "·"), (57, 5, 3, "*"), (4, 8, 3, "·"),
    (56, 7, 2, "*"), (1, 12, 4, "."), (58, 11, 3, "·"), (6, 14, 2, "*"),
    (55, 14, 4, "."), (15, 2, 3, "*"), (44, 1, 2, "·"), (51, 6, 3, "*"),
]


def draw_snow_and_sky(canvas: Canvas, frame: int) -> None:
    """Draw twinkling evening stars and gently falling snow."""
    stars = [(3, 1), (10, 0), (49, 1), (55, 3), (6, 5), (53, 9)]
    for idx, (sx, sy) in enumerate(stars):
        twinkle = (frame + idx) % 6
        glyph = "+" if twinkle == 0 else "."
        canvas.put(sx, sy, glyph, SKY_STAR)

    for idx, (bx, by, speed, glyph) in enumerate(SNOWFLAKES):
        y = (by + frame // speed) % (HEIGHT - 1)
        drift = int(round(math.sin((frame + idx * 3) * 0.25)))
        x = (bx + drift) % WIDTH
        color = SNOW_BRIGHT if glyph == "*" else SNOW_SOFT
        canvas.put(x, y, glyph, color)


def draw_stall_structure(canvas: Canvas, frame: int) -> None:
    """Draw the wooden Christmas market booth, snowy roof, lights, and sign."""
    # Snowy pitched roof (cols 8..51, rows 0..4)
    canvas.text(21, 0, "_..----------.._", SNOW_BRIGHT)
    canvas.text(16, 1, "___/", SNOW_BRIGHT)
    canvas.text(20, 1, "░" * 20, SNOW_SOFT)
    canvas.text(40, 1, "\\___", SNOW_BRIGHT)

    canvas.text(12, 2, "__/", SNOW_BRIGHT)
    canvas.text(15, 2, "░" * 30, SNOW_BRIGHT)
    canvas.text(45, 2, "\\__", SNOW_BRIGHT)

    canvas.text(9, 3, "__/", SNOW_BRIGHT)
    canvas.text(12, 3, "══", WOOD_MID)
    canvas.text(14, 3, "┌──────────────────────────────┐", SIGN_BORDER)
    canvas.text(46, 3, "══", WOOD_MID)
    canvas.text(48, 3, "\\__", SNOW_BRIGHT)

    # Signboard & eaves
    canvas.text(8, 4, "/", SNOW_BRIGHT)
    canvas.text(9, 4, "═════", WOOD_DARK)
    canvas.text(14, 4, "│", SIGN_BORDER)
    canvas.text(15, 4, "  *  HOT ROASTED ALMONDS  *   ", SIGN_BG)
    canvas.text(45, 4, "│", SIGN_BORDER)
    canvas.text(46, 4, "═════", WOOD_DARK)
    canvas.text(51, 4, "\\", SNOW_BRIGHT)

    # Eaves garland with twinkling fairy lights
    canvas.text(9, 5, "│", WOOD_DARK)
    canvas.text(14, 5, "└──────────────────────────────┘", SIGN_BORDER)
    canvas.text(50, 5, "│", WOOD_DARK)

    light_positions = [10, 12, 47, 49]
    for i, lx in enumerate(light_positions):
        col = LIGHT_COLORS[(i + frame // 3) % len(LIGHT_COLORS)]
        ch = "*" if (i + frame // 2) % 2 == 0 else "o"
        canvas.put(lx, 5, ch, col)

    # Garland of twinkling fairy lights along the bottom of the signboard
    garland_positions = [15, 19, 23, 27, 31, 35, 39, 43]
    for i, lx in enumerate(garland_positions):
        col = LIGHT_COLORS[(i + frame // 3) % len(LIGHT_COLORS)]
        ch = "*" if (i + frame // 2) % 2 == 0 else "o"
        canvas.put(lx, 5, ch, col)

    # Side posts (rows 6..15)
    for y in range(6, 16):
        canvas.put(9, y, "│", WOOD_DARK)
        canvas.put(50, y, "│", WOOD_DARK)

    # Hanging warm lantern on left post
    canvas.text(11, 6, "┬", WOOD_MID)
    canvas.text(10, 7, "╭─╮", LANTERN_GLOW)
    flicker = "*" if frame % 4 < 2 else "o"
    canvas.text(10, 8, f"│{flicker}│", LANTERN_GLOW)
    canvas.text(10, 9, "╰─╯", LANTERN_GLOW)

    # Friendly stallkeeper behind counter on left-center
    canvas.text(15, 7, "▄", HAT_RED)
    canvas.text(14, 8, "/█\\", HAT_RED)
    canvas.text(14, 9, "(^)", SKIN_TONE)
    canvas.text(13, 10, "/███\\", COAT_GREEN)

    # Paper cones of roasted almonds on the left counter
    canvas.text(20, 9, "o@", ALMOND_GLAZE)
    canvas.text(23, 9, "@o", ALMOND_SUGAR)
    canvas.text(20, 10, "\\/", CONE_PAPER)
    canvas.text(23, 10, "\\/", CONE_STRIPE)

    # Counter top and front wood paneling (rows 11..15)
    canvas.text(11, 11, "╔═════════════════════════════════════╗", WOOD_WARM)
    for y in range(12, 15):
        canvas.put(11, y, "║", WOOD_WARM)
        canvas.text(12, y, " " * 37, WOOD_DARK)
        canvas.put(49, y, "║", WOOD_WARM)

    # Counter front menu sign
    canvas.text(13, 12, "┌───────────┐", WOOD_MID)
    canvas.text(13, 13, "│", WOOD_MID)
    canvas.text(14, 13, "HOT &", ALMOND_SUGAR)
    canvas.text(20, 13, "SWEET", ALMOND_GLAZE)
    canvas.text(25, 13, "│", WOOD_MID)
    canvas.text(13, 14, "└───────────┘", WOOD_MID)

    canvas.text(11, 15, "╚═════════════════════════════════════╝", WOOD_WARM)


def draw_turning_pan(canvas: Canvas, frame: int) -> None:
    """Draw the copper roasting pan with turning paddle, almonds, embers, and steam."""
    # Pan occupies cols 29..45, rows 8..12 (center at x=37, y=10)
    cx, cy = 37, 10

    # Clear pan interior so counter lines do not show through
    canvas.text(32, 9, " " * 11, "")
    canvas.text(30, 10, " " * 15, "")
    canvas.text(32, 11, " " * 11, "")

    # Copper rim
    canvas.text(31, 8, "╭───────────╮", COPPER_RIM)
    canvas.text(29, 9, "╭─╯", COPPER_BRIGHT)
    canvas.text(43, 9, "╰─╮", COPPER_BRIGHT)
    canvas.put(29, 10, "│", COPPER_BRIGHT)
    canvas.put(45, 10, "│", COPPER_BRIGHT)
    canvas.text(29, 11, "╰─╮", COPPER_DARK)
    canvas.text(43, 11, "╭─╯", COPPER_DARK)
    canvas.text(31, 12, "╰═══════════╯", COPPER_DARK)

    # Pan interior: almonds tumbling in a ring around the central hub
    ring_offsets = [
        (-5, 0), (-4, -1), (-2, -1), (0, -1), (2, -1), (4, -1),
        (5, 0), (4, 1), (2, 1), (0, 1), (-2, 1), (-4, 1),
        (-3, 0), (3, 0),
    ]
    almond_glyphs = ["o", "@", "0", "o", "@", "•", "0"]
    almond_colors = [ALMOND_DARK, ALMOND_GLAZE, ALMOND_SUGAR, ALMOND_GLAZE]

    phase = frame % 8
    for idx, (dx, dy) in enumerate(ring_offsets):
        # Shift glyphs around the ring to show almonds being stirred
        shifted = (idx + phase) % len(ring_offsets)
        glyph = almond_glyphs[shifted % len(almond_glyphs)]
        col = almond_colors[shifted % len(almond_colors)]
        canvas.put(cx + dx, cy + dy, glyph, col)

    # Turning stirring paddle (4 distinct angles, smooth rotation)
    angle_idx = (frame // 2) % 4
    canvas.put(cx, cy, "+", PADDLE_COLOR)
    if angle_idx == 0:  # horizontal
        canvas.text(cx - 4, cy, "────", PADDLE_COLOR)
        canvas.text(cx + 1, cy, "────", PADDLE_COLOR)
    elif angle_idx == 1:  # diagonal /
        canvas.put(cx + 1, cy - 1, "/", PADDLE_COLOR)
        canvas.put(cx + 2, cy - 1, "/", PADDLE_COLOR)
        canvas.put(cx - 1, cy + 1, "/", PADDLE_COLOR)
        canvas.put(cx - 2, cy + 1, "/", PADDLE_COLOR)
    elif angle_idx == 2:  # vertical
        canvas.put(cx, cy - 1, "│", PADDLE_COLOR)
        canvas.put(cx, cy + 1, "│", PADDLE_COLOR)
    else:  # diagonal \
        canvas.put(cx - 1, cy - 1, "\\", PADDLE_COLOR)
        canvas.put(cx - 2, cy - 1, "\\", PADDLE_COLOR)
        canvas.put(cx + 1, cy + 1, "\\", PADDLE_COLOR)
        canvas.put(cx + 2, cy + 1, "\\", PADDLE_COLOR)

    # Glowing burner & embers beneath the pan (rows 13..14)
    canvas.text(30, 13, "│", WOOD_MID)
    canvas.text(44, 13, "│", WOOD_MID)
    canvas.text(30, 14, "└─────────────┘", WOOD_MID)
    ember_chars = ["^", "~", "*", "^", "*"]
    ember_cols = [EMBER_RED, EMBER_ORANGE, EMBER_YELLOW]
    for i in range(13):
        ch = ember_chars[(i + frame) % len(ember_chars)]
        col = ember_cols[(i + frame // 2) % len(ember_cols)]
        canvas.put(31 + i, 13, ch, col)

    # Rising warm steam above the pan (rows 5..7)
    steam_cols = [33, 37, 41]
    for idx, sx in enumerate(steam_cols):
        for row_idx, sy in enumerate([7, 6]):
            wiggle = ((frame + idx + row_idx) % 3) - 1
            glyph = "~" if (frame + row_idx) % 2 == 0 else "("
            col = STEAM_WARM if sy == 7 else STEAM_DIM
            canvas.put(sx + wiggle, sy, glyph, col)


def draw_ground(canvas: Canvas) -> None:
    """Draw the snowy market ground and warm light spill in front of the stall."""
    canvas.text(0, 16, "─────────┴", SNOW_GROUND)
    canvas.text(10, 16, "─" * 40, GLOW_GROUND)
    canvas.text(50, 16, "┴─────────", SNOW_GROUND)

    snow_row = " ..  *  ░░░   ~~~  ...  ░░░  *   ...   ~~~  ░░░  .   ..   "
    canvas.text(0, 17, snow_row[:WIDTH], SNOW_GROUND)
    # Warm golden reflection on the snow directly in front of the booth
    canvas.text(14, 17, "~~~  ...  ░░░  *   ...   ~~~", GLOW_GROUND)


def build_frame(frame: int = 0) -> str:
    """Build a single 60x18 frame of the roasted almond stall scene."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_snow_and_sky(canvas, frame)
    draw_stall_structure(canvas, frame)
    draw_turning_pan(canvas, frame)
    draw_ground(canvas)
    return canvas.render()


def run_animation(fps: float = 8.0) -> int:
    """Run the continuous terminal animation until interrupted with Ctrl+C."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.signal(signal.SIGINT, handle_sigint)
    delay = 1.0 / fps
    frame = 0
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        sys.stdout.flush()
        while not stop:
            rendered = build_frame(frame)
            sys.stdout.write("\x1b[H" + rendered + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI execution."""
    parser = argparse.ArgumentParser(
        description="A roasted almond stall with a turning pan."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print a single finished frame in colour and exit.",
    )
    parser.add_argument(
        "--frame",
        type=int,
        default=4,
        help="Frame index to render in --once mode.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(build_frame(args.frame))
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
