#!/usr/bin/env python3
"""A hedgehog riding a sled down a moonlit hill."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI 256-color helpers
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
HOME_CURSOR = "\033[H"


def fg(code: int) -> str:
    return f"\033[38;5;{code}m"


def bg(code: int) -> str:
    return f"\033[48;5;{code}m"


def style(fg_code: int | None = None, bg_code: int | None = None, bold: bool = False) -> str:
    parts: list[str] = []
    if bold:
        parts.append("\033[1m")
    if fg_code is not None:
        parts.append(fg(fg_code))
    if bg_code is not None:
        parts.append(bg(bg_code))
    return "".join(parts)


# Palette (256-color)
SKY_BG = 17          # deep midnight blue
SKY_LOW_BG = 18      # slightly lighter horizon blue
STAR_DIM = 103       # soft slate blue-white
STAR_BRIGHT = 230    # warm starlight
MOON_FG = 229        # pale cream-yellow
MOON_GLOW = 186      # soft moon halo
MTN_FG = 24          # distant moonlit ridge
TREE_DARK = 22       # deep pine green
TREE_SNOW = 195      # frost on pine tips
SNOW_TOP = 231       # bright moonlit snow
SNOW_MID = 153       # icy blue snow
SNOW_DEEP = 67       # shadowed snow
SPRAY_FG = 195       # kicked-up snow spray
QUILL_FG = 130       # warm chestnut brown
FACE_FG = 223        # soft tan/peach
NOSE_FG = 210       # cute pink-coral nose
SCARF_FG = 196       # festive red scarf
SLED_WOOD = 172      # warm sled wood
SLED_RUNNER = 250    # silver steel runner
CAPTION_FG = 110     # muted moonlight blue

# Fixed starfield: (x, y, phase, char)
STARS = [
    (3, 1, 0, "+"), (9, 2, 2, "."), (15, 0, 1, "*"), (22, 1, 3, "·"),
    (28, 2, 0, "+"), (34, 0, 2, "."), (39, 3, 1, "*"), (5, 4, 3, "·"),
    (12, 3, 1, "*"), (19, 4, 0, "."), (26, 0, 2, "·"), (31, 4, 3, "+"),
    (41, 1, 0, "·"), (57, 2, 2, "*"), (58, 5, 1, "."), (1, 5, 2, "."),
]

# Full moon art (top-right sky)
MOON_X = 48
MOON_Y = 1
MOON_ART = [
    "  .---.  ",
    " / o   \\ ",
    "|   o   |",
    " \\  .  / ",
    "  '---'  ",
]

# Hedgehog + sled sprite (4 rows x 16 cols)
HEDGEHOG_SPRITE = [
    ("     ,\\\\\\\\\\,    ", "quills"),
    ("    ///////^\\   ", "head"),
    (" ≈~(((((  ___/o ", "body"),
    ("   ╭═════════╮  ", "sled_top"),
    ("  ═╧═════════╧═╯", "sled_run"),
]


class Canvas:
    """Fixed-size 60x18 character and style buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.styles: list[list[str]] = [[style(STAR_DIM, SKY_BG) for _ in range(width)] for _ in range(height)]
        self.bgs: list[list[int]] = [[SKY_BG for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, st: str, bg_code: int | None = None) -> None:
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.styles[y][x] = st
            if bg_code is not None:
                self.bgs[y][x] = bg_code

    def bg_at(self, x: int, y: int) -> int:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.bgs[y][x]
        return SKY_BG

    def draw_text(self, x: int, y: int, text: str, st: str, skip_space: bool = False) -> None:
        for i, ch in enumerate(text):
            if skip_space and ch == " ":
                continue
            self.put(x + i, y, ch, st)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            last_st = ""
            for x in range(self.width):
                st = self.styles[y][x]
                if st != last_st:
                    parts.append(RESET + st)
                    last_st = st
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def hill_y(x: float, scroll: float) -> float:
    """Return the y-coordinate of the snowy hill surface at column x."""
    base = 7.2 + (x / (WIDTH - 1)) * 7.8
    # Gentle rolling snowdrifts that scroll past
    wave = 0.55 * math.sin((x + scroll) * 0.19) + 0.25 * math.cos((x + scroll) * 0.41)
    return base + wave


def draw_sky_and_moon(canvas: Canvas, frame: int) -> None:
    """Fill the midnight sky, twinkling stars, and glowing moon."""
    for y in range(HEIGHT):
        sky_bg = SKY_BG if y < 6 else SKY_LOW_BG
        base_st = style(STAR_DIM, sky_bg)
        for x in range(WIDTH):
            canvas.put(x, y, " ", base_st, sky_bg)

    # Twinkling stars
    for sx, sy, phase, ch in STARS:
        sky_bg = SKY_BG if sy < 6 else SKY_LOW_BG
        twinkle = (frame + phase * 3) % 12
        if twinkle < 4:
            st = style(STAR_BRIGHT, sky_bg, bold=True)
            draw_ch = "*" if ch == "+" else ch
        elif twinkle < 8:
            st = style(STAR_DIM, sky_bg)
            draw_ch = ch
        else:
            st = style(MTN_FG, sky_bg)
            draw_ch = "·"
        canvas.put(sx, sy, draw_ch, st)

    # Soft moon halo
    for dy in range(-1, len(MOON_ART) + 1):
        for dx in range(-1, len(MOON_ART[0]) + 1):
            mx = MOON_X + dx
            my = MOON_Y + dy
            if 0 <= mx < WIDTH and 0 <= my < 7:
                if (dx in (-1, len(MOON_ART[0])) or dy in (-1, len(MOON_ART))) and (mx + my + frame // 6) % 5 == 0:
                    canvas.put(mx, my, "·", style(MOON_GLOW, SKY_BG if my < 6 else SKY_LOW_BG))

    # Moon body
    for dy, row in enumerate(MOON_ART):
        my = MOON_Y + dy
        sky_bg = SKY_BG if my < 6 else SKY_LOW_BG
        for dx, ch in enumerate(row):
            if ch != " ":
                fg_c = MOON_GLOW if ch in ("o", ".") else MOON_FG
                canvas.put(MOON_X + dx, my, ch, style(fg_c, sky_bg, bold=(ch not in ("o", "."))))


def draw_mountains(canvas: Canvas, scroll: float) -> None:
    """Draw distant moonlit ridge silhouettes behind the snowy hill."""
    for x in range(WIDTH):
        mtn_top = int(round(5.4 + 1.1 * math.sin((x + scroll * 0.2) * 0.13) + 0.5 * math.cos((x + scroll * 0.2) * 0.29)))
        surface = int(round(hill_y(x, scroll)))
        for y in range(max(4, mtn_top), min(HEIGHT, surface)):
            if y == mtn_top:
                sky_bg = SKY_BG if y < 6 else SKY_LOW_BG
                canvas.put(x, y, "▄", style(MTN_FG, sky_bg), sky_bg)
            else:
                canvas.put(x, y, " ", style(STAR_DIM, MTN_FG), MTN_FG)


def draw_snow_hill(canvas: Canvas, scroll: float, frame: int) -> None:
    """Draw the moonlit snowy slope with shimmering highlights."""
    for x in range(WIDTH):
        y_float = hill_y(x, scroll)
        top_y = int(round(y_float))
        for y in range(max(0, top_y), HEIGHT):
            depth = y - top_y
            if depth == 0:
                shimmer = (x + int(scroll) + frame // 3) % 13 == 0
                ch = "✦" if shimmer else "▀"
                bg_c = canvas.bg_at(x, y) if shimmer else SNOW_MID
                st = style(SNOW_TOP, bg_c, bold=True)
            elif depth < 4:
                bg_c = SNOW_MID
                st = style(SNOW_TOP, bg_c)
                ch = "·" if (x + y + int(scroll)) % 11 == 0 else " "
            else:
                bg_c = SNOW_DEEP
                st = style(SNOW_MID, bg_c)
                ch = "·" if (x + y * 2 + int(scroll)) % 13 == 0 else " "
            canvas.put(x, y, ch, st, bg_c)


def draw_pine_tree(canvas: Canvas, cx: int, base_y: int) -> None:
    """Draw a small snow-dusted pine tree rooted at (cx, base_y)."""
    rows = [
        (0, "^", True),
        (-1, "/^\\", True),
        (-2, "/^^^\\", False),
        (0, "|", False),
    ]
    top_y = base_y - len(rows) + 1
    for i, (dx_off, text, snowy) in enumerate(rows):
        y = top_y + i
        if not (0 <= y < HEIGHT):
            continue
        for j, ch in enumerate(text):
            x = cx + dx_off + j
            if 0 <= x < WIDTH:
                cell_bg = canvas.bg_at(x, y)
                if i == len(rows) - 1:
                    st = style(SLED_WOOD, cell_bg)
                elif snowy and ch == "^":
                    st = style(TREE_SNOW, cell_bg, bold=True)
                else:
                    st = style(TREE_DARK, cell_bg, bold=True)
                canvas.put(x, y, ch, st)


def draw_trees(canvas: Canvas, scroll: float) -> None:
    """Draw background pine trees scrolling up-left along the slope."""
    spacing = 18
    offset = int(scroll * 0.85)
    start_idx = offset // spacing - 1
    for idx in range(start_idx, start_idx + 6):
        tx = idx * spacing - offset + 8
        if -4 <= tx < WIDTH + 4:
            ty = int(round(hill_y(max(0, min(WIDTH - 1, tx)), scroll)))
            draw_pine_tree(canvas, tx, ty)


def draw_snowflakes(canvas: Canvas, frame: int) -> None:
    """Draw gentle drifting snowflakes across the night sky."""
    rng = random.Random(42)
    for i in range(18):
        base_x = rng.randint(0, WIDTH - 1)
        base_y = rng.randint(0, HEIGHT - 3)
        speed_x = rng.choice([-1, -2])
        x = (base_x + frame * speed_x) % WIDTH
        y = (base_y + frame // 2) % (HEIGHT - 2)
        # Only draw in the sky above the hill
        if y < int(round(hill_y(x, frame * 1.4))) - 1:
            # Don't overwrite the moon body
            if MOON_X <= x < MOON_X + len(MOON_ART[0]) and MOON_Y <= y < MOON_Y + len(MOON_ART):
                continue
            ch = "*" if i % 4 == 0 else "·"
            canvas.put(x, y, ch, style(SNOW_TOP, canvas.bg_at(x, y)))


def draw_hedgehog_sled(canvas: Canvas, scroll: float, frame: int) -> None:
    """Draw the hedgehog riding its sled down the moonlit hill."""
    sled_x = 18
    ground_y = hill_y(sled_x + 7, scroll)
    # Subtle bounce over snowdrifts
    bounce = -1 if math.sin(frame * 0.45) > 0.72 else 0
    top_y = int(round(ground_y)) - 4 + bounce

    # Snow spray behind the sled runners
    spray_y = int(round(hill_y(sled_x, scroll)))
    for i in range(6):
        sx = sled_x - 1 - i * 2 + (frame % 2)
        sy = spray_y - (i % 2) - (1 if (frame + i) % 3 == 0 else 0)
        if 0 <= sx < WIDTH and 0 <= sy < HEIGHT:
            ch = "*" if (frame + i) % 2 == 0 else "·"
            bg_c = canvas.bg_at(sx, sy)
            canvas.put(sx, sy, ch, style(SPRAY_FG, bg_c, bold=True))

    # Scarf flutter animation
    scarf_wave = "≈~" if frame % 4 < 2 else "~≈"
    eye_char = "^" if frame % 18 < 16 else "-"

    sprite_rows = [
        "     ,\\\\\\\\\\,    ",
        f"    ///////{eye_char}\\   ",
        f" {scarf_wave}(((((  ___/o ",
        "   ╭═════════╮  ",
        "  ═╧═════════╧═╯",
    ]

    for row_idx, line in enumerate(sprite_rows):
        y = top_y + row_idx
        if not (0 <= y < HEIGHT):
            continue
        for col_idx, ch in enumerate(line):
            if ch == " ":
                continue
            x = sled_x + col_idx
            if not (0 <= x < WIDTH):
                continue

            bg_c = canvas.bg_at(x, y)

            # Color each part of the hedgehog & sled
            if row_idx == 0:
                st = style(QUILL_FG, bg_c, bold=True)
            elif row_idx == 1:
                if col_idx <= 10:
                    st = style(QUILL_FG, bg_c, bold=True)
                elif col_idx == 11:
                    st = style(NOSE_FG, FACE_FG, bold=True)
                else:
                    st = style(FACE_FG, bg_c, bold=True)
            elif row_idx == 2:
                if col_idx in (1, 2):
                    st = style(SCARF_FG, bg_c, bold=True)
                elif col_idx <= 7:
                    st = style(QUILL_FG, bg_c, bold=True)
                elif col_idx == 14:
                    st = style(NOSE_FG, bg_c, bold=True)
                else:
                    st = style(FACE_FG, bg_c, bold=True)
            elif row_idx == 3:
                st = style(SLED_WOOD, bg_c, bold=True)
            else:
                st = style(SLED_RUNNER, bg_c, bold=True)

            canvas.put(x, y, ch, st)


def draw_caption(canvas: Canvas) -> None:
    """Draw a subtle footer in the deep snow."""
    left_msg = " * Moonlit Sledding * "
    right_msg = "[Ctrl+C to quit]"
    y = HEIGHT - 1
    for x in range(WIDTH):
        canvas.put(x, y, " ", style(CAPTION_FG, SNOW_DEEP), SNOW_DEEP)
    canvas.draw_text(1, y, left_msg, style(SNOW_TOP, SNOW_DEEP, bold=True))
    canvas.draw_text(WIDTH - len(right_msg) - 1, y, right_msg, style(CAPTION_FG, SNOW_DEEP))


def render_frame(frame: int) -> str:
    """Render one complete 60x18 frame as an ANSI-colored string."""
    canvas = Canvas(WIDTH, HEIGHT)
    scroll = frame * 1.4
    draw_sky_and_moon(canvas, frame)
    draw_mountains(canvas, scroll)
    draw_trees(canvas, scroll)
    draw_snow_hill(canvas, scroll, frame)
    draw_snowflakes(canvas, frame)
    draw_hedgehog_sled(canvas, scroll, frame)
    draw_caption(canvas)
    return canvas.render()


def run_once(frame: int = 12) -> None:
    """Print a single finished frame and exit."""
    sys.stdout.write(render_frame(frame) + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the endless moonlit sledding animation until Ctrl+C."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_sigint)
    signal.signal(signal.SIGTERM, handle_sigint)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    frame = 0
    try:
        while not stop:
            sys.stdout.write(HOME_CURSOR + render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.08)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="A hedgehog riding a sled down a moonlit hill.")
    parser.add_argument("--once", action="store_true", help="Print one finished picture and exit.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
