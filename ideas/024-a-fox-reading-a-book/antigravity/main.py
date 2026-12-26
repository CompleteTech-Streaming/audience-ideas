#!/usr/bin/env python3
"""A fox reading a book by a frozen waterfall."""

from __future__ import annotations

import argparse
import random
import signal
import sys
import time
from typing import Optional

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME_CURSOR = "\033[H"
CLEAR_SCREEN = "\033[2J\033[H"

# 256-color palette
C_SKY_STAR = 253
C_MOON = 229
C_CLIFF_DARK = 238
C_CLIFF_MID = 242
C_SNOW = 255
C_SNOW_DIM = 251
C_ICE_DEEP = 33
C_ICE_MID = 39
C_ICE_LIGHT = 87
C_ICE_GLINT = 195
C_PINE_DARK = 22
C_PINE_MID = 28
C_TRUNK = 94
C_WOOD = 130
C_LANTERN_FRAME = 240
C_LANTERN_GLOW_1 = 220
C_LANTERN_GLOW_2 = 214
C_FOX_FUR = 208
C_FOX_DARK = 166
C_FOX_EAR = 52
C_FOX_WHITE = 255
C_FOX_NOSE = 232
C_FOX_EYE = 232
C_BOOK_COVER = 94
C_BOOK_PAGE = 230
C_BOOK_TEXT = 243
C_CAPTION = 246


def fg_code(color: Optional[int]) -> str:
    """Return ANSI 256-color foreground escape code, or empty string."""
    if color is None:
        return ""
    return f"\033[38;5;{color}m"


