"""Two mice sharing a candlelit dinner inside a teacup."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from typing import NamedTuple

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

# ANSI 256-colour helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"


def fg(code: int) -> str:
    return f"\x1b[38;5;{code}m"


def fg_bold(code: int) -> str:
    return f"\x1b[1;38;5;{code}m"


# Colour palette (256-colour)
C_STAR = fg(229)        # soft starlight yellow
C_MOON = fg_bold(222)   # warm moon gold
C_DIM_SKY = fg(60)      # twilight blue-grey
C_HALO_IN = fg(222)     # warm inner candlelight
C_HALO_OUT = fg(179)    # soft outer candlelight
C_FLAME_HOT = fg_bold(226)  # bright yellow flame
C_FLAME_MID = fg_bold(214)  # amber orange flame
C_FLAME_TIP = fg_bold(202)  # warm orange-red tip
C_CANDLE = fg(255)      # cream/white wax
C_HOLDER = fg(178)      # brass holder
C_CUP = fg(153)         # porcelain pale blue
C_CUP_RIM = fg_bold(195)    # bright porcelain rim
C_CUP_TRIM = fg(117)    # teacup decorative trim
C_SAUCER = fg(110)      # saucer blue-grey
C_MOUSE = fg(252)       # soft light grey/white fur
C_EAR = fg(218)         # pink inner ear
C_NOSE = fg(211)        # rosy pink nose
C_WHISKER = fg(246)     # silver whiskers
C_SCARF_L = fg_bold(196)    # festive red bow/scarf
C_SCARF_R = fg_bold(35)     # festive green bow/scarf
C_TABLE = fg(223)       # warm cream tablecloth
C_TABLE_TRIM = fg(167)  # red-rose cloth trim
C_CHEESE = fg_bold(220) # golden cheese
C_STEAM = fg(250)       # soft steam
C_HEART = fg_bold(205)  # warm pink heart
C_TEXT = fg(223)        # warm cream text


class Span(NamedTuple):
    x: int
    y: int
    text: str
    color: str = ""


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return the visible character count of a string."""
    return len(strip_ansi(text))


