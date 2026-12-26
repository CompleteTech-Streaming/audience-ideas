#!/usr/bin/env python3
"""A toy robot wrapping presents on a workbench (60x18 terminal animation)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import sys
import time

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

# Standard 16-color + bright ANSI codes for wide terminal compatibility.
FG_BLACK = "\x1b[30m"
FG_RED = "\x1b[31m"
FG_GREEN = "\x1b[32m"
FG_YELLOW = "\x1b[33m"
FG_BLUE = "\x1b[34m"
FG_MAGENTA = "\x1b[35m"
FG_CYAN = "\x1b[36m"
FG_WHITE = "\x1b[37m"

FG_B_BLACK = "\x1b[90m"
FG_B_RED = "\x1b[91m"
FG_B_GREEN = "\x1b[92m"
FG_B_YELLOW = "\x1b[93m"
FG_B_BLUE = "\x1b[94m"
FG_B_MAGENTA = "\x1b[95m"
FG_B_CYAN = "\x1b[96m"
FG_B_WHITE = "\x1b[97m"


@dataclass(frozen=True)
class Toy:
    name: str
    top: str
    bottom: str
    color: str


@dataclass(frozen=True)
class WrapStyle:
    name: str
    paper_color: str
    ribbon_name: str
    ribbon_color: str


TOYS: tuple[Toy, ...] = (
    Toy("Duck", "  _  ", ">(.)>", BOLD + FG_B_YELLOW),
    Toy("Bot", " [o] ", " /|\\ ", BOLD + FG_B_CYAN),
    Toy("Teddy", ' (") ', " / \\ ", FG_YELLOW),
    Toy("Rocket", " /^\\ ", " |=| ", BOLD + FG_B_RED),
    Toy("Star", " .*. ", " /_\\ ", BOLD + FG_B_YELLOW),
)

WRAP_STYLES: tuple[WrapStyle, ...] = (
    WrapStyle("Crimson", BOLD + FG_RED, "Gold", BOLD + FG_B_YELLOW),
    WrapStyle("Emerald", BOLD + FG_GREEN, "Crimson", BOLD + FG_B_RED),
    WrapStyle("Cobalt", BOLD + FG_BLUE, "Silver", BOLD + FG_B_WHITE),
    WrapStyle("Plum", BOLD + FG_MAGENTA, "Gold", BOLD + FG_B_YELLOW),
)

# Phases in one 40-frame wrapping cycle.
CYCLE_LEN = 40
ONCE_FRAME = 27  # Peak moment: bright wrapped present with bow and sparkles.


class Canvas:
    """Fixed-size 60x18 character + ANSI style buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.styles: list[list[str]] = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.styles[y][x] = style

    def text(self, x: int, y: int, s: str, style: str = "") -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, style)

    def render_lines(self, color: bool = True) -> list[str]:
        lines: list[str] = []
        for y in range(self.height):
            if not color:
                lines.append("".join(self.chars[y]))
                continue
            out: list[str] = []
            cur_style = ""
            for x in range(self.width):
                st = self.styles[y][x]
                if st != cur_style:
                    if cur_style:
                        out.append(RESET)
                    if st:
                        out.append(st)
                    cur_style = st
                out.append(self.chars[y][x])
            if cur_style:
                out.append(RESET)
            lines.append("".join(out))
        return lines

    def render(self, color: bool = True) -> str:
        return "\n".join(self.render_lines(color=color))


def strip_ansi(text: str) -> str:
    """Remove ANSI CSI color sequences from text."""
    return ANSI_RE.sub("", text)


