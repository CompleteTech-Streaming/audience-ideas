"""A bakery window with cookies that dance."""

from __future__ import annotations

import argparse
import math
import re
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# ANSI 256-color / basic helpers
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

RED = "\x1b[38;5;196m"
BRIGHT_RED = "\x1b[38;5;203m"
GREEN = "\x1b[38;5;34m"
BRIGHT_GREEN = "\x1b[38;5;46m"
GOLD = "\x1b[38;5;220m"
WARM_YELLOW = "\x1b[38;5;221m"
CREAM = "\x1b[38;5;230m"
WHITE = "\x1b[38;5;255m"
BROWN = "\x1b[38;5;130m"
GINGER = "\x1b[38;5;173m"
CHOC = "\x1b[38;5;94m"
PINK = "\x1b[38;5;212m"
CYAN = "\x1b[38;5;87m"
WOOD = "\x1b[38;5;137m"
DARK_WOOD = "\x1b[38;5;95m"
AWNING_RED = "\x1b[48;5;160;38;5;255m"
AWNING_CREAM = "\x1b[48;5;230;38;5;160m"
SNOW_BLUE = "\x1b[38;5;153m"


class Cell(NamedTuple):
    ch: str
    color: str = ""


class Canvas:
    """Fixed-size 60x18 character + color canvas."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell(" ", "") for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.grid[y][x] = Cell(ch[0], color)

    def draw_text(self, x: int, y: int, text: str, color: str = "") -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            last_color = ""
            for cell in row:
                if cell.color != last_color:
                    if last_color:
                        parts.append(RESET)
                    if cell.color:
                        parts.append(cell.color)
                    last_color = cell.color
                parts.append(cell.ch)
            if last_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def visible_len(line: str) -> int:
    """Return visible character count of a line with ANSI codes stripped."""
    return len(ANSI_RE.sub("", line))


def draw_awning(canvas: Canvas, frame: int) -> None:
    """Draw a festive striped bakery awning across the top."""
    # Row 0: roof trim
    roof = "▄" * WIDTH
    canvas.draw_text(0, 0, roof, DARK_WOOD)

    # Row 1: red & cream awning stripes
    stripe_w = 4
    for x in range(WIDTH):
        is_red = ((x // stripe_w) % 2) == 0
        color = AWNING_RED if is_red else AWNING_CREAM
        ch = "▓" if is_red else "░"
        canvas.put(x, 1, ch, color)

    # Row 2: scalloped awning edge + sign
    for x in range(WIDTH):
        ch = "▀" if x % 2 == 0 else "▝"
        color = RED if ((x // stripe_w) % 2) == 0 else CREAM
        canvas.put(x, 2, ch, color)

    sign = " ★ SWEET CRUMB BAKERY ★ "
    sign_x = (WIDTH - len(sign)) // 2
    canvas.draw_text(sign_x, 2, sign, BOLD + GOLD)


def draw_window_frame(canvas: Canvas, frame: int) -> None:
    """Draw the bakery display window frame, fairy lights, and warm interior."""
    # Window outer frame: x in [2..57], y in [3..16]
    left, right = 2, WIDTH - 3  # 2, 57
    top, bottom = 3, HEIGHT - 2  # 3, 16

    # Top & bottom rails
    canvas.put(left, top, "╔", WOOD)
    canvas.put(right, top, "╗", WOOD)
    canvas.put(left, bottom, "╚", WOOD)
    canvas.put(right, bottom, "╝", WOOD)
    for x in range(left + 1, right):
        canvas.put(x, top, "═", WOOD)
        canvas.put(x, bottom, "═", WOOD)

    # Side pillars
    for y in range(top + 1, bottom):
        canvas.put(left, y, "║", WOOD)
        canvas.put(right, y, "║", WOOD)

    # Single center windowpane mullion at x=30 (between the two pairs of cookies)
    for y in range(top + 1, 14):
        canvas.put(30, y, "│", DARK_WOOD)

    # Twinkling fairy lights along y=4 (with 1-cell margin inside frame)
    light_colors = [GOLD, BRIGHT_RED, BRIGHT_GREEN, CYAN, PINK]
    for x in range(left + 2, right - 2, 3):
        idx = (x + frame // 2) % len(light_colors)
        on = ((x + frame) % 4) != 0
        ch = "✦" if on else "·"
        col = light_colors[idx] if on else DIM + WHITE
        canvas.put(x, 4, ch, col)
        if x + 1 < right - 2:
            canvas.put(x + 1, 4, "─", DARK_WOOD)
        if x + 2 < right - 2:
            canvas.put(x + 2, 4, "─", DARK_WOOD)

    # Wooden display shelf at y=14
    canvas.put(left, 14, "╠", WOOD)
    canvas.put(right, 14, "╣", WOOD)
    for x in range(left + 1, right):
        canvas.put(x, 14, "═", WOOD)

    # Window sill / counter at y=15
    sill_text = "  FRESH WARM COOKIES  •  DANCING DAILY!  "
    sx = (WIDTH - len(sill_text)) // 2
    canvas.draw_text(sx, 15, sill_text, WARM_YELLOW)

    # Bottom snow/cobble outside at y=17
    for x in range(WIDTH):
        drift = "▁" if (x + frame // 4) % 5 != 0 else "▂"
        canvas.put(x, 17, drift, SNOW_BLUE)


def draw_snow(canvas: Canvas, frame: int) -> None:
    """Draw gentle snowfall outside the left and right edges of the window."""
    snow_spots = [
        (0, 3), (1, 5), (0, 8), (1, 11), (0, 14),
        (58, 4), (59, 7), (58, 10), (59, 13), (58, 15),
    ]
    for i, (bx, by) in enumerate(snow_spots):
        y = 3 + ((by - 3 + frame + i) % 14)
        ch = "*" if (i + frame) % 2 == 0 else "·"
        canvas.put(bx, y, ch, WHITE if ch == "*" else SNOW_BLUE)


def draw_gingerbread(canvas: Canvas, cx: int, base_y: int, pose: int) -> None:
    """Draw a dancing gingerbread cookie centered around cx, standing on base_y."""
    # pose 0..3 cycles arms & legs
    bounce = -1 if pose in (1, 3) else 0
    y = base_y + bounce

    # Head
    canvas.draw_text(cx - 1, y - 4, "╭─╮", GINGER)
    canvas.draw_text(cx - 1, y - 3, "│◡│", GINGER)
    canvas.put(cx - 1, y - 3, "│", GINGER)
    canvas.put(cx, y - 3, "◡", CREAM)
    canvas.put(cx + 1, y - 3, "│", GINGER)

    # Torso + buttons
    canvas.draw_text(cx - 1, y - 2, "┤●├", GINGER)
    canvas.put(cx, y - 2, "●", BRIGHT_RED)

    # Arms
    if pose == 0:
        canvas.put(cx - 2, y - 2, "╱", GINGER)
        canvas.put(cx + 2, y - 2, "╲", GINGER)
    elif pose == 1:
        canvas.put(cx - 2, y - 3, "╲", GINGER)
        canvas.put(cx + 2, y - 3, "╱", GINGER)
    elif pose == 2:
        canvas.put(cx - 2, y - 3, "╲", GINGER)
        canvas.put(cx + 2, y - 2, "╲", GINGER)
    else:
        canvas.put(cx - 2, y - 2, "╱", GINGER)
        canvas.put(cx + 2, y - 3, "╱", GINGER)

    # Waist
    canvas.draw_text(cx - 1, y - 1, "╰●╯", GINGER)
    canvas.put(cx, y - 1, "●", BRIGHT_GREEN)

    # Legs
    if pose in (0, 2):
        canvas.put(cx - 1, y, "╱", GINGER)
        canvas.put(cx + 1, y, "╲", GINGER)
    elif pose == 1:
        canvas.put(cx - 2, y, "╱", GINGER)
        canvas.put(cx + 1, y, "│", GINGER)
    else:
        canvas.put(cx - 1, y, "│", GINGER)
        canvas.put(cx + 2, y, "╲", GINGER)


def draw_star_cookie(canvas: Canvas, cx: int, base_y: int, pose: int) -> None:
    """Draw a dancing frosted star sugar cookie."""
    bounce = -1 if pose in (0, 2) else 0
    y = base_y + bounce

    # Top point
    canvas.put(cx, y - 4, "▲", GOLD)
    # Upper body
    canvas.draw_text(cx - 2, y - 3, "◄★◡★►", WARM_YELLOW)
    canvas.put(cx, y - 3, "◡", PINK)
    # Lower body
    canvas.draw_text(cx - 1, y - 2, "╱✦╲", WARM_YELLOW)
    canvas.put(cx, y - 2, "✦", CYAN)
    canvas.draw_text(cx - 1, y - 1, "╰─╯", GOLD)

    # Dancing legs on y
    if pose == 0:
        canvas.put(cx - 1, y, "╱", GOLD)
        canvas.put(cx + 1, y, "╲", GOLD)
    elif pose == 1:
        canvas.put(cx - 2, y, "╰", GOLD)
        canvas.put(cx + 1, y, "╲", GOLD)
    elif pose == 2:
        canvas.put(cx - 1, y, "│", GOLD)
        canvas.put(cx + 1, y, "│", GOLD)
    else:
        canvas.put(cx - 1, y, "╱", GOLD)
        canvas.put(cx + 2, y, "╯", GOLD)


def draw_choc_chip_cookie(canvas: Canvas, cx: int, base_y: int, pose: int) -> None:
    """Draw a round chocolate-chip cookie doing a happy shimmy."""
    bounce = -1 if pose in (1, 3) else 0
    shift = 1 if pose == 1 else (-1 if pose == 3 else 0)
    x = cx + shift
    y = base_y + bounce

    # Round cookie body
    canvas.draw_text(x - 2, y - 4, "╭───╮", BROWN)
    canvas.draw_text(x - 2, y - 3, "│•◡•│", BROWN)
    canvas.put(x - 1, y - 3, "•", CHOC)
    canvas.put(x, y - 3, "◡", CREAM)
    canvas.put(x + 1, y - 3, "•", CHOC)

    canvas.draw_text(x - 2, y - 2, "│• •│", BROWN)
    canvas.put(x - 1, y - 2, "•", CHOC)
    canvas.put(x + 1, y - 2, "•", CHOC)
    canvas.draw_text(x - 2, y - 1, "╰───╯", BROWN)

    # Little arms & feet
    arm_l = "╲" if pose in (0, 1) else "╱"
    arm_r = "╱" if pose in (0, 3) else "╲"
    canvas.put(x - 3, y - 2, arm_l, WOOD)
    canvas.put(x + 3, y - 2, arm_r, WOOD)

    if pose in (0, 2):
        canvas.put(x - 1, y, "┘", WOOD)
        canvas.put(x + 1, y, "└", WOOD)
    else:
        canvas.put(x - 2, y, "╱", WOOD)
        canvas.put(x + 2, y, "╲", WOOD)


def draw_tree_cookie(canvas: Canvas, cx: int, base_y: int, pose: int) -> None:
    """Draw an iced Christmas tree cookie swaying to the beat."""
    bounce = -1 if pose in (0, 2) else 0
    sway = -1 if pose == 1 else (1 if pose == 3 else 0)
    y = base_y + bounce

    canvas.put(cx + sway, y - 5, "★", GOLD)
    canvas.draw_text(cx - 1 + sway, y - 4, "╱•╲", GREEN)
    canvas.put(cx + sway, y - 4, "•", BRIGHT_RED)
    canvas.draw_text(cx - 2, y - 3, "╱◡•◡╲", GREEN)
    canvas.put(cx, y - 3, "•", GOLD)
    canvas.draw_text(cx - 2, y - 2, "└───┘", BRIGHT_GREEN)
    canvas.put(cx, y - 1, "║", BROWN)

    # Dancing feet
    if pose == 1:
        canvas.put(cx - 1, y, "╱", BROWN)
        canvas.put(cx + 1, y, "│", BROWN)
    elif pose == 3:
        canvas.put(cx - 1, y, "│", BROWN)
        canvas.put(cx + 1, y, "╲", BROWN)
    else:
        canvas.put(cx - 1, y, "┘", BROWN)
        canvas.put(cx + 1, y, "└", BROWN)


def draw_music_notes(canvas: Canvas, frame: int) -> None:
    """Draw floating musical notes above the dancing cookies."""
    notes = ["♪", "♫", "♬", "♩"]
    colors = [PINK, GOLD, CYAN, WARM_YELLOW]
    anchors = [10, 23, 37, 49]
    for i, ax in enumerate(anchors):
        phase = (frame + i * 2) % 6
        nx = ax + int(round(math.sin((frame + i) * 0.8)))
        ny = 5 + (phase % 2)
        canvas.put(nx, ny, notes[(frame + i) % len(notes)], colors[(frame + i) % len(colors)])


def render_frame(frame: int) -> str:
    """Render one complete 60x18 bakery window frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_awning(canvas, frame)
    draw_window_frame(canvas, frame)
    draw_snow(canvas, frame)
    draw_music_notes(canvas, frame)

    shelf_y = 13
    draw_gingerbread(canvas, 11, shelf_y, frame % 4)
    draw_star_cookie(canvas, 23, shelf_y, frame % 4)
    draw_choc_chip_cookie(canvas, 37, shelf_y, (frame + 2) % 4)
    draw_tree_cookie(canvas, 49, shelf_y, (frame + 1) % 4)

    return canvas.render()


def run_once(frame: int = 1) -> str:
    """Return a single finished picture."""
    return render_frame(frame)


def run_animation(fps: float = 4.0) -> int:
    """Run the dancing cookies animation until Ctrl+C."""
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
            picture = render_frame(frame)
            sys.stdout.write("\x1b[H" + picture)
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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A bakery window with cookies that dance."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        print(run_once())
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
