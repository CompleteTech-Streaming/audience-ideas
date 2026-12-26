"""A drummer rabbit leading a parade of toys — 60x18 terminal animation."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import Dict, List, Sequence, Tuple

WIDTH = 60
HEIGHT = 18

# Standard ANSI foreground colors (widely supported across terminals)
RESET = "\x1b[0m"
BLACK = "\x1b[30m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
CYAN = "\x1b[36m"
WHITE = "\x1b[37m"

BRIGHT_BLACK = "\x1b[90m"
BRIGHT_RED = "\x1b[91m"
BRIGHT_GREEN = "\x1b[92m"
BRIGHT_YELLOW = "\x1b[93m"
BRIGHT_BLUE = "\x1b[94m"
BRIGHT_MAGENTA = "\x1b[95m"
BRIGHT_CYAN = "\x1b[96m"
BRIGHT_WHITE = "\x1b[97m"

BOLD_RED = "\x1b[1;31m"
BOLD_GREEN = "\x1b[1;32m"
BOLD_YELLOW = "\x1b[1;33m"
BOLD_CYAN = "\x1b[1;36m"
BOLD_WHITE = "\x1b[1;37m"

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CURSOR_HOME = "\x1b[H"
CLEAR_SCREEN = "\x1b[2J\x1b[H"

# Ground sits at row 13; sprites stand on row 12 (bottom-aligned to y=12).
GROUND_Y = 13


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text for width/height verification."""
    out: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "\x1b" and i + 1 < n and text[i + 1] == "[":
            j = i + 2
            while j < n and not ("@" <= text[j] <= "~"):
                j += 1
            i = j + 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