def _draw_frame(canvas: Canvas, frame: int, wrapped_count: int, footer_hint: str) -> None:
    border_style = FG_CYAN
    # Outer box
    canvas.put(0, 0, "╭", border_style)
    canvas.text(1, 0, "─" * (WIDTH - 2), border_style)
    canvas.put(WIDTH - 1, 0, "╮", border_style)

    for y in range(1, HEIGHT - 1):
        canvas.put(0, y, "│", border_style)
        canvas.put(WIDTH - 1, y, "│", border_style)

    canvas.put(0, HEIGHT - 1, "╰", border_style)
    canvas.text(1, HEIGHT - 1, "─" * (WIDTH - 2), border_style)
    canvas.put(WIDTH - 1, HEIGHT - 1, "╯", border_style)

    # Title & wrapped counter
    canvas.text(2, 0, " ROBO-WRAP 3000 ", BOLD + FG_B_YELLOW)
    count_str = f"[ WRAPPED: {wrapped_count:02d} ]"
    canvas.text(WIDTH - 2 - len(count_str), 0, count_str, BOLD + FG_B_GREEN)

    # Twinkling fairy lights along the top bar
    light_colors = (BOLD + FG_B_RED, BOLD + FG_B_GREEN, BOLD + FG_B_YELLOW, BOLD + FG_B_CYAN)
    lights_x = 22
    for i in range(5):
        ch = "✦" if (i + frame // 3) % 2 == 0 else "*"
        col = light_colors[(i + frame // 4) % len(light_colors)]
        canvas.put(lights_x + i * 3, 0, ch, col)

    # Pegboard tools (top-left) and ribbon spools (top-right)
    canvas.text(2, 1, "Tools:", DIM + FG_WHITE)
    canvas.text(9, 1, "✂", BOLD + FG_B_WHITE)
    canvas.text(11, 1, "[=]", FG_YELLOW)
    canvas.text(15, 1, "/‾\\", FG_B_CYAN)

    canvas.text(40, 1, "Ribbons:", DIM + FG_WHITE)
    canvas.text(49, 1, "(R)", BOLD + FG_B_RED)
    canvas.text(52, 1, "(G)", BOLD + FG_B_GREEN)
    canvas.text(55, 1, "(B)", BOLD + FG_B_BLUE)

    # Footer hint
    if footer_hint:
        hint = f" {footer_hint} "
        canvas.text(WIDTH - 2 - len(hint), HEIGHT - 1, hint, DIM + FG_WHITE)


def _draw_workbench(canvas: Canvas) -> None:
    wood = FG_YELLOW
    wood_dark = DIM + FG_YELLOW
    # Bench top at y=12
    canvas.text(2, 12, "═" * 56, BOLD + wood)
    canvas.text(4, 12, "═[ IN ]═", BOLD + FG_B_CYAN)
    canvas.text(23, 12, "═[ WORK MAT ]═", BOLD + FG_B_WHITE)
    canvas.text(45, 12, "═[ OUT ]═", BOLD + FG_B_GREEN)

    # Bench apron & drawers at y=13..14
    canvas.text(3, 13, "║", wood)
    canvas.text(5, 13, "[PAPER ROLL]", FG_MAGENTA)
    canvas.text(20, 13, "│", wood_dark)
    canvas.text(24, 13, "[ TAPE ]  [ BOWS ]", FG_CYAN)
    canvas.text(44, 13, "│", wood_dark)
    canvas.text(46, 13, "[READY]", FG_GREEN)
    canvas.text(56, 13, "║", wood)

    canvas.text(3, 14, "║" + "─" * 16 + "┴" + "─" * 23 + "┴" + "─" * 11 + "║", wood_dark)


def _draw_toy(canvas: Canvas, x: int, y: int, toy: Toy) -> None:
    canvas.text(x, y, toy.top, toy.color)
    canvas.text(x, y + 1, toy.bottom, toy.color)


def _draw_wrapped_box(
    canvas: Canvas,
    x: int,
    y: int,
    style: WrapStyle,
    with_bow: bool = True,
    with_tape: bool = False,
) -> None:
    # 7x3 present box + optional bow on row y-1
    p = style.paper_color
    r = style.ribbon_color
    if with_bow:
        canvas.text(x + 2, y - 1, ">o<", r)
    elif with_tape:
        canvas.text(x + 2, y - 1, "[=]", BOLD + FG_B_WHITE)

    canvas.text(x, y, "┌──", p)
    canvas.put(x + 3, y, "┬" if with_bow else "─", r if with_bow else p)
    canvas.text(x + 4, y, "──┐", p)

    canvas.text(x, y + 1, "│░░", p)
    canvas.put(x + 3, y + 1, "│" if with_bow else "░", r if with_bow else p)
    canvas.text(x + 4, y + 1, "░░│", p)

    canvas.text(x, y + 2, "└──", p)
    canvas.put(x + 3, y + 2, "┴" if with_bow else "─", r if with_bow else p)
    canvas.text(x + 4, y + 2, "──┘", p)


def _draw_finished_stack(canvas: Canvas, wrapped_count: int) -> None:
    # Show up to 2 stacked presents on the right OUT pad (x=45..53, y=9..11 and y=6..8)
    if wrapped_count >= 1:
        st1 = WRAP_STYLES[(wrapped_count - 1) % len(WRAP_STYLES)]
        _draw_wrapped_box(canvas, 46, 9, st1, with_bow=True)
    if wrapped_count >= 2:
        st2 = WRAP_STYLES[(wrapped_count - 2) % len(WRAP_STYLES)]
        # Smaller 5x2 present perched on top
        p = st2.paper_color
        r = st2.ribbon_color
        canvas.text(48, 5, ">o<", r)
        canvas.text(47, 6, "┌─", p)
        canvas.put(49, 6, "┬", r)
        canvas.text(50, 6, "─┐", p)
        canvas.text(47, 7, "└─", p)
        canvas.put(49, 7, "┴", r)
        canvas.text(50, 7, "─┘", p)


def _draw_robot(
    canvas: Canvas,
    frame: int,
    eyes: str,
    left_arm: str,
    right_arm: str,
    chest_bar: str,
    heart: bool = False,
) -> None:
    metal = BOLD + FG_B_CYAN
    trim = FG_CYAN
    eye_col = BOLD + FG_B_YELLOW

    # Antenna (y=2)
    ant_ch = "✦" if (frame % 6 < 3) else "o"
    ant_col = BOLD + FG_B_RED if (frame % 6 < 3) else BOLD + FG_B_YELLOW
    canvas.put(30, 2, ant_ch, ant_col)

    # Head (y=3..5, centered around x=30)
    canvas.text(26, 3, "┌───┴───┐", metal)
    canvas.text(26, 4, "│ ", metal)
    canvas.text(28, 4, eyes, eye_col)
    canvas.text(33, 4, " │", metal)
    canvas.text(26, 5, "╰──┬─┬──╯", trim)

    # Torso (y=6..8)
    canvas.text(25, 6, "┌─────────┐", metal)
    canvas.text(25, 7, "│ ", metal)
    if heart:
        canvas.text(27, 7, " <3  <3", BOLD + FG_B_RED)
    else:
        canvas.text(27, 7, chest_bar, BOLD + FG_B_GREEN)
    canvas.text(34, 7, " │", metal)
    canvas.text(25, 8, "└─────────┘", trim)

    # Arms
    if left_arm == "pick":
        canvas.text(14, 7, "╭──────────", trim)
        canvas.text(14, 8, "┴", BOLD + FG_B_WHITE)
    elif left_arm == "work":
        canvas.text(23, 7, "╭─", trim)
        canvas.put(23, 8, "│", trim)
        canvas.put(23, 9, "╰", BOLD + FG_B_WHITE)
    else:
        canvas.text(23, 7, "╭─", trim)
        canvas.put(23, 8, "│", trim)

    if right_arm == "deliver":
        canvas.text(36, 7, "────────╮", trim)
        canvas.put(44, 8, "┴", BOLD + FG_B_WHITE)
    elif right_arm == "work":
        canvas.text(36, 7, "─╮", trim)
        canvas.put(37, 8, "│", trim)
        canvas.put(37, 9, "╯", BOLD + FG_B_WHITE)
    else:
        canvas.text(36, 7, "─╮", trim)
        canvas.put(37, 8, "│", trim)


def render_frame(step: int, once: bool = False) -> str:
    """Render a single 60x18 frame for the given animation step."""
    canvas = Canvas(WIDTH, HEIGHT)
    cycle_idx = step // CYCLE_LEN
    phase = step % CYCLE_LEN

    # Start with 2 presents already wrapped in --once mode so the stack looks lively.
    base_count = 2 if once else 0
    wrapped_count = base_count + cycle_idx
    if phase >= 36:
        wrapped_count += 1

    toy = TOYS[cycle_idx % len(TOYS)]
    next_toy = TOYS[(cycle_idx + 1) % len(TOYS)]
    style = WRAP_STYLES[cycle_idx % len(WRAP_STYLES)]

    footer = "Christmas Workshop" if once else "Ctrl+C to exit"
    _draw_frame(canvas, step, wrapped_count, footer)
    _draw_workbench(canvas)
    _draw_finished_stack(canvas, wrapped_count)

    # Determine robot pose, toy/box position, and status message by phase
    eyes = "o   o"
    left_arm = "idle"
    right_arm = "idle"
    heart = False
    progress = int((phase / (CYCLE_LEN - 1)) * 100)

    if phase < 6:
        eyes = "<   <"
        left_arm = "pick"
        status = f"Picking up {toy.name} from IN tray..."
    elif phase < 12:
        eyes = "o   o"
        left_arm = "work"
        right_arm = "work"
        status = f"Rolling out {style.name} paper..."
    elif phase < 19:
        eyes = "-   -" if phase % 4 == 0 else "o   o"
        left_arm = "work"
        right_arm = "work"
        status = "Folding corners neatly..."
    elif phase < 24:
        eyes = "o   o"
        left_arm = "work"
        right_arm = "work"
        status = "Taping the top seam... *snip*"
    elif phase < 30:
        eyes = "^   ^"
        left_arm = "work"
        right_arm = "work"
        heart = True
        status = f"Tying a {style.ribbon_name} bow! Ta-da!"
    elif phase < 36:
        eyes = ">   >"
        right_arm = "deliver"
        status = "Sliding present to OUT stack..."
    else:
        eyes = "^   ^"
        heart = True
        status = f"Gift #{wrapped_count} ready! Next: {next_toy.name}"

    filled = round((progress / 100) * 7)
    chest_bar = "▓" * filled + "░" * (7 - filled)
    _draw_robot(canvas, step, eyes, left_arm, right_arm, chest_bar, heart=heart)

    # Draw toys, wrapping paper, and presents in the foreground on the workbench.
    if phase >= 6:
        _draw_toy(canvas, 6, 10, next_toy)

    if phase < 6:
        tx = 6 + phase * 3
        ty = 10 if phase in (0, 5) else 9
        _draw_toy(canvas, tx, ty, toy)
    elif phase < 12:
        _draw_toy(canvas, 28, 10, toy)
        roll_w = min(7, (phase - 5) + 1)
        canvas.text(27, 11, "░" * roll_w, style.paper_color)
    elif phase < 19:
        if phase < 15:
            _draw_toy(canvas, 28, 9, toy)
            canvas.text(27, 10, "/     \\", style.paper_color)
            canvas.text(27, 11, "└─────┘", style.paper_color)
        else:
            _draw_wrapped_box(canvas, 27, 9, style, with_bow=False)
    elif phase < 24:
        _draw_wrapped_box(canvas, 27, 9, style, with_bow=False, with_tape=True)
        if phase % 2 == 0:
            canvas.put(25, 9, "✧", BOLD + FG_B_YELLOW)
            canvas.put(35, 9, "✧", BOLD + FG_B_YELLOW)
    elif phase < 30:
        _draw_wrapped_box(canvas, 27, 9, style, with_bow=True)
        spark_col = BOLD + FG_B_YELLOW if phase % 2 == 0 else BOLD + FG_B_CYAN
        canvas.put(24, 9, "✦", spark_col)
        canvas.put(36, 9, "✦", spark_col)
        canvas.put(25, 10, "*", spark_col)
        canvas.put(35, 10, "*", spark_col)
    elif phase < 36:
        bx = 27 + (phase - 29) * 3
        _draw_wrapped_box(canvas, min(bx, 45), 9, style, with_bow=True)
    else:
        canvas.put(24, 4, "♪", BOLD + FG_B_YELLOW)
        canvas.put(36, 4, "♫", BOLD + FG_B_CYAN)

    # Row 15: Status & progress bar
    bar_fill = round((progress / 100) * 10)
    bar = "█" * bar_fill + "░" * (10 - bar_fill)
    canvas.text(3, 15, f"> {status:<36}", BOLD + FG_B_WHITE)
    canvas.text(41, 15, f"[{bar}] {progress:3d}%", BOLD + FG_B_GREEN)

    # Row 16: Info strip
    info = f"Wrapping: {toy.name:<6} | Paper: {style.name:<7} | Ribbon: {style.ribbon_name:<7}"
    canvas.text(3, 16, info, FG_CYAN)

    return canvas.render(color=True)


def run_animation(fps: float = 8.0) -> None:
    """Run the endless 60x18 animation until Ctrl+C."""
    delay = 1.0 / fps
    step = 0
    sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(step, once=False)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            step += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h\x1b[?1049l" + RESET)
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A toy robot wrapping presents on a workbench."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_frame(ONCE_FRAME, once=True) + "\n")
        sys.stdout.flush()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
