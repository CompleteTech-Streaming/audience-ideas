"""A night watch mouse with a tiny lantern, patrolling Santa's workshop.

Run `main.py` for the animation (Ctrl+C ends it) or `main.py --once` for one picture.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from typing import TextIO

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
HOME = "\x1b[H"
CLEAR = "\x1b[2J"

ONCE_TICK = 40          # the frame shown by --once: the mouse mid-walk
FRAME_SECONDS = 0.12
SPAN = 45               # the mouse walks columns 1..46 and turns at each end
MOUSE_TOP = 13          # ears row; face row 14; feet row 15; floor row 16
FLICKER = (0, 1, 0, 2, 1, 0, 1, 2)   # lantern light wobble, in steps
TWINKLE = ("✦", "·", "✧", "*")
FLAMES = ("*", "✦", "•", "✧")
FLAME_CODES = ("\x1b[1;38;5;226m", "\x1b[1;38;5;214m", "\x1b[1;38;5;202m")
CAPTION = "Hush... all is quiet in Santa's workshop."


def fg(code: int) -> str:
    return f"\x1b[38;5;{code}m"


def bg(code: int) -> str:
    return f"\x1b[48;5;{code}m"


DIM = fg(240)           # anything outside the lantern light
WALL = fg(236)
SHELF = fg(94)
WOOD = fg(130)
FRAME = fg(137)
MOON = fg(222)
STAR = fg(229)
FUR = fg(252)
EYE = "\x1b[1;38;5;255m"
NOSE = fg(211)
TAIL = fg(218)
BRASS = fg(222)
CAPTION_CODE = "\x1b[3;38;5;180m"
GREEN = fg(34)
RED = fg(160)
GOLD = fg(220)
BLUE = fg(33)
PURPLE = fg(98)
ORNAMENT = fg(196)
TRUNK = fg(94)
FLOOR = fg(58)


class Canvas:
    """A WIDTH x HEIGHT grid of characters, each with an ANSI colour code.

    `keep` cells are never dimmed by the lantern light; they are always drawn bright.
    """

    def __init__(self) -> None:
        self.chars = [[" "] * WIDTH for _ in range(HEIGHT)]
        self.codes = [[""] * WIDTH for _ in range(HEIGHT)]
        self.keep = [[False] * WIDTH for _ in range(HEIGHT)]

    def put(self, x: int, y: int, ch: str, code: str = "", keep: bool = False) -> None:
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            self.chars[y][x] = ch
            self.codes[y][x] = code
            self.keep[y][x] = keep

    def text(self, x: int, y: int, s: str, code: str = "", keep: bool = False) -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, code, keep)


def mouse_position(tick: int) -> tuple[int, int]:
    """Return the mouse's left column and facing (+1 right, -1 left)."""
    step = (tick // 3) % (2 * SPAN)
    if step < SPAN:
        return 1 + step, 1
    return 1 + (2 * SPAN - step), -1


def lantern_position(tick: int) -> tuple[int, int]:
    """Return the (column, row) of the lantern, held in the mouse's paw."""
    x, facing = mouse_position(tick)
    return (x + 6 if facing > 0 else x - 1), MOUSE_TOP + 1


def light_radius(tick: int) -> float:
    return 7.5 + FLICKER[tick % len(FLICKER)] * 0.25


def draw_wall(c: Canvas) -> None:
    for y in range(10):
        for x in range(WIDTH):
            if y % 3 == 0:
                c.put(x, y, "─", WALL)
            else:
                offset = (y // 3) * 4
                if (x + offset) % 8 == 0:
                    c.put(x, y, "│", WALL)


def draw_window(c: Canvas, tick: int) -> None:
    x0, y0, x1, y1 = 36, 0, 53, 6
    for x in range(x0 + 1, x1):
        c.put(x, y0, "─", FRAME)
        c.put(x, y1, "─", FRAME)
    for y in range(y0 + 1, y1):
        c.put(x0, y, "│", FRAME)
        c.put(x1, y, "│", FRAME)
        c.put(44, y, "│", FRAME)
    for x in range(x0 + 1, x1):
        c.put(x, 3, "─", FRAME)
    c.put(44, 3, "┼", FRAME)
    c.put(x0, y0, "┌", FRAME)
    c.put(x1, y0, "┐", FRAME)
    c.put(x0, y1, "└", FRAME)
    c.put(x1, y1, "┘", FRAME)
    stars = [(38, 1), (41, 2), (47, 1), (51, 1), (38, 4), (41, 5), (47, 5), (51, 5)]
    for i, (x, y) in enumerate(stars):
        c.put(x, y, TWINKLE[(tick // 3 + i) % len(TWINKLE)], STAR, keep=True)
    c.put(48, 2, "☾", MOON, keep=True)


def draw_tree(c: Canvas) -> None:
    rows = ["  *  ", " /#\\ ", "/#o#\\", "  |  "]
    x0 = 49
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == " ":
                continue
            if ch == "*":
                code = GOLD
            elif ch == "o":
                code = ORNAMENT
            elif ch == "|":
                code = TRUNK
            else:
                code = GREEN
            c.put(x0 + dx, 7 + dy, ch, code)


def draw_presents(c: Canvas) -> None:
    for x in range(0, 36):
        c.put(x, 10, "━", SHELF)
    boxes = [
        (1, 6, 5, 4, RED, GOLD),
        (7, 7, 4, 3, GREEN, RED),
        (12, 5, 6, 5, BLUE, GOLD),
        (19, 7, 3, 3, PURPLE, GOLD),
        (23, 8, 4, 2, RED, GREEN),
    ]
    for x, y, w, h, body, ribbon in boxes:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if xx == x + w // 2:
                    c.put(xx, yy, "┃", ribbon)
                else:
                    c.put(xx, yy, "█", body)


def draw_bench(c: Canvas) -> None:
    for x in range(37, 59):
        c.put(x, 11, "▄", WOOD)
    c.put(38, 12, "▌", WOOD)
    c.put(56, 12, "▌", WOOD)
    # a tallow candle on the bench, with its own little flame
    c.put(41, 10, "▮", fg(255))
    c.put(41, 9, "^", fg(214))


def draw_floor(c: Canvas) -> None:
    for x in range(WIDTH):
        c.put(x, 16, "═", FLOOR)


def apply_light(c: Canvas, cx: int, cy: int, radius: float) -> None:
    """Brighten cells near the lantern and dim everything else that is not kept bright."""
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if c.keep[y][x]:
                continue
            dist = math.hypot((x - cx) / 2.0, y - cy)
            ch = c.chars[y][x]
            if dist <= radius:
                t = dist / radius
                if ch == " ":
                    c.codes[y][x] = bg(94) if t < 0.5 else bg(58)
                elif c.codes[y][x] == "":
                    c.codes[y][x] = fg(180)
            elif ch != " ":
                c.codes[y][x] = DIM
            else:
                c.codes[y][x] = ""


def mirror(row: str) -> str:
    swap = {"(": ")", ")": "(", "/": "\\", "\\": "/"}
    return "".join(swap.get(ch, ch) for ch in reversed(row))


def draw_mouse(c: Canvas, x0: int, facing: int, tick: int) -> None:
    blink = (tick // 4) % 30 == 29
    eyes = "-" if blink else "•"
    rows = [" ()()", f"~({eyes}.{eyes})", " /  \\"]
    if facing < 0:
        rows = [mirror(row) for row in rows]
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == " ":
                continue
            if ch in "•-":
                code = EYE
            elif ch == ".":
                code = NOSE
            elif ch == "~":
                code = TAIL
            else:
                code = FUR
            c.put(x0 + dx, MOUSE_TOP + dy, ch, code, keep=True)


def draw_lantern(c: Canvas, lx: int, ly: int, tick: int) -> None:
    flame = FLAMES[(tick // 2) % len(FLAMES)]
    flame_code = FLAME_CODES[(tick // 2) % len(FLAME_CODES)]
    c.put(lx, ly - 1, flame, flame_code, keep=True)
    c.put(lx, ly, "▣", BRASS, keep=True)


def draw_caption(c: Canvas) -> None:
    x = (WIDTH - len(CAPTION)) // 2
    c.text(x, 17, CAPTION, CAPTION_CODE, keep=True)


def build_canvas(tick: int) -> Canvas:
    c = Canvas()
    draw_wall(c)
    draw_window(c, tick)
    draw_presents(c)
    draw_tree(c)
    draw_bench(c)
    draw_floor(c)
    mx, facing = mouse_position(tick)
    lx, ly = lantern_position(tick)
    apply_light(c, lx, ly, light_radius(tick))
    draw_mouse(c, mx, facing, tick)
    draw_lantern(c, lx, ly, tick)
    draw_caption(c)
    return c


def render(c: Canvas) -> str:
    """Return the canvas as lines of ANSI-coloured text, joined by newlines."""
    lines = []
    for y in range(HEIGHT):
        parts = []
        last = None
        for x in range(WIDTH):
            code = c.codes[y][x]
            if code != last:
                parts.append(RESET + code)
                last = code
            parts.append(c.chars[y][x])
        parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def run(out: TextIO | None = None, max_frames: int | None = None,
        delay: float = FRAME_SECONDS, sleep=time.sleep) -> int:
    """Play the animation until Ctrl+C (or until max_frames, for tests)."""
    out = out or sys.stdout
    out.write(HIDE_CURSOR + CLEAR)
    frame = 0
    try:
        while max_frames is None or frame < max_frames:
            out.write(HOME + render(build_canvas(frame)))
            out.flush()
            sleep(delay)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="A night watch mouse with a tiny lantern.")
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args(argv)
    if args.once:
        sys.stdout.write(render(build_canvas(ONCE_TICK)) + RESET + "\n")
        return 0
    return run()


if __name__ == "__main__":
    sys.exit(main())
