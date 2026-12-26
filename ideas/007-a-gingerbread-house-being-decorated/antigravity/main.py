#!/usr/bin/env python3
"""A gingerbread house being decorated piece by piece in the terminal."""

from __future__ import annotations

import argparse
import os
import random
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# ANSI 256-color helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[H"
CLEAR_SCREEN = "\x1b[2J\x1b[H"


def fg(code: int) -> str:
    return f"\x1b[38;5;{code}m"


def bg(code: int) -> str:
    return f"\x1b[48;5;{code}m"


def color(fg_code: int | None = None, bg_code: int | None = None, bold: bool = False) -> str:
    parts: list[str] = []
    if bold:
        parts.append("1")
    if fg_code is not None:
        parts.append(f"38;5;{fg_code}")
    if bg_code is not None:
        parts.append(f"48;5;{bg_code}")
    return f"\x1b[{';'.join(parts)}m" if parts else ""


# Palette
C_SKY_STAR = color(229, bold=True)
C_SNOW = color(255, bold=True)
C_SNOW_DIM = color(195)
C_SMOKE = color(250)
C_CHIMNEY = color(131, 52)
C_CHIMNEY_EDGE = color(167)
C_ROOF = color(94, 52)
C_ROOF_SHINGLE = color(130, 52)
C_WALL = color(130, 94)
C_WALL_DARK = color(94, 52)
C_WALL_EDGE = color(173)
C_ICING = color(255, bold=True)
C_ICING_WALL = color(255, 94, bold=True)
C_ICING_ROOF = color(255, 52, bold=True)
C_WINDOW = color(226, 220, bold=True)
C_WINDOW_FRAME = color(255, 220, bold=True)
C_DOOR = color(173, 52)
C_DOOR_KNOB = color(226, 52, bold=True)
C_WREATH = color(40, 94, bold=True)
C_BOW = color(196, 94, bold=True)
C_CANDY_RED = color(196, bold=True)
C_CANDY_WHITE = color(255, bold=True)
C_PEPPERMINT = color(196, 255, bold=True)
C_PEPPERMINT_WALL = color(196, 94, bold=True)
C_TREE = color(34, bold=True)
C_TREE_DARK = color(22)
C_TRUNK = color(130)
C_GROUND = color(255)
C_GROUND_SHADE = color(153)
C_SPARKLE = color(227, bold=True)
C_STATUS = color(229, bold=True)

GUMDROP_COLORS = [
    color(196, bold=True),  # cherry red
    color(46, bold=True),   # mint green
    color(226, bold=True),  # lemon yellow
    color(39, bold=True),   # sky blue
    color(201, bold=True),  # berry pink
    color(208, bold=True),  # orange
]

GUMDROP_WALL_COLORS = [
    color(196, 94, bold=True),
    color(46, 94, bold=True),
    color(226, 94, bold=True),
    color(39, 94, bold=True),
    color(201, 94, bold=True),
]

ORNAMENT_COLORS = [196, 226, 39, 201]

# Decoration stages in order
STAGES = [
    ("base", "Baking warm gingerbread walls & roof..."),
    ("roof_icing", "Piping snowy icing along the roof eaves..."),
    ("wall_icing", "Frosting the gable & corner trim..."),
    ("windows", "Lighting up the cozy sugar windows..."),
    ("door", "Hanging the frosted gingerbread door..."),
    ("gumdrops", "Dotting the roof with colorful gumdrops..."),
    ("peppermints", "Pressing peppermint swirls onto the gable..."),
    ("candy_canes", "Planting striped candy canes by the porch..."),
    ("wreath", "Hanging the holly wreath & twinkling lights..."),
    ("yard", "Finishing the snowy yard & gumdrop path!"),
]


@dataclass
class Cell:
    ch: str = " "
    style: str = ""


