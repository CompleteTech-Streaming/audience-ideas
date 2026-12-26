#!/usr/bin/env python3
"""A fox reading a book by a frozen waterfall - terminal animation."""

from __future__ import annotations

import argparse
import math
import random
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI escape helpers (256-color + standard attributes)
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME = "\033[H"
CLEAR = "\033[2J\033[H"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def fg(code: int) -> str:
    """Return 256-color foreground ANSI sequence."""
    return f"\033[38;5;{code}m"


# Color palette
C_SKY = fg(24)         # muted night blue
C_STAR = fg(229)       # pale starlight
C_MOON = fg(222)       # warm moon yellow
C_PINE = fg(22)        # dark evergreen
C_PINE_SNOW = fg(195)  # snow on pines
C_CLIFF = fg(240)      # dark rock
C_CLIFF_HI = fg(245)   # lighter rock
C_ICE_DARK = fg(31)    # deep glacial blue
C_ICE_MID = fg(45)     # bright cyan ice
C_ICE_LIGHT = fg(159)  # pale ice
C_ICE_WHITE = fg(231)  # crisp snow/ice highlight
C_FOX = fg(208)        # warm fox orange
C_FOX_DARK = fg(166)   # deeper russet
C_FOX_EAR = fg(52)     # dark ear/nose/paw accent
C_FOX_WHITE = fg(255)  # white cheeks & tail tip
C_BOOK_COVER = fg(94)  # leather brown cover
C_BOOK_PAGE = fg(230)  # cream paper
C_BOOK_INK = fg(239)   # tiny text lines
C_LANTERN = fg(220)    # warm lantern glow
C_GLOW = fg(214)       # amber light
C_LOG = fg(94)         # mossy/wooden log
C_SNOW = fg(254)       # snowbank white
C_SNOW_SHADE = fg(153) # cool snow shadow
C_MIST = fg(117)       # waterfall mist
C_TEXT = fg(248)       # subtle caption


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences to measure visible length."""
    return ANSI_RE.sub("", text)


class Canvas:
    """Fixed-size 60x18 character + color grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def draw_text(self, x: int, y: int, text: str, color: str = "", skip_spaces: bool = False) -> None:
        """Draw a string starting at (x, y)."""
        for i, ch in enumerate(text):
            if skip_spaces and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the canvas to an ANSI-colored string of HEIGHT lines."""
        lines: list[str] = []
        for y in range(self.height):
            row_parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != current_color:
                    if col == "":
                        row_parts.append(RESET)
                    else:
                        row_parts.append(col)
                    current_color = col
                row_parts.append(ch)
            if current_color:
                row_parts.append(RESET)
            lines.append("".join(row_parts))
        return "\n".join(lines)


class SnowFlake:
    """A single falling snowflake."""

    def __init__(self, rng: random.Random) -> None:
        self.x = rng.uniform(0, WIDTH - 1)
        self.y = rng.uniform(0, HEIGHT - 3)
        self.speed = rng.uniform(0.22, 0.45)
        self.drift = rng.uniform(-0.12, 0.12)
        self.phase = rng.uniform(0, math.tau)
        self.char = rng.choice(["*", "·", ".", "+"])

    def step(self, tick: int) -> None:
        self.y += self.speed
        self.x += self.drift + 0.08 * math.sin(tick * 0.15 + self.phase)
        if self.y >= HEIGHT - 2:
            self.y = 0.0
            self.x = (self.x + 17) % WIDTH
        if self.x < 0:
            self.x += WIDTH
        elif self.x >= WIDTH:
            self.x -= WIDTH


def draw_sky_and_moon(canvas: Canvas, tick: int) -> None:
    """Draw night sky stars and crescent moon."""
    stars = [
        (3, 1, "*"), (9, 2, "·"), (15, 0, "+"), (22, 1, "·"),
        (28, 2, "*"), (33, 0, "·"), (5, 3, "."), (19, 3, "·"),
    ]
    for idx, (sx, sy, ch) in enumerate(stars):
        twinkle = (tick + idx * 3) % 10
        if twinkle == 0:
            glyph, col = "✦", C_ICE_WHITE
        elif twinkle < 5:
            glyph, col = ch, C_STAR
        else:
            glyph, col = "·", C_SKY
        canvas.put(sx, sy, glyph, col)

    # Crescent moon in upper left-center
    canvas.draw_text(12, 1, "╭─", C_MOON)
    canvas.draw_text(11, 2, "( ", C_MOON)
    canvas.draw_text(12, 3, "╰─", C_MOON)


def draw_pines(canvas: Canvas) -> None:
    """Draw snow-dusted pine trees on the left edge."""
    left_tree = [
        (2, 5, "^", C_PINE_SNOW),
        (1, 6, "/^\\", C_PINE),
        (1, 7, "/▓\\", C_PINE),
        (0, 8, "/▓▓▓\\", C_PINE),
        (0, 9, "/░▓░\\", C_PINE_SNOW),
        (2, 10, "│", C_LOG),
    ]
    for x, y, txt, col in left_tree:
        canvas.draw_text(x, y, txt, col)

    # Background small pine behind fox
    canvas.put(7, 6, "^", C_PINE_SNOW)
    canvas.draw_text(6, 7, "/▓\\", C_PINE)
    canvas.draw_text(6, 8, "/░\\", C_PINE_SNOW)


def draw_waterfall(canvas: Canvas, tick: int) -> None:
    """Draw the rocky cliff and frozen waterfall on the right."""
    # Cliff top & snow cap (rows 1..3, cols 35..58)
    canvas.draw_text(37, 1, "▄▄████████████████████▄", C_ICE_WHITE)
    canvas.draw_text(35, 2, "▄▓▓▓▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▓▓▓", C_CLIFF)
    canvas.draw_text(35, 3, "▐▓▒", C_CLIFF_HI)
    canvas.draw_text(56, 3, "▒▓▌", C_CLIFF_HI)

    # Icicles hanging from the top ledge (cols 38..55)
    icicle_row = "▼│▼║▼│▼║▼│▼║▼│▼║▼│"
    canvas.draw_text(38, 3, icicle_row, C_ICE_LIGHT)

    # Cliff side walls & frozen cascade (rows 4..13, cols 37..55 = 19 chars)
    cascade_rows = [
        "░║│░▒▓║│▒░║│▓▒░║│░▒",
        "▒│║▒▓█║│░▒│║▒█▓║│▒░",
        "░║│▓█▒│║▒░║│▓█▒│║░▒",
        "▼│║░▒▓║│▓▒│║░▒▓║│▼░",
        "░║│▒█▓│║░▒║│▒█▓│║░▒",
        "▒│║▓▒░║│▒▓│║▓▒░║│▒░",
        "░║│░▓▒│║▓░║│░▓▒│║░▼",
        "▼│║▒░▓║│░▒│║▒░▓║│▒░",
        "░║│▓▒░│║▒▓║│▓▒░│║░▒",
        "▒│║░▒▓║│▓░│║░▒▓║│▒░",
    ]

    for i, row_str in enumerate(cascade_rows):
        y = 4 + i
        # Left & right rock edges
        canvas.draw_text(35, y, "▐▓", C_CLIFF)
        canvas.draw_text(56, y, "▓▌", C_CLIFF)

        # Frozen water columns with subtle animated ice glint
        for j, ch in enumerate(row_str):
            x = 37 + j
            shimmer = (x + y - tick // 2) % 11 == 0
            if shimmer:
                col = C_ICE_WHITE
                glyph = "✦" if (x + y + tick) % 19 == 0 else ch
            elif ch == "▼":
                col = C_ICE_WHITE
                glyph = ch
            elif ch in ("█", "▓"):
                col = C_ICE_DARK
                glyph = ch
            elif ch in ("║", "│"):
                col = C_ICE_MID
                glyph = ch
            else:
                col = C_ICE_LIGHT
                glyph = ch
            canvas.put(x, y, glyph, col)

    # Frozen plunge pool & mist at base (rows 14..15)
    canvas.draw_text(34, 14, "▄▓", C_CLIFF)
    mist_chars = ["~", "≈", "░", "═", "·"]
    for x in range(36, 56):
        idx = (x + tick // 3) % len(mist_chars)
        ch = mist_chars[idx]
        col = C_ICE_WHITE if (x + tick) % 7 == 0 else (C_MIST if ch in ("~", "·") else C_ICE_MID)
        canvas.put(x, 14, ch, col)
    canvas.draw_text(56, 14, "▓▄", C_CLIFF)
    canvas.draw_text(35, 15, "▀═════════════════════▀", C_ICE_DARK)


def draw_lantern(canvas: Canvas, tick: int) -> None:
    """Draw a warm glowing lantern next to the fox."""
    lx, ly = 30, 11
    flicker = (tick // 2) % 3
    flame = "✦" if flicker == 0 else ("*" if flicker == 1 else "✧")
    canvas.draw_text(lx, ly, "╭─╮", C_CLIFF_HI)
    canvas.draw_text(lx, ly + 1, "│", C_CLIFF_HI)
    canvas.put(lx + 1, ly + 1, flame, C_LANTERN)
    canvas.draw_text(lx + 2, ly + 1, "│", C_CLIFF_HI)
    canvas.draw_text(lx, ly + 2, "╰─╯", C_CLIFF_HI)

    # Warm glow motes around lantern
    if tick % 4 < 2:
        canvas.put(lx - 1, ly + 1, "·", C_GLOW)
        canvas.put(lx + 3, ly, "·", C_GLOW)
    else:
        canvas.put(lx + 3, ly + 1, "·", C_GLOW)


def draw_fox_and_book(canvas: Canvas, tick: int) -> None:
    """Draw the cozy fox sitting on a snowy log reading an open book."""
    # Log / snow-dusted seat (row 14)
    canvas.draw_text(10, 14, "╭═══════════════════╮", C_LOG)
    canvas.draw_text(11, 14, "▀▀", C_SNOW, skip_spaces=True)

    # Fox ears (row 7) aligned above /█\_/█\ at cols 13..19
    canvas.draw_text(14, 7, "▲", C_FOX_EAR)
    canvas.draw_text(18, 7, "▲", C_FOX_EAR)

    # Fox head (rows 8..10)
    canvas.draw_text(13, 8, "/█\\_/█\\", C_FOX)
    # Blinking eyes every ~32 frames
    blinking = (tick % 32) in (28, 29)
    eye = "-" if blinking else "•"
    canvas.draw_text(13, 9, "│", C_FOX)
    canvas.put(14, 9, eye, C_FOX_EAR)
    canvas.draw_text(15, 9, "███", C_FOX)
    canvas.put(18, 9, eye, C_FOX_EAR)
    canvas.draw_text(19, 9, "│", C_FOX)

    # White cheeks & dark nose (row 10)
    canvas.draw_text(13, 10, "╰", C_FOX_WHITE)
    canvas.draw_text(14, 10, "▀", C_FOX_WHITE)
    canvas.draw_text(15, 10, "▄", C_FOX)
    canvas.put(16, 10, "▼", C_FOX_EAR)
    canvas.draw_text(17, 10, "▄", C_FOX)
    canvas.draw_text(18, 10, "▀", C_FOX_WHITE)
    canvas.draw_text(19, 10, "╯", C_FOX_WHITE)

    # Fox body & paws (rows 11..13)
    canvas.draw_text(13, 11, "╭█████╮", C_FOX)
    canvas.draw_text(15, 11, "░▒░", C_FOX_WHITE)
    canvas.draw_text(12, 12, "╭███████╮", C_FOX)
    canvas.draw_text(15, 12, "░▒░", C_FOX_WHITE)
    canvas.draw_text(12, 13, "╰██", C_FOX_DARK)
    canvas.draw_text(15, 13, "▀", C_FOX_EAR)
    canvas.draw_text(18, 13, "▀", C_FOX_EAR)
    canvas.draw_text(19, 13, "██╯", C_FOX_DARK)

    # Fluffy curled tail on the left with white tip
    canvas.draw_text(7, 11, "✦▀", C_FOX_WHITE)
    canvas.draw_text(8, 12, "╭─╮", C_FOX)
    canvas.draw_text(7, 13, "╭╯███", C_FOX)

    # Open book held in front / on lap (cols 21..29, rows 11..13)
    turning = (tick % 40) in (36, 37)
    canvas.draw_text(21, 11, "╭───┬───╮", C_BOOK_PAGE)
    if turning:
        canvas.draw_text(21, 12, "│══╱│═══│", C_BOOK_PAGE)
        canvas.draw_text(22, 12, "══", C_BOOK_INK)
        canvas.put(24, 12, "╱", C_BOOK_PAGE)
        canvas.draw_text(26, 12, "═══", C_BOOK_INK)
    else:
        canvas.draw_text(21, 12, "│───│───│", C_BOOK_PAGE)
        canvas.draw_text(22, 12, "───", C_BOOK_INK)
        canvas.draw_text(26, 12, "───", C_BOOK_INK)
    canvas.draw_text(21, 13, "╰───┴───╯", C_BOOK_COVER)


def draw_ground(canvas: Canvas) -> None:
    """Draw snowy ground and subtle winter footer."""
    snow_row_15 = "▄█▀▀█▄▄▄▄▄█▀▀█▄▄▄▄▄▄▄▄█▀▀█▄▄▄▄▄▄▄▄"
    canvas.draw_text(0, 15, snow_row_15, C_SNOW)
    canvas.draw_text(0, 16, "░" * WIDTH, C_SNOW_SHADE)
    canvas.draw_text(3, 16, "~~~", C_SNOW)
    canvas.draw_text(24, 16, "~~~~", C_SNOW)
    canvas.draw_text(44, 16, "~~~~~~", C_ICE_LIGHT)

    caption = " ~ a quiet winter tale by the frozen falls ~ "
    pad = (WIDTH - len(caption)) // 2
    canvas.draw_text(pad, 17, caption, C_TEXT)


def render_frame(tick: int = 0, snowflakes: list[SnowFlake] | None = None) -> str:
    """Build and render a complete 60x18 frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_moon(canvas, tick)
    draw_pines(canvas)
    draw_waterfall(canvas, tick)
    draw_ground(canvas)
    draw_lantern(canvas, tick)
    draw_fox_and_book(canvas, tick)

    if snowflakes:
        for flake in snowflakes:
            fx = int(round(flake.x))
            fy = int(round(flake.y))
            if 0 <= fx < WIDTH and 0 <= fy < HEIGHT - 2:
                # Only place snow on empty sky/background cells so the fox & book stay crisp
                if canvas.chars[fy][fx] == " ":
                    canvas.put(fx, fy, flake.char, C_SNOW)

    return canvas.render()


def run_once() -> None:
    """Print one finished color frame and exit."""
    rng = random.Random(24)
    flakes = [SnowFlake(rng) for _ in range(14)]
    print(render_frame(tick=0, snowflakes=flakes))


def run_animation(fps: float = 8.0, max_frames: int | None = None) -> None:
    """Run the terminal animation loop until Ctrl+C (or max_frames)."""
    rng = random.Random(24)
    flakes = [SnowFlake(rng) for _ in range(16)]
    delay = 1.0 / max(fps, 1.0)
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.signal(signal.SIGINT, handle_sigint)
    sys.stdout.write(HIDE_CURSOR + CLEAR)
    sys.stdout.flush()

    tick = 0
    try:
        while not stop:
            frame = render_frame(tick=tick, snowflakes=flakes)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            if max_frames is not None and tick >= max_frames:
                break
            for flake in flakes:
                flake.step(tick)
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A fox reading a book by a frozen waterfall."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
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
