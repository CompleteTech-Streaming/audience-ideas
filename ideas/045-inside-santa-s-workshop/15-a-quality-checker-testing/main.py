#!/usr/bin/env python3
"""Santa's Workshop: A quality checker testing a jack-in-the-box."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME = "\x1b[H"

# Standard 16-color + bright ANSI foreground codes
FG = {
    "default": "",
    "black": "30",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "blue": "34",
    "magenta": "35",
    "cyan": "36",
    "white": "37",
    "gray": "90",
    "bright_red": "91",
    "bright_green": "92",
    "bright_yellow": "93",
    "bright_blue": "94",
    "bright_magenta": "95",
    "bright_cyan": "96",
    "bright_white": "97",
}


@dataclass(frozen=True)
class Style:
    fg: str = "default"
    bold: bool = False

    def code(self) -> str:
        parts = []
        if self.bold:
            parts.append("1")
        fg_code = FG.get(self.fg, "")
        if fg_code:
            parts.append(fg_code)
        if not parts:
            return ""
        return f"\x1b[{';'.join(parts)}m"


DEFAULT_STYLE = Style()


class Canvas:
    """Fixed-size 60x18 character and style buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.styles: list[list[Style]] = [
            [DEFAULT_STYLE] * width for _ in range(height)
        ]

    def put(
        self,
        x: int,
        y: int,
        text: str,
        fg: str = "default",
        bold: bool = False,
    ) -> None:
        if y < 0 or y >= self.height:
            return
        style = Style(fg=fg, bold=bold)
        for offset, ch in enumerate(text):
            cx = x + offset
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.styles[y][cx] = style

    def hline(
        self,
        x: int,
        y: int,
        length: int,
        ch: str = "─",
        fg: str = "default",
        bold: bool = False,
    ) -> None:
        self.put(x, y, ch * length, fg=fg, bold=bold)

    def box(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        fg: str = "default",
        bold: bool = False,
        double: bool = False,
    ) -> None:
        if w < 2 or h < 2:
            return
        if double:
            tl, tr, bl, br, hz, vt = "╔", "╗", "╚", "╝", "═", "║"
        else:
            tl, tr, bl, br, hz, vt = "┌", "┐", "└", "┘", "─", "│"
        self.put(x, y, tl + hz * (w - 2) + tr, fg=fg, bold=bold)
        for row in range(y + 1, y + h - 1):
            self.put(x, row, vt, fg=fg, bold=bold)
            self.put(x + w - 1, row, vt, fg=fg, bold=bold)
        self.put(x, y + h - 1, bl + hz * (w - 2) + br, fg=fg, bold=bold)

    def render(self, color: bool = True) -> str:
        lines: list[str] = []
        for y in range(self.height):
            if not color:
                lines.append("".join(self.chars[y]).rstrip())
                continue
            out: list[str] = []
            current_style = DEFAULT_STYLE
            row_chars = self.chars[y]
            row_styles = self.styles[y]
            end = self.width
            while (
                end > 0
                and row_chars[end - 1] == " "
                and row_styles[end - 1] == DEFAULT_STYLE
            ):
                end -= 1
            for x in range(end):
                st = row_styles[x]
                if st != current_style:
                    if current_style != DEFAULT_STYLE:
                        out.append(RESET)
                    code = st.code()
                    if code:
                        out.append(code)
                    current_style = st
                out.append(row_chars[x])
            if current_style != DEFAULT_STYLE:
                out.append(RESET)
            lines.append("".join(out))
        return "\n".join(lines)


def draw_header(c: Canvas, frame_tick: int) -> None:
    """Draw the workshop frame, title, and festive string lights."""
    c.box(0, 0, WIDTH, HEIGHT, fg="yellow", bold=False, double=False)
    light_colors = ["bright_red", "bright_green", "bright_yellow", "bright_cyan"]
    c.hline(1, 1, WIDTH - 2, "─", fg="green")
    for idx, x in enumerate(range(3, WIDTH - 2, 3)):
        color = light_colors[(idx + frame_tick) % len(light_colors)]
        bulb = "*" if (idx + frame_tick) % 2 == 0 else "o"
        c.put(x, 1, bulb, fg=color, bold=True)

    title = " SANTA'S WORKSHOP: QA BENCH #15 "
    tx = (WIDTH - len(title)) // 2
    c.put(tx, 0, title, fg="bright_white", bold=True)


def draw_workbench(c: Canvas) -> None:
    """Draw the wooden workbench surface at the bottom."""
    c.put(1, 14, "═" * (WIDTH - 2), fg="yellow", bold=True)
    c.put(2, 15, "NORTH POLE TOY QA", fg="gray")
    c.put(21, 15, "│", fg="yellow")
    c.put(1, 16, "─" * (WIDTH - 2), fg="yellow")