class Canvas:
    """Fixed-size 60x18 character + colour cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw text starting at (x, y), clipping to canvas bounds."""
        if not (0 <= y < self.height):
            return
        for i, ch in enumerate(text):
            cx = x + i
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def put_spans(self, spans: list[Span]) -> None:
        for span in spans:
            self.put(span.x, span.y, span.text, span.color)

    def render(self) -> list[str]:
        """Render the canvas into a list of ANSI-coloured lines."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            # Trim trailing spaces for cleaner output while preserving exact layout
            last = self.width - 1
            while last >= 0 and row_chars[last] == " ":
                last -= 1
            if last < 0:
                lines.append("")
                continue
            parts: list[str] = []
            cur_color = ""
            for x in range(last + 1):
                c = row_colors[x]
                if c != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if c:
                        parts.append(c)
                    cur_color = c
                parts.append(row_chars[x])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


# Background stars: (x, y, phase_offset, glyphs)
STARS = [
    (3, 1, 0, ("·", "✦", "·", " ")),
    (11, 2, 2, ("·", "*", "·", "·")),
    (15, 0, 1, ("✦", "·", "*", "·")),
    (42, 1, 3, ("·", "*", "✦", "·")),
    (53, 0, 1, ("*", "·", "✦", "·")),
    (56, 3, 2, ("·", "✦", "·", " ")),
    (6, 5, 3, ("·", " ", "·", "*")),
    (55, 6, 0, ("·", "*", "·", " ")),
    (4, 11, 1, ("·", " ", "✦", " ")),
    (56, 13, 2, ("·", "✦", "·", " ")),
]


def draw_background(canvas: Canvas, tick: int) -> None:
    """Draw twilight sky, crescent moon, and twinkling stars."""
    # Crescent moon in upper left
    canvas.put(4, 1, "☾", C_MOON)

    # Subtle title at top center
    canvas.put(19, 0, "~ Candlelit Teacup ~", C_TEXT)

    for sx, sy, offset, glyphs in STARS:
        ch = glyphs[(tick // 2 + offset) % len(glyphs)]
        if ch != " ":
            color = C_STAR if ch in ("✦", "*") else C_DIM_SKY
            canvas.put(sx, sy, ch, color)


def draw_teacup(canvas: Canvas) -> None:
    """Draw the porcelain teacup and saucer."""
    # Teacup interior spans x=10..47, rim at y=7, bottom at y=15, saucer at y=16
    # Rim
    canvas.put(8, 7, "╭", C_CUP_RIM)
    canvas.put(9, 7, "─" * 40, C_CUP_RIM)
    canvas.put(49, 7, "╮", C_CUP_RIM)

    # Side walls narrowing gently toward the base
    walls = [
        (8, 8, "│", 49, "│"),
        (8, 9, "│", 49, "│"),
        (9, 10, "│", 48, "│"),
        (9, 11, "│", 48, "│"),
        (10, 12, "╰", 47, "╯"),
        (11, 13, "╰", 46, "╯"),
        (12, 14, "╰", 45, "╯"),
    ]
    for lx, y, lch, rx, rch in walls:
        canvas.put(lx, y, lch, C_CUP)
        canvas.put(rx, y, rch, C_CUP)

    # Fill cup base & decorative porcelain band
    canvas.put(13, 14, "─" * 32, C_CUP)
    canvas.put(14, 13, "· ❄ · ✿ · ❄ · ✦ · ❄ · ✿ · ❄ ·", C_CUP_TRIM)

    # Teacup handle on the right
    canvas.put(50, 8, "─╮", C_CUP_RIM)
    canvas.put(51, 9, " │", C_CUP)
    canvas.put(51, 10, " │", C_CUP)
    canvas.put(49, 11, "──╯", C_CUP)

    # Cup foot
    canvas.put(17, 15, "╰", C_SAUCER)
    canvas.put(18, 15, "─" * 22, C_SAUCER)
    canvas.put(40, 15, "╯", C_SAUCER)

    # Saucer
    canvas.put(6, 16, "╰", C_CUP_RIM)
    canvas.put(7, 16, "═" * 44, C_SAUCER)
    canvas.put(51, 16, "╯", C_CUP_RIM)
    canvas.put(12, 17, "─" * 34, C_DIM_SKY)


def draw_table_and_candle(canvas: Canvas, tick: int) -> None:
    """Draw the tiny dinner table, plates of cheese, steaming cocoa, and candle."""
    # Tablecloth top at y=10, x=23..34
    canvas.put(23, 10, "╭──────────╮", C_TABLE)
    canvas.put(23, 11, "│", C_TABLE)
    canvas.put(24, 11, "~~~~~~~~~~", C_TABLE_TRIM)
    canvas.put(34, 11, "│", C_TABLE)
    canvas.put(24, 12, "└────────┘", C_TABLE)

    # Cheese wedges on tiny plates (y=9)
    canvas.put(24, 9, "◺", C_CHEESE)
    canvas.put(25, 9, "·", C_TABLE)
    canvas.put(32, 9, "·", C_TABLE)
    canvas.put(33, 9, "◿", C_CHEESE)

    # Tiny steaming cups on table edges
    steam_frame = (tick // 2) % 3
    steam_l = ("~", "≈", ":")[steam_frame]
    steam_r = (":", "~", "≈")[steam_frame]
    canvas.put(24, 8, steam_l, C_STEAM)
    canvas.put(33, 8, steam_r, C_STEAM)

    # Candle holder & wax at center x=28..29
    canvas.put(27, 9, "╰─╯", C_HOLDER)
    canvas.put(28, 8, "┃", C_CANDLE)
    canvas.put(29, 8, "╷", C_CANDLE)
    canvas.put(28, 7, "┃", C_CANDLE)

    # Animated candle flame at y=5..6
    flame_phase = tick % 4
    if flame_phase == 0:
        canvas.put(28, 5, "▲", C_FLAME_TIP)
        canvas.put(28, 6, "♦", C_FLAME_HOT)
    elif flame_phase == 1:
        canvas.put(28, 5, "╱", C_FLAME_TIP)
        canvas.put(28, 6, "◈", C_FLAME_MID)
    elif flame_phase == 2:
        canvas.put(28, 5, "✦", C_FLAME_HOT)
        canvas.put(28, 6, "♦", C_FLAME_MID)
    else:
        canvas.put(28, 5, "╲", C_FLAME_TIP)
        canvas.put(28, 6, "◈", C_FLAME_HOT)

    # Warm candlelight halo around the flame
    halo_on = (tick % 2) == 0
    halo_in = "·" if halo_on else "˙"
    halo_out = "˙" if halo_on else "·"
    canvas.put(26, 5, halo_in, C_HALO_IN)
    canvas.put(30, 5, halo_in, C_HALO_IN)
    canvas.put(26, 6, halo_out, C_HALO_OUT)
    canvas.put(30, 6, halo_out, C_HALO_OUT)
    canvas.put(28, 4, halo_in, C_HALO_IN)


def draw_mice(canvas: Canvas, tick: int) -> None:
    """Draw the two mice sitting inside the teacup facing each other."""
    blink = (tick % 12) == 11
    ear_bob = (tick // 4) % 2
    tail_wag = (tick // 3) % 2

    eye_l = "^" if blink else "•"
    eye_r = "^" if blink else "•"

    # Left mouse (x=10..20, y=7..11)
    # Ears
    canvas.put(13, 7, "(", C_MOUSE)
    canvas.put(14, 7, "o" if ear_bob == 0 else "ө", C_EAR)
    canvas.put(15, 7, ")(", C_MOUSE)
    canvas.put(17, 7, "o", C_EAR)
    canvas.put(18, 7, ")", C_MOUSE)

    # Head
    canvas.put(13, 8, "(", C_MOUSE)
    canvas.put(14, 8, " ", C_MOUSE)
    canvas.put(15, 8, eye_l, C_MOUSE)
    canvas.put(16, 8, ".", C_MOUSE)
    canvas.put(17, 8, eye_l, C_MOUSE)
    canvas.put(18, 8, ")", C_MOUSE)
    canvas.put(19, 8, "°", C_NOSE)
    canvas.put(20, 8, "=", C_WHISKER)

    # Body & festive bow
    canvas.put(12, 9, "/", C_MOUSE)
    canvas.put(13, 9, " ", C_MOUSE)
    canvas.put(14, 9, "⋈", C_SCARF_L)
    canvas.put(15, 9, " ", C_MOUSE)
    canvas.put(16, 9, "╰─o", C_MOUSE)

    canvas.put(12, 10, "(    )", C_MOUSE)
    canvas.put(13, 11, "╰──╯", C_SAUCER)

    # Tail
    canvas.put(10, 10, "╭─" if tail_wag == 0 else "╰─", C_EAR)

    # Right mouse (x=37..47, y=7..11)
    # Ears
    canvas.put(39, 7, "(", C_MOUSE)
    canvas.put(40, 7, "o", C_EAR)
    canvas.put(41, 7, ")(", C_MOUSE)
    canvas.put(43, 7, "o" if ear_bob == 0 else "ө", C_EAR)
    canvas.put(44, 7, ")", C_MOUSE)

    # Head
    canvas.put(37, 8, "=", C_WHISKER)
    canvas.put(38, 8, "°", C_NOSE)
    canvas.put(39, 8, "(", C_MOUSE)
    canvas.put(40, 8, eye_r, C_MOUSE)
    canvas.put(41, 8, ".", C_MOUSE)
    canvas.put(42, 8, eye_r, C_MOUSE)
    canvas.put(43, 8, " ", C_MOUSE)
    canvas.put(44, 8, ")", C_MOUSE)

    # Body & festive bow
    canvas.put(39, 9, "o─╯", C_MOUSE)
    canvas.put(42, 9, " ", C_MOUSE)
    canvas.put(43, 9, "⋈", C_SCARF_R)
    canvas.put(44, 9, " ", C_MOUSE)
    canvas.put(45, 9, "\\", C_MOUSE)

    canvas.put(40, 10, "(    )", C_MOUSE)
    canvas.put(41, 11, "╰──╯", C_SAUCER)

    # Tail
    canvas.put(46, 10, "─╮" if tail_wag == 0 else "─╯", C_EAR)

    # Floating heart above the candlelit table
    heart_y = 3 if (tick % 6) < 3 else 2
    if (tick % 6) != 5:
        canvas.put(28, heart_y, "♥", C_HEART)


def render_frame(tick: int = 0) -> list[str]:
    """Build and render a single 60x18 frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_background(canvas, tick)
    draw_teacup(canvas)
    draw_table_and_candle(canvas, tick)
    draw_mice(canvas, tick)
    return canvas.render()


def run_once() -> None:
    """Print one finished picture in colour and exit."""
    lines = render_frame(tick=0)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 5.0) -> None:
    """Run the endless terminal animation until interrupted."""
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    previous_handler = signal.signal(signal.SIGINT, handle_sigint)
    delay = 1.0 / fps
    tick = 0

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        while running:
            frame = "\n".join(render_frame(tick))
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Two mice sharing a candlelit dinner inside a teacup."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