class Canvas:
    """60x18 character-cell canvas with ANSI styles."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(width)] for _ in range(height)
        ]

    def set_cell(self, x: int, y: int, ch: str, style: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.grid[y][x] = Cell(ch[0], style)

    def draw_text(self, x: int, y: int, text: str, style: str = "") -> None:
        for i, ch in enumerate(text):
            self.set_cell(x + i, y, ch, style)

    def render(self) -> str:
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            cur_style = ""
            for cell in row:
                if cell.style != cur_style:
                    if cur_style:
                        parts.append(RESET)
                    if cell.style:
                        parts.append(cell.style)
                    cur_style = cell.style
                parts.append(cell.ch)
            if cur_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def visible_len(line: str) -> int:
    """Return the printable character length of a line without ANSI escapes."""
    return len(ANSI_RE.sub("", line))


def draw_sky_and_snow(
    canvas: Canvas,
    tick: int,
    flakes: list[tuple[int, int, str]],
    show_smoke: bool,
) -> None:
    stars = [(4, 1), (11, 0), (19, 2), (42, 1), (50, 0), (56, 2), (2, 4), (55, 5)]
    for idx, (sx, sy) in enumerate(stars):
        twinkle = (tick + idx) % 6 < 4
        ch = "✦" if (idx % 2 == 0 and twinkle) else "·"
        canvas.set_cell(sx, sy, ch, C_SKY_STAR if twinkle else C_SNOW_DIM)

    for fx, fy, fch in flakes:
        if 0 <= fy < HEIGHT - 2:
            canvas.set_cell(fx, fy, fch, C_SNOW if fch == "*" else C_SNOW_DIM)

    if show_smoke:
        smoke_pts = [
            (35, 1 - (tick % 2)),
            (36 + (tick % 2), 0),
        ]
        for i, (sx, sy) in enumerate(smoke_pts):
            if 0 <= sy < 3:
                canvas.set_cell(sx, sy, "∘" if i == 0 else "~", C_SMOKE)


def draw_house_base(canvas: Canvas, stage_idx: int) -> None:
    """Draw the gingerbread house structure and all unlocked decorations."""
    unlocked = {STAGES[i][0] for i in range(stage_idx + 1)}

    # Chimney (x=34..36, y=2..4) sitting on the right roof slope
    if "base" in unlocked:
        for y in (2, 3, 4):
            canvas.draw_text(34, y, "▓▓▓", C_CHIMNEY)
        if "roof_icing" in unlocked:
            canvas.draw_text(33, 2, "▄███▄", C_ICING)

    # Pitched roof (rows 3..7), centered around x=29..30
    # Roof spans:
    # y=3: x=28..31 (width 4)
    # y=4: x=25..34 (width 10)
    # y=5: x=22..37 (width 16)
    # y=6: x=19..40 (width 22)
    # y=7: x=16..43 (width 28)
    roof_rows = [
        (3, 28, 31),
        (4, 25, 34),
        (5, 22, 37),
        (6, 19, 40),
        (7, 16, 43),
    ]
    if "base" in unlocked:
        for y, x0, x1 in roof_rows:
            for x in range(x0, x1 + 1):
                if x == x0:
                    canvas.set_cell(x, y, "/", C_WALL_EDGE)
                elif x == x1:
                    canvas.set_cell(x, y, "\\", C_WALL_EDGE)
                else:
                    shingle = "~" if (x + y) % 2 == 0 else "·"
                    canvas.set_cell(x, y, shingle, C_ROOF_SHINGLE)

    # Roof icing along ridge & eaves
    if "roof_icing" in unlocked:
        canvas.draw_text(28, 3, "▄▄▄▄", C_ICING)
        for y, x0, x1 in roof_rows[1:]:
            canvas.set_cell(x0, y, "❄" if y == 7 else "/", C_ICING)
            canvas.set_cell(x0 + 1, y, "~", C_ICING_ROOF)
            canvas.set_cell(x1 - 1, y, "~", C_ICING_ROOF)
            canvas.set_cell(x1, y, "❄" if y == 7 else "\\", C_ICING)
        # Scalloped icing under the eaves (row 7)
        for x in range(17, 43):
            canvas.set_cell(x, 7, "◡" if x % 2 == 0 else "▀", C_ICING_ROOF)

    # House walls (rows 8..14, x=18..41)
    if "base" in unlocked:
        for y in range(8, 15):
            for x in range(18, 42):
                if x in (18, 41):
                    canvas.set_cell(x, y, "│", C_WALL_EDGE)
                else:
                    tex = "·" if (x + y) % 4 == 0 else " "
                    canvas.set_cell(x, y, tex, C_WALL)
        # Foundation line
        canvas.draw_text(18, 14, "╰" + "─" * 22 + "╯", C_WALL_EDGE)

    # Wall & gable icing trim
    if "wall_icing" in unlocked:
        for y in range(8, 14):
            canvas.set_cell(18, y, "║", C_ICING_WALL)
            canvas.set_cell(41, y, "║", C_ICING_WALL)
        canvas.draw_text(19, 8, "~" * 22, C_ICING_WALL)
        canvas.draw_text(18, 14, "▀" * 24, C_ICING)

    # Glowing sugar windows (left x=20..23, right x=36..39, rows 10..11)
    if "windows" in unlocked:
        for wx in (20, 36):
            canvas.draw_text(wx, 9, "▄▄▄▄", C_ICING_WALL)
            canvas.draw_text(wx, 10, "█┼┼█", C_WINDOW_FRAME)
            canvas.draw_text(wx, 11, "█┼┼█", C_WINDOW_FRAME)
            canvas.draw_text(wx, 12, "▀▀▀▀", C_ICING_WALL)
            # Warm inner panes
            canvas.set_cell(wx + 1, 10, "▓", C_WINDOW)
            canvas.set_cell(wx + 2, 10, "▓", C_WINDOW)
            canvas.set_cell(wx + 1, 11, "▓", C_WINDOW)
            canvas.set_cell(wx + 2, 11, "▓", C_WINDOW)

    # Frosted front door (x=27..32, rows 10..14)
    if "door" in unlocked:
        canvas.draw_text(27, 10, "╭────╮", C_ICING_WALL)
        for y in (11, 12, 13):
            canvas.set_cell(27, y, "│", C_ICING_WALL)
            canvas.draw_text(28, y, "▓▓▓▓", C_DOOR)
            canvas.set_cell(32, y, "│", C_ICING_WALL)
        canvas.set_cell(31, 12, "●", C_DOOR_KNOB)
        canvas.draw_text(27, 14, "╧════╧", C_ICING)

    # Gumdrops along roof
    if "gumdrops" in unlocked:
        gumdrop_spots = [
            (29, 3), (30, 3),
            (26, 4), (33, 4),
            (23, 5), (36, 5),
            (20, 6), (39, 6),
            (18, 7), (22, 7), (26, 7), (33, 7), (37, 7), (41, 7),
        ]
        for idx, (gx, gy) in enumerate(gumdrop_spots):
            c = GUMDROP_COLORS[idx % len(GUMDROP_COLORS)]
            canvas.set_cell(gx, gy, "●", c)

    # Peppermint swirls on gable / walls
    if "peppermints" in unlocked:
        canvas.set_cell(29, 5, "◎", C_PEPPERMINT)
        canvas.set_cell(30, 5, "◎", C_PEPPERMINT)
        canvas.set_cell(24, 6, "◎", C_PEPPERMINT)
        canvas.set_cell(35, 6, "◎", C_PEPPERMINT)
        canvas.set_cell(25, 11, "◎", C_PEPPERMINT_WALL)
        canvas.set_cell(34, 11, "◎", C_PEPPERMINT_WALL)

    # Candy canes flanking the door and porch
    if "candy_canes" in unlocked:
        for cx in (25, 34):
            canvas.set_cell(cx, 12, "╭", C_CANDY_RED)
            canvas.set_cell(cx, 13, "│", C_CANDY_WHITE)
            canvas.set_cell(cx, 14, "│", C_CANDY_RED)
        # Extra porch candy canes at outer corners
        for cx in (16, 43):
            canvas.set_cell(cx, 12, "╭", C_CANDY_RED)
            canvas.set_cell(cx, 13, "│", C_CANDY_WHITE)
            canvas.set_cell(cx, 14, "│", C_CANDY_RED)

    # Wreath above door & twinkling fairy lights on roof
    if "wreath" in unlocked:
        canvas.draw_text(28, 9, "✿", C_WREATH)
        canvas.draw_text(29, 9, "♦", C_BOW)
        canvas.draw_text(30, 9, "♦", C_BOW)
        canvas.draw_text(31, 9, "✿", C_WREATH)


def draw_yard(canvas: Canvas, stage_idx: int, tick: int) -> None:
    """Draw snowy ground, pine tree, snowman, and gumdrop path."""
    unlocked = {STAGES[i][0] for i in range(stage_idx + 1)}

    # Snowy ground (rows 15..16)
    for x in range(WIDTH):
        ch15 = "~" if x % 5 == 0 else ("·" if x % 7 == 0 else " ")
        canvas.set_cell(x, 15, ch15, C_GROUND)
        canvas.set_cell(x, 16, "▀" if x % 2 == 0 else "▄", C_GROUND_SHADE)

    # Pine tree on the left (x=5..11, rows 9..14)
    tree_rows = [
        (9, 8, "▲"),
        (10, 7, "/▲\\"),
        (11, 6, "/▲▲▲\\"),
        (12, 5, "/▲▲▲▲▲\\"),
        (13, 4, "/▲▲▲▲▲▲▲\\"),
    ]
    for ty, tx, tstr in tree_rows:
        canvas.draw_text(tx, ty, tstr, C_TREE)
    canvas.set_cell(8, 14, "█", C_TRUNK)

    if "yard" in unlocked:
        # Tree star & twinkling ornaments
        canvas.set_cell(8, 8, "★", C_SPARKLE)
        ornaments = [(8, 10), (7, 12), (10, 12), (6, 13), (10, 13)]
        for i, (ox, oy) in enumerate(ornaments):
            oc = ORNAMENT_COLORS[(i + (tick // 3)) % len(ORNAMENT_COLORS)]
            canvas.set_cell(ox, oy, "●", color(oc, bold=True))

        # Mini snowman on the right (x=48..52, rows 10..14)
        canvas.draw_text(49, 10, "▄█▄", color(236, bold=True))
        canvas.draw_text(48, 11, "(·>·)", C_SNOW)
        canvas.set_cell(50, 11, ">", color(208, bold=True))  # carrot nose
        canvas.draw_text(49, 12, "═══", C_CANDY_RED)        # cozy scarf
        canvas.draw_text(48, 13, "( • )", C_SNOW)
        canvas.draw_text(48, 14, "▀───▀", C_GROUND)

        # Gumdrop stepping path from front door (rows 15..16)
        path_stones = [
            (29, 15), (30, 15),
            (28, 16), (31, 16),
            (26, 16), (33, 16),
        ]
        for idx, (px, py) in enumerate(path_stones):
            canvas.set_cell(px, py, "●", GUMDROP_COLORS[idx % len(GUMDROP_COLORS)])


def draw_sparkles(canvas: Canvas, stage_idx: int, sub_frame: int) -> None:
    """Briefly sparkle around the most recently added piece."""
    if sub_frame >= 4:
        return
    sparkle_map = {
        0: [(17, 8), (42, 8), (29, 2)],
        1: [(27, 3), (15, 7), (44, 7)],
        2: [(17, 11), (42, 11)],
        3: [(19, 10), (40, 10)],
        4: [(29, 10), (30, 12)],
        5: [(26, 4), (33, 4), (22, 7), (37, 7)],
        6: [(28, 5), (31, 5), (25, 11)],
        7: [(24, 13), (35, 13)],
        8: [(27, 9), (32, 9)],
        9: [(8, 8), (50, 11), (29, 15)],
    }
    for sx, sy in sparkle_map.get(stage_idx, []):
        if sub_frame % 2 == 0:
            canvas.set_cell(sx, sy, "✦", C_SPARKLE)


def draw_status(canvas: Canvas, stage_idx: int, finished: bool) -> None:
    total = len(STAGES)
    if finished:
        msg = f"[{total}/{total}] ★ Gingerbread House — Ready for Christmas! ★"
    else:
        _, desc = STAGES[stage_idx]
        msg = f"[{stage_idx + 1}/{total}] {desc}"
    msg = msg[:WIDTH]
    pad = max(0, (WIDTH - len(msg)) // 2)
    canvas.draw_text(pad, HEIGHT - 1, msg, C_STATUS)


def build_frame(
    stage_idx: int,
    tick: int,
    flakes: list[tuple[int, int, str]],
    sub_frame: int = 99,
    finished: bool = False,
) -> str:
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_snow(canvas, tick, flakes, show_smoke=stage_idx >= 0)
    draw_house_base(canvas, stage_idx)
    draw_yard(canvas, stage_idx, tick)
    if not finished:
        draw_sparkles(canvas, stage_idx, sub_frame)
    draw_status(canvas, stage_idx, finished=finished)
    return canvas.render()


def init_flakes(rng: random.Random, count: int = 16) -> list[tuple[int, int, str]]:
    chars = ["*", "·", "❄", "·"]
    return [
        (rng.randrange(WIDTH), rng.randrange(HEIGHT - 2), rng.choice(chars))
        for _ in range(count)
    ]


def step_flakes(
    flakes: list[tuple[int, int, str]], rng: random.Random
) -> list[tuple[int, int, str]]:
    updated: list[tuple[int, int, str]] = []
    for x, y, ch in flakes:
        ny = y + 1
        nx = (x + rng.choice([-1, 0, 0, 1])) % WIDTH
        if ny >= HEIGHT - 2:
            ny = 0
            nx = rng.randrange(WIDTH)
        updated.append((nx, ny, ch))
    return updated


def run_once(out=None) -> str:
    """Render and print one finished 60x18 gingerbread house picture."""
    if out is None:
        out = sys.stdout
    rng = random.Random(25)
    flakes = init_flakes(rng, count=18)
    frame = build_frame(
        stage_idx=len(STAGES) - 1,
        tick=2,
        flakes=flakes,
        finished=True,
    )
    out.write(frame + "\n")
    out.flush()
    return frame


def run_animation(frame_delay: float = 0.22) -> None:
    """Animate decorating the gingerbread house piece by piece until Ctrl+C."""
    rng = random.Random(1225)
    flakes = init_flakes(rng, count=16)
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.signal(signal.SIGINT, handle_sigint)
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()

    try:
        tick = 0
        while running:
            for stage_idx in range(len(STAGES)):
                frames_in_stage = 8 if stage_idx < len(STAGES) - 1 else 18
                for sub in range(frames_in_stage):
                    if not running:
                        break
                    finished = stage_idx == len(STAGES) - 1 and sub >= 5
                    frame = build_frame(
                        stage_idx=stage_idx,
                        tick=tick,
                        flakes=flakes,
                        sub_frame=sub,
                        finished=finished,
                    )
                    sys.stdout.write(CLEAR_HOME + frame)
                    sys.stdout.flush()
                    flakes = step_flakes(flakes, rng)
                    tick += 1
                    time.sleep(frame_delay)
                if not running:
                    break
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A gingerbread house being decorated piece by piece."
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
        run_once()
        return 0
    try:
        run_animation()
    except KeyboardInterrupt:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