class Canvas:
    """Fixed-size 60x18 character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.colors: list[list[Optional[int]]] = [
            [None for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: Optional[int] = None) -> None:
        """Place a single character if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_str(self, x: int, y: int, text: str, color: Optional[int] = None) -> None:
        """Place a string horizontally, skipping spaces if desired or drawing all."""
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def put_art(
        self, x: int, y: int, text: str, color: Optional[int] = None, skip_space: bool = True
    ) -> None:
        """Place a string horizontally, optionally skipping spaces to preserve background."""
        for i, ch in enumerate(text):
            if skip_space and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def render(self) -> list[str]:
        """Render the canvas to a list of ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            parts: list[str] = []
            current_color: Optional[int] = None
            for x in range(self.width):
                col = row_colors[x]
                ch = row_chars[x]
                if ch == " ":
                    col = None
                if col != current_color:
                    if current_color is not None:
                        parts.append(RESET)
                    if col is not None:
                        parts.append(fg_code(col))
                    current_color = col
                parts.append(ch)
            if current_color is not None:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def make_snowflakes(seed: int = 24, count: int = 22) -> list[tuple[int, int, int, str]]:
    """Create deterministic snowflake particles: (x0, y0, speed_div, glyph)."""
    rng = random.Random(seed)
    glyphs = ["*", "·", "˚", "·", "+"]
    flakes: list[tuple[int, int, int, str]] = []
    for i in range(count):
        x0 = rng.randint(0, WIDTH - 1)
        y0 = rng.randint(0, HEIGHT - 3)
        speed_div = 1 if i % 3 == 0 else 2
        glyph = glyphs[i % len(glyphs)]
        flakes.append((x0, y0, speed_div, glyph))
    return flakes


SNOWFLAKES = make_snowflakes()


def draw_sky(canvas: Canvas, tick: int) -> None:
    """Draw twinkling winter stars and a crescent moon."""
    stars = [
        (24, 0, "*"),
        (31, 1, "·"),
        (38, 0, "+"),
        (44, 1, "·"),
        (56, 0, "*"),
        (28, 2, "·"),
        (47, 2, "*"),
        (35, 3, "·"),
    ]
    for idx, (x, y, ch) in enumerate(stars):
        twinkle = (tick + idx * 3) % 10
        color = C_SNOW if twinkle < 3 else C_SKY_STAR
        glyph = "+" if (ch == "*" and twinkle == 0) else ch
        canvas.put(x, y, glyph, color)

    # Crescent moon in upper right
    canvas.put_art(50, 0, "_.-", C_MOON)
    canvas.put_art(49, 1, "(  (", C_MOON)
    canvas.put_art(50, 2, "`'-", C_MOON)


def draw_pines(canvas: Canvas) -> None:
    """Draw snow-dusted evergreen pine trees in the background."""
    # Distant pine 1
    canvas.put_art(22, 2, "/\\", C_SNOW)
    canvas.put_art(21, 3, "/▓\\", C_PINE_MID)
    canvas.put_art(20, 4, "/▓▓▓\\", C_PINE_DARK)
    canvas.put_art(22, 5, "||", C_TRUNK)

    # Distant pine 2
    canvas.put_art(41, 2, "/\\", C_SNOW)
    canvas.put_art(40, 3, "/▓\\", C_PINE_MID)
    canvas.put_art(39, 4, "/▓▓▓\\", C_PINE_DARK)
    canvas.put_art(38, 5, "/▓▓▓▓▓\\", C_PINE_DARK)
    canvas.put_art(41, 6, "||", C_TRUNK)

    # Midground pine near waterfall
    canvas.put_art(24, 7, "/\\", C_SNOW)
    canvas.put_art(23, 8, "/▓\\", C_PINE_MID)
    canvas.put_art(22, 9, "/▓▓▓\\", C_PINE_DARK)
    canvas.put_art(24, 10, "||", C_TRUNK)


def draw_waterfall(canvas: Canvas, tick: int) -> None:
    """Draw the rocky winter cliff, icicles, frozen cascade, and icy pool."""
    # Snow-capped cliff ledge
    canvas.put_art(0, 0, "_.-^^-._", C_SNOW)
    canvas.put_art(0, 1, "/▓▓▓▓▓▓▓▓\\__", C_SNOW_DIM)
    canvas.put_art(0, 2, "▓▓▓▓▓▓▓▓▓▓▓▓\\___", C_CLIFF_MID)
    canvas.put_art(0, 3, "▀▀▀███████▀▀▀▀▀▀\\_", C_CLIFF_DARK)

    # Snow cap on top of waterfall lip
    canvas.put_art(3, 3, "███████", C_SNOW)

    # Hanging icicles to the right of the cascade
    icicles = [
        (10, 4, "▼", C_ICE_LIGHT),
        (11, 4, "▼", C_ICE_GLINT),
        (12, 4, "▼", C_ICE_LIGHT),
        (13, 4, "▼", C_ICE_MID),
        (11, 5, "│", C_ICE_GLINT),
        (12, 5, "│", C_ICE_LIGHT),
        (11, 6, "╵", C_ICE_GLINT),
    ]
    for x, y, ch, col in icicles:
        canvas.put(x, y, ch, col)

    # Main frozen waterfall column (rows 4..12)
    cascade_rows = [
        "║║█▓▒║║",
        "║║▒▓█║║",
        "║║▓█▒║║",
        "║║█▓░║║",
        "║║░▒▓║║",
        "║║▓█▒║║",
        "║║▒▓█║║",
        "║║█▓░║║",
        "║║░▒▓║║",
    ]
    for offset, pattern in enumerate(cascade_rows):
        y = 4 + offset
        for dx, ch in enumerate(pattern):
            x = 3 + dx
            shimmer = (tick + y + dx) % 9
            if ch == "║":
                col = C_ICE_GLINT if shimmer == 0 else C_ICE_LIGHT
            elif ch == "█":
                col = C_ICE_GLINT if shimmer == 1 else C_ICE_MID
            elif ch == "▓":
                col = C_ICE_MID
            elif ch == "▒":
                col = C_ICE_LIGHT if shimmer < 2 else C_ICE_DEEP
            else:
                col = C_SNOW if shimmer == 2 else C_ICE_LIGHT
            canvas.put(x, y, ch, col)

    # Rocky sides flanking the waterfall base
    canvas.put_art(2, 11, "▄", C_CLIFF_MID)
    canvas.put_art(10, 11, "▄", C_CLIFF_MID)
    canvas.put_art(1, 12, "▄█", C_CLIFF_DARK)
    canvas.put_art(10, 12, "█▄", C_CLIFF_DARK)

    # Frozen plunge pool & icy mist
    canvas.put_art(0, 13, "░▒▓███████▓▒░", C_ICE_LIGHT)
    pool_chars = "░≈≈≈≈≈≈≈≈≈≈≈≈░≈≈≈≈≈≈≈≈≈≈░"
    for dx, ch in enumerate(pool_chars):
        shimmer = (tick + dx) % 7
        col = C_ICE_GLINT if (ch == "≈" and shimmer == 0) else C_ICE_MID
        if ch == "░":
            col = C_SNOW_DIM
        canvas.put(dx, 14, ch, col)


def draw_lantern(canvas: Canvas, tick: int) -> None:
    """Draw a warm glowing lantern hanging from a wooden post beside the fox."""
    # Wooden post & arm
    canvas.put_art(29, 5, "┌───┐", C_WOOD)
    canvas.put(29, 6, "│", C_WOOD)
    canvas.put(29, 7, "│", C_WOOD)
    canvas.put(29, 8, "│", C_WOOD)
    canvas.put(29, 9, "│", C_WOOD)
    canvas.put(29, 10, "│", C_WOOD)
    canvas.put(29, 11, "│", C_WOOD)
    canvas.put(29, 12, "│", C_WOOD)
    canvas.put(29, 13, "│", C_WOOD)
    canvas.put_art(28, 14, "▄┴▄", C_WOOD)

    # Hanging lantern
    glow_bright = (tick % 6) < 4
    flame_col = C_LANTERN_GLOW_1 if glow_bright else C_LANTERN_GLOW_2
    flame_ch = "*" if glow_bright else "+"

    canvas.put(33, 6, "╷", C_LANTERN_FRAME)
    canvas.put_art(32, 7, "┌─┐", C_LANTERN_FRAME)
    canvas.put(32, 8, "│", C_LANTERN_FRAME)
    canvas.put(33, 8, flame_ch, flame_col)
    canvas.put(34, 8, "│", C_LANTERN_FRAME)
    canvas.put_art(32, 9, "└─┘", C_LANTERN_FRAME)

    # Soft golden glow around the lantern
    if glow_bright:
        canvas.put(31, 8, "·", C_LANTERN_GLOW_2)
        canvas.put(35, 8, "·", C_LANTERN_GLOW_2)
        canvas.put(33, 10, "·", C_LANTERN_GLOW_2)


def draw_fox_and_book(canvas: Canvas, tick: int) -> None:
    """Draw the cozy fox reading an open book on a snowy bank."""
    # Snowy bank / log base (row 14 & 15)
    canvas.put_art(25, 14, "▄▄▄", C_SNOW)
    canvas.put_art(31, 14, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", C_SNOW_DIM)
    canvas.put_art(34, 14, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", C_SNOW)
    canvas.put_art(0, 15, "▀░░░░░░░░░░░░▀────────────▀▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▀", C_SNOW_DIM)
    canvas.put_art(14, 15, "────────────", C_ICE_DEEP)

    # Fox ears (row 7)
    canvas.put_art(43, 7, "/\\", C_FOX_EAR)
    canvas.put_art(46, 7, "/\\", C_FOX_EAR)

    # Fox head (rows 8-9)
    canvas.put_art(42, 8, "/▓", C_FOX_FUR)
    canvas.put(44, 8, "█", C_FOX_DARK)
    canvas.put(45, 8, "V", C_FOX_FUR)
    canvas.put(46, 8, "█", C_FOX_DARK)
    canvas.put_art(47, 8, "▓\\", C_FOX_FUR)

    # Blinking eye every ~24 ticks
    blinking = (tick % 24) in (22, 23)
    eye_ch = "-" if blinking else "o"
    canvas.put(40, 9, "•", C_FOX_NOSE)
    canvas.put(41, 9, "<", C_FOX_WHITE)
    canvas.put(42, 9, "▄", C_FOX_WHITE)
    canvas.put(43, 9, "█", C_FOX_FUR)
    canvas.put(44, 9, eye_ch, C_FOX_EYE)
    canvas.put(45, 9, "▓", C_FOX_FUR)
    canvas.put(46, 9, "▓", C_FOX_FUR)
    canvas.put(47, 9, "█", C_FOX_FUR)
    canvas.put(48, 9, ")", C_FOX_DARK)

    # Fox neck & white chest bib (row 10)
    canvas.put(42, 10, "\\", C_FOX_WHITE)
    canvas.put_art(43, 10, "▓▓", C_FOX_WHITE)
    canvas.put_art(45, 10, "▓▓▓", C_FOX_FUR)
    canvas.put(48, 10, "/", C_FOX_DARK)

    # Fox body & paws (rows 11-13)
    canvas.put_art(43, 11, "▓▓▓▓\\", C_FOX_FUR)
    canvas.put_art(43, 12, "▓▓▓▓▓\\", C_FOX_FUR)
    canvas.put_art(43, 13, "▓▓▓▓▓▓\\", C_FOX_FUR)

    # Fluffy tail curling up on the right, with gentle sway
    tail_bob = (tick // 5) % 2
    if tail_bob == 0:
        canvas.put_art(52, 11, "_.-~-.", C_FOX_FUR)
        canvas.put_art(51, 12, "/▓▓▓▓▓", C_FOX_FUR)
        canvas.put_art(57, 12, "▒\\", C_FOX_WHITE)
        canvas.put_art(50, 13, "/▓▓▓▓", C_FOX_FUR)
        canvas.put_art(55, 13, "▒▒▒)", C_FOX_WHITE)
    else:
        canvas.put_art(53, 11, "_.-~-.", C_FOX_FUR)
        canvas.put_art(51, 12, "/▓▓▓▓▓", C_FOX_FUR)
        canvas.put_art(57, 12, "░░\\", C_FOX_WHITE)
        canvas.put_art(50, 13, "/▓▓▓▓", C_FOX_FUR)
        canvas.put_art(55, 13, "▒▒▒)", C_FOX_WHITE)

    # Open book held in paws (cols 35..41, rows 11..13)
    canvas.put_art(35, 11, "╔══╦══╗", C_BOOK_COVER)
    canvas.put(35, 12, "║", C_BOOK_COVER)
    canvas.put_art(36, 12, "~~", C_BOOK_PAGE)
    canvas.put(38, 12, "║", C_BOOK_COVER)
    canvas.put_art(39, 12, "~~", C_BOOK_PAGE)
    canvas.put(41, 12, "║", C_BOOK_COVER)
    canvas.put_art(35, 13, "╚══╩══╝", C_BOOK_COVER)

    # Page turn animation every ~30 ticks
    page_phase = tick % 30
    if page_phase == 27:
        canvas.put(40, 11, "╱", C_BOOK_PAGE)
        canvas.put(39, 12, "╱", C_BOOK_PAGE)
    elif page_phase == 28:
        canvas.put(38, 11, "│", C_BOOK_PAGE)
        canvas.put(38, 12, "│", C_BOOK_PAGE)
    elif page_phase == 29:
        canvas.put(36, 11, "╲", C_BOOK_PAGE)
        canvas.put(37, 12, "╲", C_BOOK_PAGE)


def draw_snowfall(canvas: Canvas, tick: int) -> None:
    """Overlay gentle falling snow in open sky/background cells."""
    for x0, y0, speed_div, glyph in SNOWFLAKES:
        y = (y0 + (tick // speed_div)) % (HEIGHT - 3)
        sway = ((tick + x0) // 4) % 3 - 1
        x = (x0 + sway) % WIDTH
        # Only draw snow on empty background cells so foreground stays crisp
        if canvas.chars[y][x] == " ":
            canvas.put(x, y, glyph, C_SNOW)


def draw_footer(canvas: Canvas, once: bool) -> None:
    """Draw a quiet winter caption along the bottom rows."""
    canvas.put_art(4, 16, "~  a fox reading a book by a frozen waterfall  ~", C_ICE_LIGHT)
    if not once:
        canvas.put_art(22, 17, "[Ctrl+C to exit]", C_CAPTION)
    else:
        canvas.put_art(17, 17, "·  winter tales in the snow  ·", C_CAPTION)


def render_frame(tick: int = 0, once: bool = False) -> list[str]:
    """Build and render one 60x18 frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky(canvas, tick)
    draw_pines(canvas)
    draw_waterfall(canvas, tick)
    draw_fox_and_book(canvas, tick)
    draw_lantern(canvas, tick)
    draw_snowfall(canvas, tick)
    draw_footer(canvas, once=once)
    return canvas.render()


def run_once() -> None:
    """Print one finished picture in colour and exit."""
    lines = render_frame(tick=0, once=True)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 6.0) -> None:
    """Run the 60x18 animation loop until Ctrl+C."""
    delay = 1.0 / fps
    tick = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            lines = render_frame(tick=tick, once=False)
            sys.stdout.write(HOME_CURSOR + "\n".join(lines))
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A fox reading a book by a frozen waterfall."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0

    def handle_sigint(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, handle_sigint)
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
