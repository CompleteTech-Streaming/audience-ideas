"""A cocoa machine for tired elves: a looping scene, or one picture with --once."""

from __future__ import annotations

import argparse
import sys
import time
from typing import Callable, Dict, List, Optional

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HOME = "\x1b[H"
CLEAR = "\x1b[2J\x1b[H"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"

FRAME_SECONDS = 0.15
FULL_AT = 30      # tick when the mug is full
SERVE_END = 44    # tick when the elf walks off with the cup
CYCLE = 52        # ticks for one cup: brew, serve, tidy away
ONCE_TICK = 38    # a happy moment with a full mug, for the single picture


def colour(code: int, bold: bool = False) -> str:
    return f"\x1b[{'1;' if bold else ''}38;5;{code}m"


METAL = colour(250)
BRASS = colour(178, bold=True)
BEAN = colour(94)
COCOA = colour(130)
MUG_CLR = colour(255)
WOOD = colour(137)
GOLD = colour(221, bold=True)
STAR = colour(229, bold=True)
ELF_HAT = colour(160, bold=True)
ELF_TRIM = colour(255, bold=True)
ELF_SUIT = colour(35, bold=True)
SKIN = colour(223)
HAPPY = colour(213, bold=True)
ZZZ = colour(111)
STEAM = colour(252)
BOARD = colour(215)
BAR = colour(114, bold=True)
TEXT_CLR = colour(223)
WIRE = colour(65)
BULBS = [colour(196, bold=True), colour(220, bold=True), colour(46, bold=True), colour(39, bold=True)]


class Canvas:
    """A fixed 60 x 18 grid of (character, colour) cells."""

    def __init__(self) -> None:
        self.cells = [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x: int, y: int, ch: str, clr: str = "") -> None:
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            self.cells[y][x] = (ch, clr)

    def text(self, x: int, y: int, s: str, clr: str = "") -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, clr)

    def sprite(self, x: int, y: int, rows: List[str],
               palette: Optional[Dict[str, str]] = None, default: str = "") -> None:
        palette = palette or {}
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != " ":
                    self.put(x + dx, y + dy, ch, palette.get(ch, default))

    def lines(self) -> List[str]:
        out = []
        for row in self.cells:
            parts: List[str] = []
            current = None
            for ch, clr in row:
                if clr != current:
                    parts.append(clr if clr else RESET)
                    current = clr
                parts.append(ch)
            parts.append(RESET)
            out.append("".join(parts))
        return out


def box_row(content: str, inner: int = 16) -> str:
    return "║" + content.ljust(inner)[:inner] + "║"


def board_row(content: str, inner: int = 12) -> str:
    return "│" + content.ljust(inner)[:inner] + "│"


# Sprites. Space means transparent. Every row of a sprite has the same width.
MACHINE_X, MACHINE_Y = 3, 1
MACHINE_ROWS = [
    "  o o o o o o o   ",
    " \\______________/ ",
    "╔════════════════╗",
    box_row("  COCOA-O-MATIC "),
    box_row("  (O)      (O)  "),
    box_row("  ┌──────────┐  "),
    box_row("  │          │  "),
    box_row("  │          │  "),
    box_row("  └──────────┘  "),
    "╚══════╤═════════╝",
]
SPOUT_DX = 7  # column of the spout relative to the machine
MACHINE_PAL = {"o": BEAN, "O": BRASS, "(": BRASS, ")": BRASS}

MUG_X, MUG_Y = 7, 11
MUG_ROWS = ["╭────╮ ", "│    │)", "│    │ ", "│    │ ", "╰────╯ "]
MUG_INTERIOR_X = range(MUG_X + 1, MUG_X + 5)
MUG_BOTTOM_Y = MUG_Y + 4

BOARD_X, BOARD_Y = 23, 3
BOARD_ROWS = [
    "┌────────────┐",
    board_row(" ORDER UP!"),
    board_row(" 1 cocoa"),
    board_row(""),
    board_row(""),
    "└────────────┘",
]

ELF_X, ELF_Y = 38, 8


def elf_rows(eyes: str, mouth: str) -> List[str]:
    return [
        "    *    ",
        "   /##\\  ",
        " ======= ",
        "  (" + eyes + ")  ",
        "   " + mouth + "   ",
        "  /GGGG\\ ",
        " /GGGGGG\\",
        "  |   |  ",
    ]


ELF_PAL = {"*": STAR, "#": ELF_HAT, "=": ELF_TRIM, "G": ELF_SUIT, "^": HAPPY}


