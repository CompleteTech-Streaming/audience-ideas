#!/usr/bin/env python3
"""A tall shelf where toys wave good night — Inside Santa's workshop."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 18

# ANSI SGR color codes (foreground)
RESET = "\x1b[0m"
DIM = "\x1b[2m"
BOLD = "\x1b[1m"

RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
CYAN = "\x1b[36m"
WHITE = "\x1b[37m"

BRIGHT_RED = "\x1b[91m"
BRIGHT_GREEN = "\x1b[92m"
BRIGHT_YELLOW = "\x1b[93m"
BRIGHT_BLUE = "\x1b[94m"
BRIGHT_MAGENTA = "\x1b[95m"
BRIGHT_CYAN = "\x1b[96m"
BRIGHT_WHITE = "\x1b[97m"

WOOD = YELLOW
WOOD_BRIGHT = BRIGHT_YELLOW
WINDOW_FRAME = CYAN
STAR_COLOR = BRIGHT_YELLOW
MOON_COLOR = BRIGHT_WHITE


class ToySpec(NamedTuple):
    """Describes a toy on the shelf with resting and waving sprites."""

    name: str
    x: int
    y: int
    color: str
    rest_rows: tuple[str, str, str]
    wave_rows: tuple[str, str, str]
    sleepy_rows: tuple[str, str, str]
    phase: int


TOYS: tuple[ToySpec, ...] = (
    # Top shelf (y = 2..4)
    ToySpec(
        name="Teddy Bear",
        x=13,
        y=2,
        color=BRIGHT_YELLOW,
        rest_rows=(
            "  (o.o)  ",
            " /(   )\\ ",
            "  d   b  ",
        ),
        wave_rows=(
            "~/(o.o)  ",
            "  (   )\\ ",
            "  d   b  ",
        ),
        sleepy_rows=(
            "  (-.-)  ",
            " /(   )\\ ",
            "  d   b  ",
        ),
        phase=0,
    ),
    ToySpec(
        name="Tin Robot",
        x=25,
        y=2,
        color=BRIGHT_CYAN,
        rest_rows=(
            "  [o_o]  ",
            " /|___|\\",
            "  d   b  ",
        ),
        wave_rows=(
            "  [o_o]/~",
            " /|___|  ",
            "  d   b  ",
        ),
        sleepy_rows=(
            "  [-_-]  ",
            " /|___|\\",
            "  d   b  ",
        ),
        phase=5,
    ),
    ToySpec(
        name="Plush Bunny",
        x=37,
        y=2,
        color=BRIGHT_MAGENTA,
        rest_rows=(
            "  (\\_/)  ",
            "  (o.o)  ",
            "  (> <)  ",
        ),
        wave_rows=(
            "  (\\_/)~ ",
            " ~(o.o)/ ",
            "  (> <)  ",
        ),
        sleepy_rows=(
            "  (\\_/)  ",
            "  (-.-)  ",
            "  (> <)  ",
        ),
        phase=2,
    ),
    # Middle shelf (y = 6..8)
    ToySpec(
        name="Toy Soldier",
        x=13,
        y=6,
        color=BRIGHT_RED,
        rest_rows=(
            "   ┌─┐   ",
            "  (o_o)  ",
            " /|═#═|\\ ",
        ),
        wave_rows=(
            "   ┌─┐ /~",
            "  (o_o)/ ",
            " /|═#═|  ",
        ),
        sleepy_rows=(
            "   ┌─┐   ",
            "  (-_-)  ",
            " /|═#═|\\ ",
        ),
        phase=6,
    ),
    ToySpec(
        name="Snowman",
        x=25,
        y=6,
        color=BRIGHT_WHITE,
        rest_rows=(
            "   _▄_   ",
            "  (o◡o)  ",
            " /( : )\\ ",
        ),
        wave_rows=(
            " ~\\_▄_   ",
            "  (o◡o)  ",
            "  ( : )\\ ",
        ),
        sleepy_rows=(
            "   _▄_   ",
            "  (-◡-)  ",
            " /( : )\\ ",
        ),
        phase=1,
    ),
    ToySpec(
        name="Toy Duck",
        x=37,
        y=6,
        color=YELLOW,
        rest_rows=(
            "   (o>   ",
            "  /( )\\  ",
            "   ^ ^   ",
        ),
        wave_rows=(
            "   (o>/~ ",
            "  /( )/  ",
            "   ^ ^   ",
        ),
        sleepy_rows=(
            "   (->   ",
            "  /( )\\  ",
            "   ^ ^   ",
        ),
        phase=4,
    ),
    # Bottom shelf (y = 10..12)
    ToySpec(
        name="Sleepy Kitty",
        x=13,
        y=10,
        color=BRIGHT_WHITE,
        rest_rows=(
            "  /\\_/\\  ",
            " ( o.o ) ",
            "  > ^ <  ",
        ),
        wave_rows=(
            "  /\\_/\\~ ",
            " ( o.o)/ ",
            "  > ^ <  ",
        ),
        sleepy_rows=(
            "  /\\_/\\  ",
            " ( -.- ) ",
            "  > ^ <  ",
        ),
        phase=3,
    ),
    ToySpec(
        name="Toy Train",
        x=25,
        y=10,
        color=BRIGHT_GREEN,
        rest_rows=(
            "    o  _ ",
            "  o┌┴┐┌┴┐",
            "  └┴o┴┴o┘",
        ),
        wave_rows=(
            " ~  o  _ ",
            " \\o┌┴┐┌┴┐",
            "  └┴o┴┴o┘",
        ),
        sleepy_rows=(
            "       _ ",
            "  z┌┴┐┌┴┐",
            "  └┴o┴┴o┘",
        ),
        phase=7,
    ),
    ToySpec(
        name="Elf Doll",
        x=37,
        y=10,
        color=BRIGHT_GREEN,
        rest_rows=(
            "   /^\\   ",
            "  (^u^)  ",
            " /|___|\\ ",
        ),
        wave_rows=(
            " ~ /^\\ / ",
            "  (^u^)/ ",
            " /|___|  ",
        ),
        sleepy_rows=(
            "   /^\\   ",
            "  (-u-)  ",
            " /|___|\\ ",
        ),
        phase=0,
    ),
)

LIGHT_COLORS = (BRIGHT_RED, BRIGHT_GREEN, BRIGHT_YELLOW, BRIGHT_CYAN, BRIGHT_MAGENTA)


class Canvas:
    """Fixed-size character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw text at (x, y), clipping to canvas bounds."""
        if y < 0 or y >= self.height:
            return
        for idx, ch in enumerate(text):
            cx = x + idx
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def render(self) -> list[str]:
        """Render each row into an ANSI-colored string (<= width visible chars)."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            # Trim trailing spaces for cleaner output while preserving <= width
            last = self.width - 1
            while last >= 0 and row_chars[last] == " " and row_colors[last] == "":
                last -= 1
            if last < 0:
                lines.append("")
                continue

            parts: list[str] = []
            cur_color = ""
            for x in range(last + 1):
                col = row_colors[x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(row_chars[x])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def draw_window(canvas: Canvas, frame: int) -> None:
    """Draw the moonlit workshop window on the left."""
    canvas.put(1, 0, "┌────────┐", WINDOW_FRAME)
    canvas.put(1, 1, "│        │", WINDOW_FRAME)
    canvas.put(1, 2, "│        │", WINDOW_FRAME)
    canvas.put(1, 3, "├────────┤", WINDOW_FRAME)
    canvas.put(1, 4, "│        │", WINDOW_FRAME)
    canvas.put(1, 5, "│        │", WINDOW_FRAME)
    canvas.put(1, 6, "└────────┘", WINDOW_FRAME)

    # Crescent moon
    canvas.put(7, 1, "☾", MOON_COLOR)

    # Twinkling stars
    twinkle = frame % 4
    s1 = "*" if twinkle in (0, 1) else "+"
    s2 = "." if twinkle in (1, 2) else "*"
    s3 = "+" if twinkle in (2, 3) else "."
    canvas.put(3, 1, s1, STAR_COLOR)
    canvas.put(5, 2, s2, STAR_COLOR)
    canvas.put(3, 4, s3, STAR_COLOR)
    canvas.put(8, 4, s1, STAR_COLOR)
    canvas.put(5, 5, s2, STAR_COLOR)


def draw_candle(canvas: Canvas, frame: int) -> None:
    """Draw a warm flickering candle on a small wooden stand."""
    flame = ("*", "^", "*", "+")[frame % 4]
    flame_col = BRIGHT_YELLOW if frame % 2 == 0 else BRIGHT_RED
    canvas.put(5, 10, flame, flame_col)
    canvas.put(4, 11, "┌┴┐", BRIGHT_WHITE)
    canvas.put(4, 12, "│ │", WHITE)
    canvas.put(3, 13, "┌┴─┴┐", WOOD)
    canvas.put(3, 14, "│   │", WOOD)
    canvas.put(2, 15, "▄┴───┴▄", WOOD)


def draw_ladder_and_gifts(canvas: Canvas, frame: int) -> None:
    """Draw a tall stepladder and wrapped gifts on the right."""
    # Hanging bell / ornament at top right
    bell_col = BRIGHT_YELLOW if frame % 2 == 0 else YELLOW
    canvas.put(53, 1, "|", WOOD)
    canvas.put(52, 2, "▄█▄", bell_col)

    # Tall stepladder leaning near the shelf
    canvas.put(51, 4, "│   │", WOOD)
    for y in range(5, 15):
        if y % 2 == 1:
            canvas.put(51, y, "├───┤", WOOD)
        else:
            canvas.put(51, y, "│   │", WOOD)
    canvas.put(51, 15, "┴   ┴", WOOD)

    # Small wrapped gift at the foot of the ladder
    canvas.put(57, 13, "v", BRIGHT_GREEN)
    canvas.put(56, 14, "┌┬┐", BRIGHT_RED)
    canvas.put(56, 15, "└┴┘", BRIGHT_RED)


def draw_shelf(canvas: Canvas, frame: int) -> None:
    """Draw the tall wooden shelf and festive fairy lights."""
    # Fairy lights along the top cornice
    for idx, x in enumerate(range(13, 47, 3)):
        color = LIGHT_COLORS[(idx + frame) % len(LIGHT_COLORS)]
        bulb = "o" if (idx + frame) % 2 == 0 else "*"
        canvas.put(x, 0, bulb, color)

    canvas.put(11, 1, "╔════════════════════════════════════╗", WOOD_BRIGHT)
    for y in (2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15):
        canvas.put(11, y, "║", WOOD_BRIGHT)
        canvas.put(48, y, "║", WOOD_BRIGHT)

    for plank_y in (5, 9, 13):
        canvas.put(11, plank_y, "╠════════════════════════════════════╣", WOOD_BRIGHT)

    # Under-shelf storage drawers
    canvas.put(14, 14, "┌────────────┐", WOOD)
    canvas.put(14, 15, "└─────()─────┘", WOOD)
    canvas.put(32, 14, "┌────────────┐", WOOD)
    canvas.put(32, 15, "└─────()─────┘", WOOD)

    canvas.put(11, 16, "╚════════════════════════════════════╝", WOOD_BRIGHT)


def toy_state(toy: ToySpec, frame: int) -> str:
    """Return 'wave', 'sleepy', or 'rest' for a toy on the given frame."""
    cycle = (frame + toy.phase) % 10
    if cycle in (0, 1, 2, 3):
        return "wave"
    if cycle == 7:
        return "sleepy"
    return "rest"


def draw_toys(canvas: Canvas, frame: int) -> None:
    """Draw all 9 toys on the tall shelf with staggered waving."""
    for toy in TOYS:
        state = toy_state(toy, frame)
        if state == "wave":
            rows = toy.wave_rows
        elif state == "sleepy":
            rows = toy.sleepy_rows
        else:
            rows = toy.rest_rows

        for dy, row_text in enumerate(rows):
            canvas.put(toy.x, toy.y + dy, row_text, toy.color)


def draw_sleepy_notes(canvas: Canvas, frame: int) -> None:
    """Draw floating 'z' and goodnight banner on the workshop floor."""
    # Gentle floating 'z' / 'Z' near the top right of the shelf
    z_positions = ((49, 4, "z"), (50, 3, "Z"), (51, 2, "z"))
    active = frame % 3
    x, y, ch = z_positions[active]
    canvas.put(x, y, ch, BRIGHT_CYAN)

    # Workshop floor line & caption on row 17
    canvas.put(0, 17, "  ~  Good night, little toys!  ~", BRIGHT_YELLOW)
    canvas.put(41, 17, "(Ctrl+C to sleep)", DIM + WHITE)


def build_frame(frame: int) -> list[str]:
    """Build one complete 60x18 frame as a list of ANSI-colored lines."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_window(canvas, frame)
    draw_candle(canvas, frame)
    draw_ladder_and_gifts(canvas, frame)
    draw_shelf(canvas, frame)
    draw_toys(canvas, frame)
    draw_sleepy_notes(canvas, frame)
    return canvas.render()


def run_once(frame: int = 0) -> None:
    """Print one finished 60x18 color frame and exit."""
    for line in build_frame(frame):
        sys.stdout.write(line + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 4.0) -> int:
    """Run the endless animation until Ctrl+C / SIGINT / SIGTERM."""
    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    delay = 1.0 / fps
    frame = 0
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()

    try:
        while running:
            lines = build_frame(frame)
            sys.stdout.write("\x1b[H" + "\n".join(line + "\x1b[K" for line in lines) + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h" + RESET + "\nGood night!\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(
        description="A tall shelf where toys wave good night."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 color picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the tall shelf good-night scene."""
    args = parse_args(argv)
    if args.once:
        run_once(frame=0)
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