class Canvas:
    """Fixed-size 60x18 character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: List[List[str]] = [[" "] * width for _ in range(height)]
        self.colors: List[List[str]] = [[""] * width for _ in range(height)]

    def set_cell(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Set a single cell if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        color: str = "",
        transparent: str = "",
    ) -> None:
        """Draw a single-line string starting at (x, y)."""
        for dx, ch in enumerate(text):
            if transparent and ch == transparent:
                continue
            self.set_cell(x + dx, y, ch, color)

    def draw_sprite(
        self,
        x: int,
        y: int,
        lines: Sequence[Tuple[str, str]],
        transparent: str = " ",
    ) -> None:
        """Draw a multi-line sprite where each row is (text, color)."""
        for dy, (row_text, color) in enumerate(lines):
            self.draw_text(x, y + dy, row_text, color, transparent=transparent)

    def draw_colored_sprite(
        self,
        x: int,
        y: int,
        rows: Sequence[str],
        color_rows: Sequence[str],
        palette: Dict[str, str],
        transparent: str = " ",
    ) -> None:
        """Draw a sprite using a parallel color-key mask."""
        for dy, (row_text, mask) in enumerate(zip(rows, color_rows)):
            for dx, ch in enumerate(row_text):
                if ch == transparent:
                    continue
                key = mask[dx] if dx < len(mask) else " "
                color = palette.get(key, "")
                self.set_cell(x + dx, y + dy, ch, color)

    def render(self) -> str:
        """Render the buffer to an ANSI-colored string of exactly `height` lines."""
        rendered_lines: List[str] = []
        for y in range(self.height):
            parts: List[str] = []
            active_color = ""
            for x in range(self.width):
                ch = self.chars[y][x]
                col = self.colors[y][x]
                if col != active_color:
                    if col:
                        parts.append(col)
                    else:
                        parts.append(RESET)
                    active_color = col
                parts.append(ch)
            if active_color:
                parts.append(RESET)
            rendered_lines.append("".join(parts))
        return "\n".join(rendered_lines)


def _draw_sky_and_snow(canvas: Canvas, frame: int) -> None:
    """Draw starry winter sky, crescent moon, and gently falling snowflakes."""
    # Crescent moon at top-left
    canvas.set_cell(4, 0, "☾", BOLD_YELLOW)
    canvas.set_cell(6, 0, "·", BRIGHT_YELLOW)
    canvas.set_cell(3, 1, "·", BRIGHT_YELLOW)

    # Twinkling stars in upper sky (rows 0..3)
    stars = [
        (10, 0, "✦"),
        (18, 1, "·"),
        (25, 0, "*"),
        (33, 1, "✦"),
        (41, 0, "·"),
        (49, 1, "*"),
        (56, 0, "✦"),
        (14, 2, "·"),
        (37, 2, "·"),
        (53, 2, "·"),
    ]
    for idx, (sx, sy, glyph) in enumerate(stars):
        phase = (frame + idx * 3) % 8
        if phase < 3:
            col = BOLD_YELLOW
        elif phase < 6:
            col = BRIGHT_WHITE
        else:
            col = BRIGHT_BLACK
        canvas.set_cell(sx, sy, glyph, col)

    # Subtle falling snowflakes across the sky (rows 0..12)
    flakes = [
        (7, 0),
        (21, 3),
        (29, 1),
        (44, 2),
        (52, 4),
        (12, 5),
        (36, 0),
        (58, 3),
    ]
    for idx, (fx0, fy0) in enumerate(flakes):
        fy = (fy0 + (frame // 2 + idx)) % 12
        fx = (fx0 + int(math.sin((frame + idx * 2) * 0.4) * 1.5)) % WIDTH
        if canvas.chars[fy][fx] == " ":
            glyph = "*" if idx % 2 == 0 else "·"
            canvas.set_cell(fx, fy, glyph, BRIGHT_CYAN if idx % 3 == 0 else BRIGHT_WHITE)


def _draw_ground_and_scenery(canvas: Canvas, frame: int) -> None:
    """Draw snowy parade street, festive trees, gifts, and footer."""
    # Row 13: cobble/ribbon street border
    for x in range(WIDTH):
        if (x + frame) % 6 < 3:
            canvas.set_cell(x, GROUND_Y, "═", BRIGHT_WHITE)
        else:
            canvas.set_cell(x, GROUND_Y, "─", CYAN)

    # Row 14-16: snowy foreground with little pine trees and wrapped gifts
    for x in range(WIDTH):
        canvas.set_cell(x, 14, "░", BRIGHT_WHITE)
        canvas.set_cell(x, 15, " ", "")
        canvas.set_cell(x, 16, " ", "")

    # Festive mini pine trees on the sidewalk
    tree_positions = [4, 23, 42, 55]
    for tx in tree_positions:
        canvas.set_cell(tx, 14, "▲", BRIGHT_GREEN)
        canvas.draw_text(tx - 1, 15, "▲▲▲", GREEN)
        canvas.set_cell(tx, 16, "│", YELLOW)
        # Twinkling ornament
        orn_col = BRIGHT_RED if (frame + tx) % 4 < 2 else BRIGHT_YELLOW
        canvas.set_cell(tx, 15, "●", orn_col)

    # Wrapped gift boxes
    gifts = [(12, BRIGHT_RED, BRIGHT_YELLOW), (33, BRIGHT_MAGENTA, BRIGHT_WHITE), (48, BRIGHT_BLUE, BRIGHT_YELLOW)]
    for gx, box_col, rib_col in gifts:
        canvas.set_cell(gx, 15, "╦", rib_col)
        canvas.draw_text(gx - 1, 16, "[+]", box_col)
        canvas.set_cell(gx, 16, "+", rib_col)

    # Row 17: Festive caption bar
    caption = " ♪ Rat-a-tat-tat! Christmas Toy Parade ♪   [Ctrl+C exit] "
    pad = max(0, (WIDTH - len(caption)) // 2)
    canvas.draw_text(0, 17, " " * WIDTH, "")
    canvas.draw_text(pad, 17, caption[:WIDTH], BOLD_YELLOW)
    # Colorize the music notes and exit hint
    for x in range(WIDTH):
        ch = canvas.chars[17][x]
        if ch in ("♪", "♫"):
            canvas.colors[17][x] = BRIGHT_CYAN
        elif x >= pad + 42:
            canvas.colors[17][x] = BRIGHT_BLACK


def _draw_drummer_rabbit(canvas: Canvas, base_x: int, frame: int) -> None:
    """Draw the Drummer Rabbit leading the parade (facing right)."""
    step = frame % 4
    bob = -1 if step in (1, 3) else 0
    top_y = 3 + bob

    # Ears wiggle slightly
    ears = r" (\(\ " if step % 2 == 0 else r" (/(\ "
    stick_up = step in (0, 2)

    rows = [
        ears,
        r" ( ^.^)>",
        r"╭┤███├╮",
        r"│╰═══╯│" + ("/" if stick_up else "\\"),
        r"o ░░░ │" + ("\\" if stick_up else "/"),
        r"╰─┬─┬─╯",
        r"  / \  " if step % 2 == 0 else r"  | |  ",
        r" d   b " if step % 2 == 0 else r"  d b  ",
    ]
    palette = {
        "W": BRIGHT_WHITE,
        "P": BRIGHT_MAGENTA,
        "R": BOLD_RED,
        "Y": BOLD_YELLOW,
        "C": BRIGHT_YELLOW,
        "B": BRIGHT_BLACK,
        "S": WHITE,
    }
    color_rows = [
        " WWWWW ",
        " WPWPWW",
        "RRRRRRR",
        "RYCCCYR",
        "W SSS RY",
        "RRRRRRR",
        "  W W  ",
        " Y   Y ",
    ]
    # Place feet at GROUND_Y - 1 (row 12) when bob == 0
    y0 = GROUND_Y - len(rows) + bob
    canvas.draw_colored_sprite(base_x, y0, rows, color_rows, palette)

    # Floating musical notes above the drum
    note_y = y0 - 1 - (step % 2)
    note_x = base_x + 8
    note_glyph = "♪" if step % 2 == 0 else "♫"
    canvas.set_cell(note_x, note_y, note_glyph, BRIGHT_CYAN if step % 2 == 0 else BRIGHT_YELLOW)
    if step in (1, 2):
        canvas.set_cell(note_x + 2, note_y - 1, "♪", BRIGHT_MAGENTA)


def _draw_toy_soldier(canvas: Canvas, base_x: int, frame: int) -> None:
    """Draw the clockwork Toy Soldier with spinning wind-up key."""
    step = frame % 4
    key_glyph = ("═╡", "┼╡", "║╡", "┼╡")[step]
    flag_y_off = 0 if step % 2 == 0 else -1

    rows = [
        "   ┌─┐   ",
        "   │▓│   ",
        "  (o_o)  ",
        f"{key_glyph}┤█├──┼ ",
        "   │█│   ",
        "   └┬┬┘  ",
        "   /  \\  " if step % 2 == 0 else "   |  |  ",
        "  d    b " if step % 2 == 0 else "   d  b  ",
    ]
    palette = {
        "B": BRIGHT_BLUE,
        "Y": BOLD_YELLOW,
        "W": BRIGHT_WHITE,
        "R": BOLD_RED,
        "K": BRIGHT_BLACK,
        "G": BRIGHT_GREEN,
    }
    color_rows = [
        "   BBB   ",
        "   BYB   ",
        "  WRWRW  ",
        "YYRRRRRY ",
        "   RRR   ",
        "   BBBB  ",
        "   B  B  ",
        "  K    K ",
    ]
    y0 = GROUND_Y - len(rows)
    canvas.draw_colored_sprite(base_x, y0, rows, color_rows, palette)

    # Little festive pennant held by the soldier at the hand (col + 7)
    canvas.set_cell(base_x + 7, y0 + 2 + flag_y_off, "│", YELLOW)
    canvas.set_cell(base_x + 7, y0 + 1 + flag_y_off, "│", YELLOW)
    canvas.set_cell(base_x + 8, y0 + 1 + flag_y_off, "▶", BRIGHT_RED if step % 2 == 0 else BRIGHT_GREEN)


def _draw_teddy_bear(canvas: Canvas, base_x: int, frame: int) -> None:
    """Draw a cheerful stuffed Teddy Bear holding a candy cane."""
    step = frame % 4
    bob = -1 if step == 2 else 0

    rows = [
        "  ʕ •ᴥ•ʔ ",
        " ╭─┴──┴─╮",
        "╭┤ (♥)  ├╮",
        "││      │J",
        " ╰┬────┬╯ ",
        "  │    │  " if step % 2 == 0 else "   │  │   ",
        " (_    _) " if step % 2 == 0 else "  (_  _)  ",
    ]
    palette = {
        "T": YELLOW,
        "B": BRIGHT_YELLOW,
        "R": BRIGHT_RED,
        "W": BRIGHT_WHITE,
        "K": BRIGHT_BLACK,
    }
    color_rows = [
        "  T KTKTT",
        " TTTTTTTT",
        "TT  R  TTT",
        "TT      TR",
        " TTTTTTTT ",
        "  T    T  ",
        " BB    BB ",
    ]
    y0 = GROUND_Y - len(rows) + bob
    canvas.draw_colored_sprite(base_x, y0, rows, color_rows, palette)


def _draw_toy_train(canvas: Canvas, base_x: int, frame: int) -> None:
    """Draw a colorful Toy Choo-Choo Train with puffing steam and spinning wheels."""
    step = frame % 4
    wheel = ("o", "+", "x", "*")[step]
    steam_shift = step % 2

    rows = [
        ("   o O   " if steam_shift == 0 else "  ° o O  "),
        ("  °      " if steam_shift == 0 else " °       "),
        "  ┌┐ ╭───╮  ",
        " ┌┴┴─┤███├─╮",
        " │▓▓▓│░░░│▓│>",
        " └─┬─┴─┬─┴─┘",
        f"  ({wheel}) ({wheel})({wheel}) ",
    ]
    palette = {
        "W": BRIGHT_WHITE,
        "C": BRIGHT_CYAN,
        "R": BOLD_RED,
        "G": BRIGHT_GREEN,
        "Y": BOLD_YELLOW,
        "B": BRIGHT_BLUE,
        "K": BRIGHT_BLACK,
    }
    color_rows = [
        "   WWWWWW",
        "  CCCCCCC",
        "  KK GGGGG  ",
        " RRRRRBBBRRR",
        " RRRRCCCCRRY",
        " RRRRRRRRRRR",
        "  KYK KYKKYK ",
    ]
    y0 = GROUND_Y - len(rows)
    canvas.draw_colored_sprite(base_x, y0, rows, color_rows, palette)


def render_frame(frame: int, once: bool = False) -> str:
    """Build a complete 60x18 ANSI frame for the given animation step."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_snow(canvas, frame)
    _draw_ground_and_scenery(canvas, frame)

    # Total parade span is ~54 columns.
    # In --once mode, center all 4 toys cleanly inside [0..59].
    cycle = WIDTH + 16
    offset = 0 if once else (frame % cycle)

    def wrap_x(pos: int) -> int:
        if once:
            return pos
        x = (pos + offset) % cycle
        # Wrap around off-screen left so toys enter smoothly from the left edge
        if x >= WIDTH:
            x -= cycle
        return x

    # Layout from left (tail) to right (leader):
    # Train (13) + gap(2) + Bear (10) + gap(2) + Soldier (9) + gap(3) + Rabbit (9)
    train_x = wrap_x(2)
    bear_x = wrap_x(17)
    soldier_x = wrap_x(29)
    rabbit_x = wrap_x(43)

    _draw_toy_train(canvas, train_x, frame)
    _draw_teddy_bear(canvas, bear_x, frame)
    _draw_toy_soldier(canvas, soldier_x, frame)
    _draw_drummer_rabbit(canvas, rabbit_x, frame)

    return canvas.render()


def run_animation(fps: float = 6.0, max_frames: int | None = None) -> None:
    """Run the terminal animation until Ctrl+C (SIGINT) or max_frames."""
    interrupted = False

    def _handle_sigint(signum: int, frame_obj: object) -> None:
        nonlocal interrupted
        interrupted = True

    old_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / fps

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        frame = 0
        while not interrupted:
            if max_frames is not None and frame >= max_frames:
                break
            output = render_frame(frame, once=False)
            sys.stdout.write(CURSOR_HOME + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(
        description="A drummer rabbit leading a parade of toys in 60x18 ANSI art."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the Christmas toy parade program."""
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_frame(frame=0, once=True) + "\n")
        sys.stdout.flush()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