def draw_elf(c: Canvas, pose: str, frame_tick: int) -> None:
    """Draw the quality-checker elf on the left side (x=2..15, y=5..13)."""
    # Pointy elf hat with pom-pom
    c.put(7, 5, "/^\\", fg="bright_green", bold=True)
    c.put(6, 6, "/___\\", fg="bright_green", bold=True)
    c.put(5, 6, "*", fg="bright_white", bold=True)

    # Face with inspection spectacles
    c.put(6, 7, "(o-o)", fg="bright_yellow", bold=True)
    if pose == "pop":
        c.put(6, 8, "( ^ )", fg="bright_white", bold=True)
    elif pose == "nervous":
        c.put(6, 8, "( o )", fg="bright_white", bold=True)
    else:
        c.put(6, 8, "( - )", fg="bright_white", bold=True)

    # Red & green QA coat
    c.put(5, 9, "/|===|\\", fg="bright_red", bold=True)
    c.put(5, 10, " | * | ", fg="bright_red", bold=True)
    c.put(5, 11, " |___| ", fg="bright_green", bold=True)

    # Legs & boots
    c.put(6, 12, " | | ", fg="green")
    c.put(5, 13, "_/ \\_", fg="bright_yellow", bold=True)

    # Arms & QA props
    if pose == "crank":
        c.put(12, 9, "──o", fg="bright_yellow", bold=True)
        c.put(2, 9, "[=]", fg="bright_cyan", bold=True)
    elif pose == "nervous":
        c.put(12, 9, "_/", fg="bright_yellow", bold=True)
        c.put(13, 8, "?", fg="bright_yellow", bold=True)
        c.put(2, 9, "[=]", fg="bright_cyan", bold=True)
    elif pose == "pop":
        c.put(12, 9, "_/!", fg="bright_green", bold=True)
        c.put(2, 9, "[✓]", fg="bright_green", bold=True)
    else:
        c.put(12, 9, "─Q", fg="bright_cyan", bold=True)
        if frame_tick % 2 == 0:
            c.put(14, 8, "*", fg="bright_yellow", bold=True)


def draw_jack_box(
    c: Canvas,
    state: str,
    spring_height: int,
    crank_angle: int,
    shake_dx: int,
    toy_variant: int,
) -> None:
    """Draw the Jack-in-the-Box at center (around x=18..34, y=3..13)."""
    bx = 21 + shake_dx
    by = 10

    # Box body (10 wide x 4 tall: rows 10..13)
    c.put(bx, by, "┌────────┐", fg="bright_red", bold=True)
    c.put(bx, by + 1, "│ ★  ★  ★│", fg="bright_yellow", bold=True)
    c.put(bx, by + 2, "│  JACK  │", fg="bright_white", bold=True)
    c.put(bx, by + 3, "└────────┘", fg="bright_red", bold=True)

    # Crank on the left side of the box
    crank_chars = ["─o", "╲o", "│o", "╱o"]
    crank = crank_chars[crank_angle % len(crank_chars)]
    c.put(bx - 2, by + 1, crank, fg="bright_cyan", bold=True)

    if state == "closed":
        c.put(bx, by - 1, "┌────────┐", fg="bright_green", bold=True)
        c.put(bx + 4, by - 1, "╦", fg="bright_yellow", bold=True)
        return

    # Open lid hinged on the left edge of the box
    c.put(bx - 3, by - 2, "╭──╮", fg="bright_green", bold=True)
    c.put(bx - 3, by - 1, "│  ╰", fg="bright_green", bold=True)

    # Spring coils rising from the open box
    coil_top = by - spring_height
    for sy in range(coil_top + 2, by):
        coil = " /\\/ " if (sy % 2 == 0) else " \\/\\ "
        c.put(bx + 2, sy, coil, fg="bright_cyan", bold=True)

    # Jack head at top of spring
    hy = coil_top
    if toy_variant % 3 == 0:
        # Jester Jack
        c.put(bx + 2, hy - 2, " ╱▲╲ ", fg="bright_magenta", bold=True)
        c.put(bx + 2, hy - 1, "(^‿^)", fg="bright_yellow", bold=True)
        c.put(bx + 2, hy, "╰─╦─╯", fg="bright_red", bold=True)
    elif toy_variant % 3 == 1:
        # Snowman Jack
        c.put(bx + 2, hy - 2, " [■] ", fg="bright_red", bold=True)
        c.put(bx + 2, hy - 1, "(•◡•)", fg="bright_white", bold=True)
        c.put(bx + 2, hy, "╭─~─╮", fg="bright_cyan", bold=True)
    else:
        # Reindeer Jack
        c.put(bx + 2, hy - 2, " \\|/ ", fg="yellow", bold=True)
        c.put(bx + 2, hy - 1, "(o●o)", fg="bright_red", bold=True)
        c.put(bx + 2, hy, "╰───╯", fg="yellow", bold=True)


