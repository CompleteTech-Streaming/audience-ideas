"""Animated toy shop window with a moving train and spinning tops."""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
INNER_LEFT = 1
INNER_RIGHT = WIDTH - 2
INNER_WIDTH = INNER_RIGHT - INNER_LEFT + 1  # 58 columns

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Standard and bright ANSI foreground colors
BLACK = "\033[30m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

BRIGHT_BLACK = "\033[90m"
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

DEFAULT_ONCE_FRAME = 47
FRAME_DELAY = 0.10


@dataclass
class Cell:
    """Single terminal cell with a character and ANSI color prefix."""

    char: str = " "
    color: str = ""


class Canvas:
    """Fixed-size 60x18 character grid with ANSI color support."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(width)] for _ in range(height)
        ]

    def put(
        self,
        x: int,
        y: int,
        char: str,
        color: str = "",
        *,
        clip_inner: bool = False,
    ) -> None:
        """Place a single character at (x, y) if within bounds."""
        if y < 0 or y >= self.height:
            return
        min_x = INNER_LEFT if clip_inner else 0
        max_x = INNER_RIGHT if clip_inner else self.width - 1
        if x < min_x or x > max_x:
            return
        self.grid[y][x] = Cell(char=char, color=color)

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        color: str = "",
        *,
        clip_inner: bool = False,
        transparent_space: bool = False,
    ) -> None:
        """Draw a string horizontally starting at (x, y)."""
        for idx, ch in enumerate(text):
            if transparent_space and ch == " ":
                continue
            self.put(x + idx, y, ch, color, clip_inner=clip_inner)

    def render(self) -> str:
        """Render the grid into ANSI-colored lines."""
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            current_color = ""
            for cell in row:
                if cell.color != current_color:
                    if current_color:
                        parts.append(RESET)
                    if cell.color:
                        parts.append(cell.color)
                    current_color = cell.color
                parts.append(cell.char)
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _draw_frame_border(canvas: Canvas, frame: int) -> None:
    """Draw the festive shop window frame, sign, and twinkling fairy lights."""
    # Top awning / roof
    canvas.draw_text(0, 0, "╭" + "═" * INNER_WIDTH + "╮", BOLD + BRIGHT_RED)

    # Row 1: side borders + sign + twinkling fairy lights
    canvas.put(0, 1, "║", BOLD + BRIGHT_RED)
    canvas.put(WIDTH - 1, 1, "║", BOLD + BRIGHT_RED)

    light_colors = [
        BOLD + BRIGHT_RED,
        BOLD + BRIGHT_YELLOW,
        BOLD + BRIGHT_GREEN,
        BOLD + BRIGHT_CYAN,
        BOLD + BRIGHT_MAGENTA,
    ]
    light_chars = ["*", "o", "•", "✦"]

    # Left and right fairy lights on row 1
    for i, lx in enumerate(range(3, 15, 2)):
        c_idx = (i + frame) % len(light_colors)
        ch = light_chars[(i + frame) % 2]
        canvas.put(lx, 1, ch, light_colors[c_idx])
    for i, rx in enumerate(range(45, 57, 2)):
        c_idx = (i + frame + 2) % len(light_colors)
        ch = light_chars[(i + frame + 1) % 2]
        canvas.put(rx, 1, ch, light_colors[c_idx])

    sign = "★  WINTER TOY SHOP  ★"
    sign_x = (WIDTH - len(sign)) // 2
    canvas.draw_text(sign_x, 1, sign, BOLD + BRIGHT_YELLOW)

    # Row 2: inner window top trim
    canvas.draw_text(0, 2, "╠" + "═" * INNER_WIDTH + "╣", BOLD + YELLOW)

    # Rows 3..16: side window mullions
    for y in range(3, HEIGHT - 1):
        canvas.put(0, y, "║", BOLD + YELLOW)
        canvas.put(WIDTH - 1, y, "║", BOLD + YELLOW)

    # Bottom sill
    canvas.draw_text(0, HEIGHT - 1, "╰" + "═" * INNER_WIDTH + "╯", BOLD + BRIGHT_RED)


def _draw_upper_shelf(canvas: Canvas, frame: int) -> None:
    """Draw the upper toy shelf with a mini tree, gift boxes, and 3 spinning tops."""
    # Wooden shelf at row 9 connected to window frame
    canvas.put(0, 9, "╟", BOLD + YELLOW)
    canvas.draw_text(1, 9, "─" * INNER_WIDTH, YELLOW)
    canvas.put(WIDTH - 1, 9, "╢", BOLD + YELLOW)

    # Subtle background sparkles in upper window
    sparkles = [(19, 3), (24, 4), (37, 3), (52, 4), (16, 6)]
    for idx, (sx, sy) in enumerate(sparkles):
        ch = "·" if (frame + idx) % 4 < 2 else "✦"
        color = BRIGHT_CYAN if (frame + idx) % 2 == 0 else BRIGHT_WHITE
        canvas.put(sx, sy, ch, DIM + color, clip_inner=True)

    # Left side: Mini decorated pine tree
    star_color = BOLD + (BRIGHT_YELLOW if frame % 2 == 0 else YELLOW)
    canvas.put(6, 3, "★", star_color)
    canvas.draw_text(5, 4, "/o\\", BOLD + GREEN)
    canvas.draw_text(4, 5, "/ * \\", GREEN)
    canvas.draw_text(3, 6, "/o   *\\", GREEN)
    canvas.draw_text(2, 7, "/__*_*__\\", BOLD + GREEN)
    canvas.draw_text(5, 8, "|_|", YELLOW)

    # Twinkling ornaments on the tree
    ornament_a = BRIGHT_RED if frame % 3 == 0 else BRIGHT_YELLOW
    ornament_b = BRIGHT_CYAN if (frame + 1) % 3 == 0 else BRIGHT_MAGENTA
    canvas.put(6, 4, "o", BOLD + ornament_a)
    canvas.put(6, 5, "*", BOLD + ornament_b)
    canvas.put(4, 6, "o", BOLD + ornament_b)
    canvas.put(8, 6, "*", BOLD + ornament_a)

    # Wrapped gift box & alphabet blocks next to tree
    canvas.draw_text(12, 7, "╭─┬─╮", BOLD + BRIGHT_RED)
    canvas.draw_text(12, 8, "│─┼─│", BOLD + BRIGHT_RED)
    canvas.put(14, 7, "┬", BOLD + BRIGHT_YELLOW)
    canvas.put(14, 8, "┼", BOLD + BRIGHT_YELLOW)

    canvas.draw_text(18, 7, "[A]", BOLD + BRIGHT_CYAN)
    canvas.draw_text(18, 8, "[B]", BOLD + BRIGHT_MAGENTA)

    # Display pedestal for the 3 spinning tops (rows 8-9)
    canvas.draw_text(23, 8, "┌" + "─" * 31 + "┐", BOLD + YELLOW)

    # Spinning Top 1 (Red & Gold, tall, cols 26..32, rows 3..7)
    _draw_spinning_top_tall(canvas, cx=29, base_y=7, frame=frame)

    # Spinning Top 2 (Cyan & White, wide, cols 36..42, rows 4..7)
    _draw_spinning_top_wide(canvas, cx=39, base_y=7, frame=frame)

    # Spinning Top 3 (Green & Yellow, classic, cols 46..52, rows 4..7)
    _draw_spinning_top_classic(canvas, cx=49, base_y=7, frame=frame)


def _draw_spinning_top_tall(canvas: Canvas, cx: int, base_y: int, frame: int) -> None:
    """Draw a tall red/gold spinning top resting at (cx, base_y)."""
    spin_patterns = ["▓▒░", "▒░▓", "░▓▒", "█▓▒"]
    band = spin_patterns[frame % len(spin_patterns)]
    wobble = -1 if frame % 8 == 3 else (1 if frame % 8 == 7 else 0)
    x = cx + wobble

    canvas.put(x, base_y - 4, "┬", BOLD + BRIGHT_YELLOW)
    canvas.draw_text(x - 1, base_y - 3, "/#\\", BOLD + BRIGHT_RED)
    canvas.draw_text(x - 2, base_y - 2, f"<{band}>", BOLD + BRIGHT_YELLOW)
    canvas.draw_text(x - 1, base_y - 1, "\\v/", BRIGHT_RED)
    canvas.put(x, base_y, "▼", BOLD + BRIGHT_WHITE)

    # Spin motion sparks
    spark = "~" if frame % 2 == 0 else "·"
    canvas.put(x - 3, base_y - 2, spark, BRIGHT_YELLOW, clip_inner=True)
    canvas.put(x + 3, base_y - 2, spark, BRIGHT_YELLOW, clip_inner=True)


def _draw_spinning_top_wide(canvas: Canvas, cx: int, base_y: int, frame: int) -> None:
    """Draw a wide cyan/white spinning top resting at (cx, base_y)."""
    stripes = ["◄█▓▒►", "◄▒█▓►", "◄▓▒█►", "◄░█▓►"]
    body = stripes[frame % len(stripes)]

    canvas.put(cx, base_y - 3, "│", BOLD + BRIGHT_WHITE)
    canvas.draw_text(cx - 2, base_y - 2, body, BOLD + BRIGHT_CYAN)
    canvas.draw_text(cx - 1, base_y - 1, "\\./", BRIGHT_CYAN)
    canvas.put(cx, base_y, "v", BOLD + BRIGHT_WHITE)

    glint = "˙" if frame % 2 == 0 else "~"
    canvas.put(cx - 3, base_y - 1, glint, BRIGHT_WHITE, clip_inner=True)
    canvas.put(cx + 3, base_y - 1, glint, BRIGHT_WHITE, clip_inner=True)


def _draw_spinning_top_classic(canvas: Canvas, cx: int, base_y: int, frame: int) -> None:
    """Draw a classic green/yellow spinning top resting at (cx, base_y)."""
    cores = ["(*│*)", "(│*│)", "(─*─)", "(▒*▓)"]
    core = cores[frame % len(cores)]

    canvas.put(cx, base_y - 3, "╷", BOLD + BRIGHT_YELLOW)
    canvas.draw_text(cx - 1, base_y - 2, "/═\\", BOLD + BRIGHT_GREEN)
    canvas.draw_text(cx - 2, base_y - 1, core, BOLD + BRIGHT_GREEN)
    canvas.put(cx, base_y, "▼", BOLD + BRIGHT_YELLOW)

    if frame % 2 == 0:
        canvas.put(cx - 3, base_y - 1, "·", BRIGHT_GREEN, clip_inner=True)
    else:
        canvas.put(cx + 3, base_y - 1, "·", BRIGHT_GREEN, clip_inner=True)


def _draw_train_and_track(canvas: Canvas, frame: int) -> None:
    """Draw the lower window track, moving train, and rising steam."""
    # Track at row 15
    track_chars = "".join("═" if i % 3 else "╤" for i in range(INNER_WIDTH))
    canvas.draw_text(1, 15, track_chars, BRIGHT_BLACK)

    # Snowy window sill at row 16
    sill = "░░▒▒▓▓  ★  HOLIDAY EXPRESS  ★  ▓▓▒▒░░"
    sill_x = (WIDTH - len(sill)) // 2
    canvas.draw_text(1, 16, "░" * INNER_WIDTH, BRIGHT_WHITE)
    canvas.draw_text(sill_x, 16, sill, BOLD + BRIGHT_CYAN)

    # Train geometry: 3 cars (caboose + present car + steam locomotive)
    # Total train width = 41 chars
    caboose = [
        " _..---.._ ",
        "| [■] [■] |",
        "|_________|",
    ]
    present_car = [
        "  ______  ",
        " |[+][+]| ",
        " |______| ",
    ]
    loco = [
        " ____      _||_  ",
        "|[■] |____|    |_",
        "|____|____|______|>",
    ]
    train_width = 43
    # Train enters from left (-train_width) and exits right (INNER_RIGHT + 1)
    span = INNER_WIDTH + train_width
    train_x = INNER_LEFT - train_width + (frame % span)

    # Draw caboose (offsets 0..10)
    for dy, line in enumerate(caboose):
        canvas.draw_text(
            train_x, 11 + dy, line, BOLD + BRIGHT_RED, clip_inner=True, transparent_space=True
        )
    canvas.put(train_x + 3, 12, "■", BOLD + BRIGHT_YELLOW, clip_inner=True)
    canvas.put(train_x + 7, 12, "■", BOLD + BRIGHT_YELLOW, clip_inner=True)

    # Coupler 1 (offsets 11..12)
    canvas.draw_text(train_x + 11, 13, "==", BRIGHT_BLACK, clip_inner=True)

    # Draw present car (offsets 12..21, note leading/trailing space in sprite)
    car2_x = train_x + 12
    for dy, line in enumerate(present_car):
        canvas.draw_text(
            car2_x, 11 + dy, line, BOLD + BRIGHT_GREEN, clip_inner=True, transparent_space=True
        )
    canvas.put(car2_x + 3, 12, "+", BOLD + BRIGHT_YELLOW, clip_inner=True)
    canvas.put(car2_x + 6, 12, "+", BOLD + BRIGHT_RED, clip_inner=True)

    # Coupler 2 (offsets 21..22)
    canvas.draw_text(train_x + 21, 13, "==", BRIGHT_BLACK, clip_inner=True)

    # Draw locomotive (offsets 23..41)
    loco_x = train_x + 23
    for dy, line in enumerate(loco):
        canvas.draw_text(
            loco_x, 11 + dy, line, BOLD + BRIGHT_BLUE, clip_inner=True, transparent_space=True
        )
    # Brass smokestack, cab window, and cowcatcher highlights
    canvas.draw_text(loco_x + 11, 11, "_||_", BOLD + BRIGHT_YELLOW, clip_inner=True)
    canvas.put(loco_x + 2, 12, "■", BOLD + BRIGHT_YELLOW, clip_inner=True)
    canvas.put(loco_x + 18, 13, ">", BOLD + BRIGHT_RED, clip_inner=True)

    # Rolling wheels on row 14
    wheel_cycle = ["o", "O", "@", "o"]
    wheel_offsets = [2, 8, 14, 19, 25, 28, 34, 38]
    for idx, off in enumerate(wheel_offsets):
        ch = wheel_cycle[(frame + idx) % len(wheel_cycle)]
        canvas.put(train_x + off, 14, ch, BOLD + BRIGHT_WHITE, clip_inner=True)

    # Puffing steam from smokestack (loco_x + 12, row 10)
    stack_x = loco_x + 12
    puffs = [
        (stack_x - (frame % 3), 10, "o"),
        (stack_x - 2 - ((frame + 1) % 3), 10, "O" if frame % 2 == 0 else "°"),
        (stack_x - 5 - (frame % 2), 10, "·"),
    ]
    for px, py, pch in puffs:
        canvas.put(px, py, pch, BRIGHT_WHITE, clip_inner=True)


def render_frame(frame: int) -> str:
    """Render a single 60x18 frame of the toy shop window."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_frame_border(canvas, frame)
    _draw_upper_shelf(canvas, frame)
    _draw_train_and_track(canvas, frame)
    return canvas.render()


def run_once(frame: int = DEFAULT_ONCE_FRAME) -> None:
    """Print one finished color frame and exit."""
    print(render_frame(frame))


def run_animation(delay: float = FRAME_DELAY) -> None:
    """Run the continuous toy shop window animation until Ctrl+C."""
    frame = 0
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while True:
            sys.stdout.write("\033[H")
            sys.stdout.write(render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"{RESET}\033[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A festive toy shop window with a moving train and spinning tops."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the toy shop window program."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
