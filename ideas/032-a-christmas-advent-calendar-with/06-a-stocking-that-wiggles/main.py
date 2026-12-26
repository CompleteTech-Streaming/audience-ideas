"""Advent Calendar Door 06: A stocking that wiggles, then a kitten peeks out."""

from __future__ import annotations

import argparse
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_HOME = "\033[2J\033[H"
HOME = "\033[H"


class Canvas:
    """Fixed-size 2D character and ANSI-style buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.styles: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        """Place a single character with optional ANSI style if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.styles[y][x] = style

    def text(self, x: int, y: int, s: str, style: str = "", skip_space: bool = False) -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(s):
            if skip_space and ch == " ":
                continue
            self.put(x + i, y, ch, style)

    def render(self) -> str:
        """Render the buffer to an ANSI-colored string of at most WIDTH x HEIGHT."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_styles = self.styles[y]
            out: list[str] = []
            cur_style = ""
            for x in range(self.width):
                st = row_styles[x]
                ch = row_chars[x]
                if st != cur_style:
                    if cur_style:
                        out.append(RESET)
                    if st:
                        out.append(st)
                    cur_style = st
                out.append(ch)
            if cur_style:
                out.append(RESET)
            lines.append("".join(out))
        return "\n".join(lines)


def draw_backdrop(canvas: Canvas, tick: int) -> None:
    """Draw the cozy mantelpiece, pine garland, twinkling lights, and hearth."""
    # Top garland & fairy lights (row 0)
    lights_colors = [BRIGHT_RED, BRIGHT_YELLOW, BRIGHT_GREEN, BRIGHT_CYAN, BRIGHT_MAGENTA]
    garland = "~*" * (WIDTH // 2)
    for x, ch in enumerate(garland[:WIDTH]):
        if ch == "*":
            phase = (x // 2 + tick // 3) % len(lights_colors)
            is_lit = (x + tick // 2) % 3 != 0
            style = (BOLD + lights_colors[phase]) if is_lit else (DIM + lights_colors[phase])
            canvas.put(x, 0, "*", style)
        else:
            canvas.put(x, 0, ch, GREEN)

    # Wooden mantel shelf (rows 1-2)
    canvas.text(0, 1, "╔" + "═" * (WIDTH - 2) + "╗", YELLOW)
    canvas.text(0, 2, "╚" + "═" * 20 + "╤" + "═" * (WIDTH - 23) + "╝", YELLOW)

    # Advent Door 06 tag on the left of the mantel, candle & holly on the right
    canvas.text(3, 1, "[ Door 06 ]", BOLD + BRIGHT_WHITE)
    flame = "▲" if tick % 4 < 2 else "△"
    canvas.text(46, 0, flame, BOLD + BRIGHT_YELLOW)
    canvas.text(45, 1, "[|]", BRIGHT_RED)
    canvas.text(50, 1, "*~*", BOLD + GREEN)

    # Golden hook hanging from the mantel at x=21 (clear of the kitten's head)
    canvas.put(21, 3, "│", BOLD + BRIGHT_YELLOW)
    canvas.put(21, 4, "│", BOLD + BRIGHT_YELLOW)
    canvas.put(21, 5, "│", BOLD + BRIGHT_YELLOW)
    canvas.text(21, 6, "╰─", BOLD + BRIGHT_YELLOW)

    # Soft drifting snow / cozy sparkles in the background
    sparkles = [
        (6, 5), (12, 8), (4, 12), (10, 15),
        (48, 5), (53, 9), (47, 13), (54, 15),
    ]
    for idx, (sx, sy) in enumerate(sparkles):
        drift_y = (sy + (tick // 4 + idx) % 3) % 13 + 3
        ch = "·" if (idx + tick // 3) % 2 == 0 else "✦"
        style = (DIM + BRIGHT_CYAN) if ch == "·" else (DIM + BRIGHT_WHITE)
        canvas.put(sx, drift_y, ch, style)

    # Little wrapped gift box on the hearth (bottom-left)
    canvas.text(4, 14, "╭─┴─╮", BRIGHT_GREEN)
    canvas.text(4, 15, "│ ┼ │", BRIGHT_GREEN)
    canvas.put(6, 15, "┼", BOLD + BRIGHT_RED)
    canvas.text(4, 16, "╰───╯", BRIGHT_GREEN)

    # Warm hearth floor at the bottom (row 17)
    canvas.text(0, 17, "─" * WIDTH, DIM + YELLOW)
    canvas.text(2, 17, " ❄  Cozy Advent Hearth  ❄ ", BRIGHT_CYAN)


def draw_stocking(canvas: Canvas, dx: int = 0, wiggle_dir: int = 0) -> None:
    """Draw the Christmas stocking centered around x=28 + dx, rows 6-16."""
    cx = 28 + dx

    # Fluffy white cuff (rows 6-7)
    canvas.text(cx - 5, 6, "╭~~~~~~~~~╮", BOLD + BRIGHT_WHITE)
    canvas.text(cx - 5, 7, "╰░░░░░░░░░╯", BOLD + BRIGHT_WHITE)

    # Red stocking leg with festive snowflake/stripe pattern (rows 8-12)
    left_edge = "/" if wiggle_dir > 0 else ("\\" if wiggle_dir < 0 else "│")
    right_edge = "/" if wiggle_dir > 0 else ("\\" if wiggle_dir < 0 else "│")

    leg_rows = [
        (8, f"{left_edge} *  *  * {right_edge}"),
        (9, f"{left_edge}~~~~~~~~~{right_edge}"),
        (10, f"{left_edge}  *   *  {right_edge}"),
        (11, f"{left_edge}~~~~~~~~~{right_edge}"),
        (12, f"{left_edge} *  *  * {right_edge}"),
    ]
    for row_y, row_str in leg_rows:
        for i, ch in enumerate(row_str):
            if ch == "*":
                canvas.put(cx - 5 + i, row_y, ch, BOLD + BRIGHT_WHITE)
            elif ch == "~":
                canvas.put(cx - 5 + i, row_y, ch, BRIGHT_YELLOW)
            else:
                canvas.put(cx - 5 + i, row_y, ch, BOLD + BRIGHT_RED)

    # Heel and foot curving to the right (rows 13-16)
    canvas.text(cx - 5, 13, "│         ╰────╮", BOLD + BRIGHT_RED)
    canvas.text(cx - 5, 14, "│░░            ╰──╮", BOLD + BRIGHT_RED)
    canvas.text(cx - 4, 14, "░░", BOLD + BRIGHT_WHITE)
    canvas.text(cx - 5, 15, "╰──╮     *   *  ░░│", BOLD + BRIGHT_RED)
    canvas.text(cx + 11, 15, "░░", BOLD + BRIGHT_WHITE)
    canvas.text(cx - 2, 16, "╰─────────────░░╯", BOLD + BRIGHT_RED)
    canvas.text(cx + 12, 16, "░░", BOLD + BRIGHT_WHITE)

    # Wiggle motion lines around the stocking
    if wiggle_dir < 0:
        canvas.text(cx - 8, 8, "((", BOLD + BRIGHT_YELLOW)
        canvas.text(cx - 8, 11, "((", BOLD + BRIGHT_YELLOW)
    elif wiggle_dir > 0:
        canvas.text(cx + 7, 8, "))", BOLD + BRIGHT_YELLOW)
        canvas.text(cx + 7, 11, "))", BOLD + BRIGHT_YELLOW)


def draw_kitten(
    canvas: Canvas,
    peek_level: int = 2,
    blink: bool = False,
    dx: int = 0,
) -> None:
    """Draw the kitten peeking out of the stocking cuff.

    peek_level:
      0 = hidden
      1 = just ear tips peeking over row 5
      2 = full head and tiny paws resting on the cuff
    """
    if peek_level <= 0:
        return

    cx = 28 + dx
    fur = BOLD + BRIGHT_YELLOW
    ear_inner = BRIGHT_MAGENTA
    eye_style = BOLD + BRIGHT_CYAN
    nose_style = BOLD + BRIGHT_MAGENTA
    paw_style = BOLD + BRIGHT_WHITE

    if peek_level == 1:
        # Just two cute ears peeking above the cuff
        canvas.text(cx - 3, 5, "/\\   /\\", fur, skip_space=True)
        return

    # Full head peeking out cleanly below the mantel (rows 3-6)
    canvas.text(cx - 3, 3, "/\\___/\\", fur, skip_space=True)
    if blink:
        canvas.text(cx - 4, 4, "( - ᴥ - )", fur)
        canvas.put(cx - 2, 4, "-", eye_style)
        canvas.put(cx + 2, 4, "-", eye_style)
        canvas.put(cx, 4, "ᴥ", nose_style)
    else:
        canvas.text(cx - 4, 4, "( o ᴥ o )", fur)
        canvas.put(cx - 2, 4, "o", eye_style)
        canvas.put(cx + 2, 4, "o", eye_style)
        canvas.put(cx, 4, "ᴥ", nose_style)

    # Whiskers & smile
    canvas.text(cx - 5, 5, "=(  ω  )=", fur, skip_space=True)
    canvas.put(cx - 5, 5, "=", DIM + BRIGHT_WHITE)
    canvas.put(cx + 3, 5, "=", DIM + BRIGHT_WHITE)
    canvas.put(cx - 1, 5, "ω", ear_inner)

    # Tiny paws resting on the fluffy cuff (row 6)
    canvas.text(cx - 3, 6, "m", paw_style)
    canvas.text(cx + 2, 6, "m", paw_style)


def draw_speech(canvas: Canvas, text: str, x: int, y: int, style: str = BOLD + BRIGHT_WHITE) -> None:
    """Draw a small speech bubble."""
    bubble_top = "╭" + "─" * (len(text) + 2) + "╮"
    bubble_mid = "│ " + text + " │"
    bubble_bot = "╰" + "─" * (len(text) + 2) + "╯"
    canvas.text(x, y, bubble_top, BRIGHT_CYAN)
    canvas.text(x, y + 1, bubble_mid, BRIGHT_CYAN)
    canvas.text(x + 2, y + 1, text, style)
    canvas.text(x, y + 2, bubble_bot, BRIGHT_CYAN)


def build_frame(frame_idx: int) -> str:
    """Build a single animation frame (36-frame loop)."""
    canvas = Canvas(WIDTH, HEIGHT)
    step = frame_idx % 36

    draw_backdrop(canvas, frame_idx)

    # Phases:
    #  0..5:   Still stocking
    #  6..15:  Stocking wiggles left and right!
    # 16..19:  Ears peek up!
    # 20..35:  Kitten peeks out, blinks, and says "Mew! ♥"
    if step < 6:
        draw_stocking(canvas, dx=0, wiggle_dir=0)
    elif step < 16:
        wiggle_seq = [-1, -1, 0, 1, 1, 0, -2, -1, 1, 2]
        dx = wiggle_seq[step - 6]
        wdir = -1 if dx < 0 else (1 if dx > 0 else 0)
        draw_stocking(canvas, dx=dx, wiggle_dir=wdir)
        if step >= 10:
            draw_speech(canvas, "*wiggle*", 38, 6, BOLD + BRIGHT_YELLOW)
    elif step < 20:
        dx = -1 if step % 2 == 0 else 1
        draw_stocking(canvas, dx=dx, wiggle_dir=dx)
        draw_kitten(canvas, peek_level=1, dx=dx)
        draw_speech(canvas, "rustle..", 38, 5, BRIGHT_YELLOW)
    else:
        draw_stocking(canvas, dx=0, wiggle_dir=0)
        blink = step in (25, 26, 32)
        draw_kitten(canvas, peek_level=2, blink=blink, dx=0)
        draw_speech(canvas, "Mew! ♥", 37, 3, BOLD + BRIGHT_MAGENTA)

    return canvas.render()


def render_once() -> str:
    """Return the finished picture for --once mode."""
    # Frame 22 shows the stocking settled and the kitten peeking out brightly.
    return build_frame(22)


def run_animation(fps: float = 6.0) -> None:
    """Run the looping terminal animation until Ctrl+C."""
    delay = 1.0 / fps
    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    frame = 0
    try:
        while True:
            sys.stdout.write(HOME + build_frame(frame) + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the advent door scene."""
    parser = argparse.ArgumentParser(
        description="Advent Door 06: A stocking that wiggles, then a kitten peeks out."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_once() + "\n")
        sys.stdout.flush()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