def draw_effects(c: Canvas, state: str, frame_tick: int) -> None:
    """Draw musical notes, tension marks, or BOING sparkles."""
    if state == "crank":
        notes = [("♪", 22, 7), ("♫", 26, 6), ("♪", 30, 7)]
        for idx, (sym, nx, ny) in enumerate(notes):
            dy = (frame_tick + idx) % 2
            c.put(nx, ny - dy, sym, fg="bright_cyan", bold=True)
    elif state == "shake":
        c.put(19, 8, "~", fg="bright_yellow", bold=True)
        c.put(32, 8, "~", fg="bright_yellow", bold=True)
        c.put(25, 7, "?!", fg="bright_red", bold=True)
    elif state == "pop":
        c.put(16, 3, "BOING!", fg="bright_yellow", bold=True)
        sparkles = [
            (18, 5, "*", "bright_magenta"),
            (33, 4, "+", "bright_cyan"),
            (34, 7, "*", "bright_yellow"),
            (17, 7, "+", "bright_green"),
            (30, 2, "*", "bright_red"),
        ]
        for idx, (sx, sy, ch, col) in enumerate(sparkles):
            if (frame_tick + idx) % 2 == 0 or frame_tick == 0:
                c.put(sx, sy, ch, fg=col, bold=True)


def draw_checklist(
    c: Canvas,
    crank_ok: bool,
    latch_ok: bool,
    spring_ok: bool,
    smile_ok: bool,
    passed: bool,
    box_num: int,
) -> None:
    """Draw the QA Checklist panel on the right (x=37..57, y=3..13)."""
    c.box(37, 3, 21, 11, fg="cyan", bold=True)
    c.put(39, 3, " QA CHECKLIST ", fg="bright_white", bold=True)

    def item(row: int, label: str, ok: bool) -> None:
        mark = "[✓]" if ok else "[ ]"
        col = "bright_green" if ok else "gray"
        c.put(39, row, mark, fg=col, bold=ok)
        c.put(43, row, label, fg="bright_white" if ok else "white")

    item(5, "Crank smooth", crank_ok)
    item(6, "Latch snaps", latch_ok)
    item(7, "Spring boing", spring_ok)
    item(8, "Joyful grin", smile_ok)

    c.put(37, 10, "├" + "─" * 19 + "┤", fg="cyan", bold=True)
    if passed:
        c.put(39, 11, "STATUS: ", fg="white")
        c.put(47, 11, "PASSED!", fg="bright_green", bold=True)
    else:
        c.put(39, 11, "STATUS: ", fg="white")
        c.put(47, 11, "TESTING", fg="bright_yellow", bold=True)

    c.put(39, 12, f"BOX #{box_num:03d}  OK", fg="bright_cyan" if passed else "gray")


def build_frame(tick: int, toy_variant: int = 0, box_num: int = 42) -> Canvas:
    """Build one 60x18 frame for a given animation tick (0..15)."""
    c = Canvas()
    draw_header(c, tick)
    draw_workbench(c)

    phase = tick % 16
    if phase < 5:
        draw_elf(c, "crank", tick)
        draw_jack_box(c, "closed", 0, phase, 0, toy_variant)
        draw_effects(c, "crank", tick)
        draw_checklist(c, phase >= 2, False, False, False, False, box_num)
        c.put(23, 15, "Winding crank...", fg="bright_cyan")
    elif phase < 8:
        dx = -1 if phase % 2 == 0 else 1
        draw_elf(c, "nervous", tick)
        draw_jack_box(c, "closed", 0, 5, dx, toy_variant)
        draw_effects(c, "shake", tick)
        draw_checklist(c, True, True, False, False, False, box_num)
        c.put(23, 15, "Checking latch...", fg="bright_yellow")
    elif phase < 13:
        spring_h = 5 if phase in (8, 10, 12) else 6
        draw_elf(c, "pop", tick)
        draw_jack_box(c, "open", spring_h, 5, 0, toy_variant)
        draw_effects(c, "pop", tick)
        all_ok = phase >= 10
        draw_checklist(c, True, True, True, phase >= 9, all_ok, box_num)
        msg = "Stamped: PASS! [✓]" if all_ok else "Measuring boing!"
        c.put(
            23,
            15,
            msg,
            fg="bright_green" if all_ok else "bright_yellow",
            bold=all_ok,
        )
    else:
        draw_elf(c, "inspect", tick)
        draw_jack_box(c, "closed", 0, 0, 0, toy_variant)
        draw_checklist(c, True, True, True, True, True, box_num)
        c.put(23, 15, "Next toy ready!", fg="bright_white")

    return c


def render_once(color: bool = True) -> str:
    """Render the finished showcase frame for --once."""
    frame = build_frame(tick=11, toy_variant=0, box_num=42)
    return frame.render(color=color)


def run_animation(fps: float = 4.0) -> int:
    """Run the looping workshop animation until Ctrl+C."""
    interrupted = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal interrupted
        interrupted = True

    old_sigint = signal.signal(signal.SIGINT, handle_sigint)
    tick = 0
    box_num = 42
    toy_variant = 0
    delay = 1.0 / fps

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while not interrupted:
            frame = build_frame(tick=tick, toy_variant=toy_variant, box_num=box_num)
            sys.stdout.write(HOME + frame.render(color=True) + "\n")
            sys.stdout.flush()
            time.sleep(delay)
            tick += 1
            if tick % 16 == 0:
                box_num += 1
                toy_variant += 1
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_sigint)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Santa's Workshop QA Bench: testing a jack-in-the-box."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colour codes (useful for plain text checks).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        print(render_once(color=not args.no_color))
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