def fill_level(ph: int) -> int:
    """How many rows of the mug hold cocoa, 0 to 3."""
    if ph >= SERVE_END:
        return 0
    return min(3, ph * 3 // FULL_AT)


def cups_served(tick: int) -> int:
    ph = tick % CYCLE
    return tick // CYCLE + (1 if ph >= FULL_AT else 0)


def bar(fraction: float, width: int) -> str:
    n = round(max(0.0, min(1.0, fraction)) * width)
    return "#" * n + "-" * (width - n)


def render(tick: int) -> Canvas:
    canvas = Canvas()
    ph = tick % CYCLE
    level = fill_level(ph)
    brewing = ph < FULL_AT
    happy = FULL_AT <= ph < SERVE_END
    served = cups_served(tick)

    canvas.text(17, 0, "*  COCOA-O-MATIC 3000  *", GOLD)

    # The machine body, with cocoa showing in its window.
    canvas.sprite(MACHINE_X, MACHINE_Y, MACHINE_ROWS, MACHINE_PAL, METAL)
    window_fill = min(2, ph * 2 // FULL_AT) if ph < SERVE_END else 0
    for row in range(2):
        if row < window_fill:
            for x in range(MACHINE_X + 4, MACHINE_X + 14):
                canvas.put(x, MACHINE_Y + 7 - row, "▒" if brewing else "▓", COCOA)

    # The mug and what is in it.
    canvas.sprite(MUG_X, MUG_Y, MUG_ROWS, {}, MUG_CLR)
    for i in range(level):
        for x in MUG_INTERIOR_X:
            canvas.put(x, MUG_BOTTOM_Y - 1 - i, "▓", COCOA)

    spout_x = MACHINE_X + SPOUT_DX
    surface = MUG_BOTTOM_Y - level
    if brewing:
        span = max(1, surface - (MACHINE_Y + len(MACHINE_ROWS)))
        for k in range(2):
            y = MACHINE_Y + len(MACHINE_ROWS) + ((ph * 2 + k * 4) % span)
            canvas.put(spout_x, y, ".", COCOA)

    if level > 0 or happy:
        for h in range(3):
            y = MUG_Y + 3 - h
            x = MACHINE_X + [0, 1, 2, 1][(tick // 3 + h) % 4]
            canvas.put(x, y, "~", STEAM)

    # Fairy lights that twinkle over the order board.
    for i, x in enumerate(range(BOARD_X, WIDTH - 1)):
        if i % 3 == 1:
            canvas.put(x, 2, "o", BULBS[(i + tick // 4) % len(BULBS)])
        else:
            canvas.put(x, 2, "-", WIRE)

    # The order board.
    canvas.sprite(BOARD_X, BOARD_Y, BOARD_ROWS, {}, BOARD)
    canvas.text(BOARD_X + 1, BOARD_Y + 3, f" served {served}".ljust(12), BOARD)
    canvas.text(BOARD_X + 1, BOARD_Y + 4, " " + bar(ph / FULL_AT if brewing else 1.0, 10) + " ", BAR)

    # The tired elf, who perks up when the cocoa arrives.
    if happy:
        eyes, mouth = "^_^", "\\_/"
        canvas.text(ELF_X + 1, ELF_Y - 3, "Mmm!", HAPPY)
        canvas.put(ELF_X - 1, ELF_Y + 1, "*", STAR)
        canvas.put(ELF_X + 9, ELF_Y + 2, "*", STAR)
    else:
        eyes, mouth = "-_-", "..."
        if ph >= SERVE_END:
            k = (tick // 6) % 3
            canvas.put(ELF_X + 9 + k // 2, ELF_Y - 1 - k, "z", ZZZ)
    canvas.sprite(ELF_X, ELF_Y, elf_rows(eyes, mouth), ELF_PAL, SKIN)

    # Counter and status line.
    canvas.text(0, 16, "▀" * WIDTH, WOOD)
    pct = int(round(100 * level / 3)) if level else 0
    canvas.text(1, 17, f"Cups served: {served:<3} Mug: {pct:>3}%", TEXT_CLR)
    return canvas



def run(max_frames: Optional[int] = None,
        sleep: Callable[[float], None] = time.sleep) -> int:
    out = sys.stdout
    out.write(HIDE_CURSOR + CLEAR)
    out.flush()
    tick = 0
    try:
        while max_frames is None or tick < max_frames:
            out.write(HOME + "\n".join(render(tick).lines()))
            out.flush()
            sleep(FRAME_SECONDS)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="A cocoa machine for tired elves.")
    parser.add_argument("--once", action="store_true", help="print one picture and stop")
    args = parser.parse_args(argv)
    if args.once:
        print("\n".join(render(ONCE_TICK).lines()))
        return 0
    return run()


if __name__ == "__main__":
    sys.exit(main())
