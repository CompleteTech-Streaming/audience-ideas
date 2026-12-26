#!/usr/bin/env python3
"""A drummer rabbit leading a parade of toys — terminal animation."""

from __future__ import annotations

import argparse
import re
import sys
import time

WIDTH = 60
HEIGHT = 17

RESET = "\033[0m"
BOLD = "\033[1m"

# Standard ANSI colours
BLACK = "\033[30m"
RED = "\033[91m"
DARK_RED = "\033[31m"
GREEN = "\033[92m"
DARK_GREEN = "\033[32m"
YELLOW = "\033[93m"
GOLD = "\033[33m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
WHITE = "\033[97m"
GRAY = "\033[90m"

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


class Canvas:
    """Fixed-size character and colour buffer for crisp terminal rendering."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI colour if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def draw_text(
        self, x: int, y: int, text: str, color: str = "", transparent: bool = True
    ) -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(text):
            if transparent and ch == " ":
                continue
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the buffer into an ANSI-coloured multi-line string."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(self.chars[y][x])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences for dimension and content checks."""
    return ANSI_RE.sub("", text)


def _draw_sky_and_banner(canvas: Canvas, tick: int) -> None:
    """Draw the starry Christmas sky, banner, snow, and musical notes."""
    banner = "*~  TOYLAND CHRISTMAS PARADE  ~*"
    bx = (WIDTH - len(banner)) // 2
    canvas.draw_text(bx, 0, banner, BOLD + GOLD)

    # Twinkling stars in the upper sky
    stars = [(2, 0), (8, 1), (19, 1), (42, 1), (53, 0), (57, 1), (31, 1)]
    star_glyphs = ["*", "+", ".", "*"]
    star_colors = [YELLOW, CYAN, WHITE, GOLD]
    for idx, (sx, sy) in enumerate(stars):
        phase = (tick + idx) % len(star_glyphs)
        canvas.put(sx, sy, star_glyphs[phase], star_colors[phase])

    # Gentle drifting snowflakes in background
    snow_cols = [5, 16, 25, 36, 56]
    for idx, sx in enumerate(snow_cols):
        sy = (tick + idx * 2) % 6 + 1
        drift_x = (sx - (tick // 2 + idx) % 3) % WIDTH
        if canvas.chars[sy][drift_x] == " ":
            canvas.put(drift_x, sy, ".", CYAN)

    # Floating musical notes above the drummer rabbit
    note_positions = [
        (3, 2 - (tick % 2), "♪", YELLOW),
        (13, 1 + (tick % 2), "♫", MAGENTA),
        (16, 2 - ((tick + 1) % 2), "♪", GREEN),
    ]
    for nx, ny, glyph, col in note_positions:
        canvas.put(nx, ny, glyph, BOLD + col)


def _draw_ground(canvas: Canvas, tick: int, show_hint: bool) -> None:
    """Draw the snowy parade road with scrolling candy-cane markers."""
    # Top snowy curb (row 13)
    for x in range(WIDTH):
        ch = "~" if (x + tick) % 4 == 0 else "-"
        canvas.put(x, 13, ch, WHITE)

    # Scrolling cobblestone / candy-cane lane (row 14)
    for x in range(WIDTH):
        pos = (x + tick) % 6
        if pos == 0:
            canvas.put(x, 14, "/", RED)
        elif pos == 1:
            canvas.put(x, 14, "/", WHITE)
        elif pos == 3:
            canvas.put(x, 14, "·", GRAY)

    # Bottom holly & snow border (row 15)
    for x in range(WIDTH):
        if x % 8 == 2:
            canvas.put(x, 15, "*", RED)
            canvas.put(x + 1, 15, "^", DARK_GREEN)
        elif x % 5 == 0:
            canvas.put(x, 15, ".", CYAN)

    footer = (
        "Ctrl+C to stop the parade"
        if show_hint
        else "★  Merry Christmas from Toyland!  ★"
    )
    footer_color = GRAY if show_hint else BOLD + GREEN
    canvas.draw_text((WIDTH - len(footer)) // 2, 16, footer, footer_color)


def _draw_rabbit(canvas: Canvas, tick: int) -> None:
    """Draw the drummer rabbit leading the parade at x=2."""
    x = 2
    beat = tick % 2

    # Ears (one ear bounces on beat)
    ears = "(\\(\\" if beat == 0 else "(/(\\"
    canvas.draw_text(x + 4, 3, ears, BOLD + WHITE)

    # Head, rosy nose & whiskers
    canvas.draw_text(x + 3, 4, "( o.o)", BOLD + WHITE)
    canvas.put(x + 6, 4, "•", RED)
    canvas.draw_text(x + 2, 5, "=( w )=", WHITE)

    # Red bandleader jacket with gold trim
    canvas.draw_text(x + 2, 6, "/|", RED)
    canvas.draw_text(x + 4, 6, "█████", BOLD + RED)
    canvas.draw_text(x + 9, 6, "|\\", RED)

    # Drumsticks & big parade drum
    if beat == 0:
        canvas.put(x + 1, 7, "\\", GOLD)
        canvas.put(x + 2, 8, "*", BOLD + YELLOW)
        canvas.put(x + 11, 7, "/", GOLD)
    else:
        canvas.put(x + 1, 7, "/", GOLD)
        canvas.put(x + 11, 7, "\\", GOLD)
        canvas.put(x + 10, 8, "*", BOLD + YELLOW)

    canvas.draw_text(x + 3, 7, "|╔═══╗|", BOLD + YELLOW)
    canvas.draw_text(x + 3, 8, "|║/\\/║|", BOLD + CYAN)
    canvas.draw_text(x + 3, 9, "|╚═══╝|", BOLD + YELLOW)

    # Coat tails & marching feet (row 10..12)
    canvas.draw_text(x + 3, 10, "/|   |\\", RED)
    if beat == 0:
        canvas.draw_text(x + 3, 11, "||   ||", WHITE)
        canvas.draw_text(x + 2, 12, "(_|  |_)", BOLD + WHITE)
    else:
        canvas.draw_text(x + 3, 11, " |   | ", WHITE)
        canvas.draw_text(x + 3, 12, "(_| |_)", BOLD + WHITE)


def _draw_soldier(canvas: Canvas, tick: int) -> None:
    """Draw the wind-up toy soldier marching behind the rabbit."""
    x = 18
    step = tick % 2

    # Tall bearskin hat with gold star
    canvas.draw_text(x + 2, 3, "▄███▄", BOLD + BLACK)
    canvas.put(x + 4, 3, "★", GOLD)
    canvas.draw_text(x + 2, 4, "█████", BOLD + BLACK)

    # Face & red tunic with gold buttons + spinning wind-up key
    canvas.draw_text(x + 2, 5, "(o_o)", YELLOW)
    canvas.draw_text(x + 1, 6, "┌─┴─┴─┐", BOLD + RED)
    key = ["═╬", "═┼", "═⊕", "═┼"][tick % 4]
    canvas.draw_text(x + 1, 7, "│ ◉ ◉ │", BOLD + RED)
    canvas.draw_text(x + 8, 7, key, GOLD)
    arm = "/" if step == 0 else "\\"
    canvas.draw_text(x + 0, 8, arm + "│ ◉ ◉ │", RED)
    for gy in (7, 8):
        canvas.put(x + 3, gy, "◉", GOLD)
        canvas.put(x + 5, gy, "◉", GOLD)
    canvas.draw_text(x + 1, 9, "└─────┘", GOLD)

    # Marching legs
    if step == 0:
        canvas.draw_text(x + 2, 10, "│   │", BLUE)
        canvas.draw_text(x + 2, 11, "│   │", BLUE)
        canvas.draw_text(x + 1, 12, "▄┘   └▄", BOLD + BLACK)
    else:
        canvas.draw_text(x + 3, 10, "│ │", BLUE)
        canvas.draw_text(x + 3, 11, "│ │", BLUE)
        canvas.draw_text(x + 2, 12, "▄┘ └▄", BOLD + BLACK)


def _draw_teddy(canvas: Canvas, tick: int) -> None:
    """Draw the clockwork teddy bear marching in the middle."""
    x = 31
    step = (tick + 1) % 2

    # Round ears & face
    canvas.draw_text(x + 1, 5, "()___()", GOLD)
    canvas.draw_text(x + 1, 6, "( oᴥo )", BOLD + GOLD)
    canvas.put(x + 4, 6, "ᴥ", DARK_RED)

    # Red bow tie & tummy with spinning key
    canvas.draw_text(x + 2, 7, "\\─⋈─/", BOLD + RED)
    key = ["═8", "═o", "═-", "═o"][tick % 4]
    canvas.draw_text(x + 1, 8, "/(   )\\", GOLD)
    canvas.draw_text(x + 8, 8, key, CYAN)
    canvas.draw_text(x + 2, 9, "(   )", GOLD)

    # Marching paws
    if step == 0:
        canvas.draw_text(x + 2, 10, "│   │", GOLD)
        canvas.draw_text(x + 2, 11, "│   │", GOLD)
        canvas.draw_text(x + 1, 12, "(_) (_)", BOLD + GOLD)
    else:
        canvas.draw_text(x + 3, 10, "│ │", GOLD)
        canvas.draw_text(x + 3, 11, "│ │", GOLD)
        canvas.draw_text(x + 2, 12, "(_)(_)", BOLD + GOLD)


def _draw_train(canvas: Canvas, tick: int) -> None:
    """Draw the toy locomotive puffing steam at the rear of the parade."""
    x = 44
    chug = tick % 2

    # Animated steam puffs
    puffs = [
        (x + 3 - (tick % 3), 3, "o", WHITE),
        (x + 5 - ((tick + 1) % 3), 2, "O", GRAY),
        (x + 2, 4 + chug, "°", WHITE),
    ]
    for px, py, pg, pc in puffs:
        canvas.put(px, py, pg, pc)

    # Locomotive body
    y = 6
    canvas.draw_text(x + 2, y, "┌┐  ┌───┐", GREEN)
    canvas.draw_text(x + 2, y + 1, "││┌─┤[_]│", BOLD + GREEN)
    canvas.draw_text(x + 7, y + 1, "[_]", CYAN)
    canvas.draw_text(x + 1, y + 2, "┌┴┴┴─┴───┴┐", RED)
    canvas.draw_text(x + 1, y + 3, "│◉  TOY   │", BOLD + RED)
    canvas.put(x + 2, y + 3, "◉", BOLD + YELLOW)
    canvas.draw_text(x + 5, y + 3, "TOY", BOLD + WHITE)
    canvas.draw_text(x + 0, y + 4, "┌┴─────────┤", GOLD)
    canvas.draw_text(x + 0, y + 5, "│▓▓▓▓▓▓▓▓▓▓│", DARK_GREEN)

    # Spinning wheels
    wheel = ["(O)", "(+)", "(x)", "(+)"][tick % 4]
    canvas.draw_text(x + 1, 12, f"{wheel} {wheel} {wheel}", BOLD + YELLOW)


def render_frame(tick: int = 0, show_hint: bool = True) -> str:
    """Render one complete 60x17 frame of the toy parade."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_banner(canvas, tick)
    _draw_rabbit(canvas, tick)
    _draw_soldier(canvas, tick)
    _draw_teddy(canvas, tick)
    _draw_train(canvas, tick)
    _draw_ground(canvas, tick, show_hint=show_hint)
    return canvas.render()


def run_animation(delay: float = 0.2, max_frames: int | None = None) -> None:
    """Run the live terminal animation until Ctrl+C or max_frames."""
    tick = 0
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while max_frames is None or tick < max_frames:
            frame = render_frame(tick, show_hint=True)
            sys.stdout.write("\033[H" + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the drummer rabbit toy parade."""
    parser = argparse.ArgumentParser(
        description="A drummer rabbit leading a parade of toys."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(render_frame(0, show_hint=False))
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
