#!/usr/bin/env python3
"""A lamplighter fox on a quiet snowy street."""

from __future__ import annotations

import argparse
import random
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI 256-color palette
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

BG_NIGHT = 17       # Deep midnight blue sky
BG_STREET = 234     # Dark quiet evening street
BG_HOUSE = 236      # Quiet cottage wall
BG_ROOF = 238       # Dark slate roof

FG_STAR = 229       # Pale starlight
FG_MOON = 228       # Soft moon yellow
FG_SNOW = 255       # Crisp snow white
FG_SNOW_DIM = 250   # Soft distant snow
FG_ROOF_SNOW = 254  # Snow on rooftops
FG_HOUSE_WIN = 214  # Dim warm cottage window
FG_SMOKE = 244      # Chimney smoke
FG_POST = 242       # Cast iron lamp post
FG_LAMP_OFF = 244   # Unlit lantern glass
FG_LAMP_ON = 226    # Bright warm lantern core
FG_GLOW_1 = 220     # Inner golden halo
FG_GLOW_2 = 178     # Outer warm amber halo
FG_GLOW_SNOW = 222  # Lamplight on snow
FG_FOX = 208        # Fox russet orange
FG_FOX_DARK = 166   # Fox ears / paws
FG_FOX_WHITE = 255  # Fox tail tip & cheeks
FG_POLE = 180       # Brass lamplighter pole
FG_SPARK = 227      # Pole tip flame / spark

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

LAMP_XS = (11, 30, 49)
LAMP_TOP_Y = 7
STREET_Y = 14

# Cycle timing (in ticks at ~10 fps)
# Fox walks from x=2 to x=56, pausing at each lamp to light it.
CYCLE_TICKS = 110
ONCE_TICK = 74  # Showcase frame: lamps 1 & 2 lit, fox lighting lamp 3


@dataclass
class Snowflake:
    x: int
    y: int
    speed: int
    drift: int
    char: str


class Canvas:
    """Fixed-size 60x18 character buffer with per-cell ANSI colors."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.fgs: list[list[int | None]] = [[None] * width for _ in range(height)]
        self.bgs: list[list[int | None]] = [[None] * width for _ in range(height)]

    def fill_rect(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        ch: str = " ",
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        for y in range(max(0, y0), min(self.height, y1)):
            for x in range(max(0, x0), min(self.width, x1)):
                self.chars[y][x] = ch
                self.fgs[y][x] = fg
                self.bgs[y][x] = bg

    def put(
        self,
        x: int,
        y: int,
        ch: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            if fg is not None:
                self.fgs[y][x] = fg
            if bg is not None:
                self.bgs[y][x] = bg

    def put_str(
        self,
        x: int,
        y: int,
        text: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        for idx, ch in enumerate(text):
            if ch != " ":
                self.put(x + idx, y, ch, fg=fg, bg=bg)

    def render_lines(self) -> list[str]:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_fg: int | None = -1
            cur_bg: int | None = -1
            for x in range(self.width):
                fg = self.fgs[y][x]
                bg = self.bgs[y][x]
                if fg != cur_fg or bg != cur_bg:
                    codes: list[str] = ["0"]
                    if fg is not None:
                        codes.append(f"38;5;{fg}")
                    if bg is not None:
                        codes.append(f"48;5;{bg}")
                    parts.append(f"\x1b[{';'.join(codes)}m")
                    cur_fg = fg
                    cur_bg = bg
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return lines


def strip_ansi(text: str) -> str:
    """Return text with ANSI escape sequences removed."""
    return ANSI_RE.sub("", text)


def make_snowflakes(count: int = 28, seed: int = 42) -> list[Snowflake]:
    """Create a deterministic set of snowflakes for the scene."""
    rng = random.Random(seed)
    flakes: list[Snowflake] = []
    for i in range(count):
        flakes.append(
            Snowflake(
                x=rng.randrange(WIDTH),
                y=rng.randrange(HEIGHT - 2),
                speed=1 if i % 3 != 0 else 2,
                drift=rng.choice((-1, 0, 0, 1)),
                char="*" if i % 5 == 0 else "·",
            )
        )
    return flakes


def fox_timeline(cycle_tick: int) -> tuple[int, bool, int | None]:
    """Return (fox_x, is_lighting, target_lamp_index) for a tick within a cycle."""
    # Timeline segments:
    # 0..8:    walk x=0 -> 1 (approach lamp 0 at x=11, stop at lx-10=1)
    # 9..19:   pause & light lamp 0
    # 20..38:  walk x=1 -> 20 (approach lamp 1 at x=30, stop at lx-10=20)
    # 39..49:  pause & light lamp 1
    # 50..68:  walk x=20 -> 39 (approach lamp 2 at x=49, stop at lx-10=39)
    # 70..80:  pause & light lamp 2
    # 81..109: walk x=39 -> 52 and pause quietly admiring the street
    t = cycle_tick % CYCLE_TICKS
    if t < 9:
        return (t * 1) // 8, False, None
    if t < 20:
        return 1, True, 0
    if t < 39:
        return 1 + ((t - 20) * 19) // 18, False, None
    if t < 50:
        return 20, True, 1
    if t < 69:
        return 20 + ((t - 50) * 19) // 18, False, None
    if t < 80:
        return 39, True, 2
    if t < 95:
        return 39 + ((t - 80) * 13) // 14, False, None
    return 52, False, None


def lamp_lit_states(cycle_tick: int) -> list[bool]:
    """Return whether each of the 3 street lamps is lit at cycle_tick."""
    t = cycle_tick % CYCLE_TICKS
    return [
        t >= 14,
        t >= 44,
        t >= 74,
    ]


def _draw_sky(canvas: Canvas, tick: int) -> None:
    canvas.fill_rect(0, 0, WIDTH, 14, " ", bg=BG_NIGHT)
    # Crescent moon
    canvas.put(52, 1, "▄", fg=FG_MOON)
    canvas.put(53, 1, "▀", fg=FG_MOON)
    canvas.put(51, 2, "█", fg=FG_MOON)
    canvas.put(52, 3, "▀", fg=FG_MOON)
    canvas.put(53, 3, "▄", fg=FG_MOON)

    stars = [
        (4, 1), (13, 2), (21, 1), (28, 3), (36, 1), (43, 2), (57, 2),
        (8, 3), (17, 4), (33, 2), (47, 4),
    ]
    for idx, (sx, sy) in enumerate(stars):
        phase = (tick // 4 + idx) % 6
        ch = "+" if phase == 0 else "·"
        fg = FG_STAR if phase < 4 else 244
        canvas.put(sx, sy, ch, fg=fg)


def _draw_cottages(canvas: Canvas, tick: int) -> None:
    # Quiet snow-roofed cottages in the background (y=6..13)
    cottages = [
        # (x0, width, roof_y, win_positions)
        (1, 8, 8, [(3, 11), (6, 11)]),
        (16, 10, 7, [(19, 10), (22, 10), (20, 12)]),
        (35, 10, 7, [(38, 10), (41, 10)]),
        (52, 7, 8, [(55, 11)]),
    ]
    for x0, w, roof_y, wins in cottages:
        # Chimney + gentle smoke
        cx = x0 + 2
        canvas.put(cx, roof_y - 1, "▄", fg=BG_HOUSE)
        smoke_offset = (tick // 5) % 3
        canvas.put(cx + (smoke_offset % 2), roof_y - 2, "~", fg=FG_SMOKE)
        if smoke_offset != 2:
            canvas.put(cx + 1, roof_y - 3, "·", fg=FG_SMOKE)

        # Pitched snow-covered roof
        canvas.put(x0, roof_y, "/", fg=FG_ROOF_SNOW, bg=BG_NIGHT)
        canvas.put(x0 + w - 1, roof_y, "\\", fg=FG_ROOF_SNOW, bg=BG_NIGHT)
        for x in range(x0 + 1, x0 + w - 1):
            canvas.put(x, roof_y - 1, "_", fg=FG_ROOF_SNOW, bg=BG_NIGHT)
            canvas.put(x, roof_y, "▄", fg=FG_ROOF_SNOW, bg=BG_NIGHT)

        # Cottage wall
        canvas.fill_rect(x0, roof_y + 1, x0 + w, 14, " ", fg=FG_SNOW_DIM, bg=BG_HOUSE)
        for x in range(x0, x0 + w):
            canvas.put(x, roof_y + 1, "▀", fg=FG_ROOF_SNOW, bg=BG_HOUSE)

        # Warm quiet windows
        for wx, wy in wins:
            canvas.put(wx, wy, "▪", fg=FG_HOUSE_WIN, bg=BG_HOUSE)


def _draw_street(canvas: Canvas, lit_states: list[bool]) -> None:
    # Snowbank along sidewalk (y=14) and quiet snowy street (y=15..17)
    canvas.fill_rect(0, 14, WIDTH, 15, "▄", fg=FG_SNOW, bg=BG_NIGHT)
    canvas.fill_rect(0, 15, WIDTH, HEIGHT, " ", fg=FG_SNOW_DIM, bg=BG_STREET)

    for x in range(WIDTH):
        if x % 7 == 0:
            canvas.put(x, 16, "·", fg=FG_SNOW_DIM, bg=BG_STREET)
        if x % 11 == 3:
            canvas.put(x, 17, "─", fg=240, bg=BG_STREET)

    # Golden pools of lamplight on the snow beneath lit lamps
    for lx, is_lit in zip(LAMP_XS, lit_states):
        if not is_lit:
            continue
        for dx in range(-4, 5):
            x = lx + dx
            if 0 <= x < WIDTH:
                if abs(dx) <= 2:
                    canvas.put(x, 14, "▄", fg=FG_GLOW_SNOW, bg=BG_NIGHT)
                    canvas.put(x, 15, "░", fg=FG_GLOW_1, bg=BG_STREET)
                else:
                    canvas.put(x, 14, "▄", fg=FG_GLOW_2, bg=BG_NIGHT)
                    canvas.put(x, 15, "·", fg=FG_GLOW_2, bg=BG_STREET)


def _draw_lamps(canvas: Canvas, lit_states: list[bool], tick: int) -> None:
    for lx, is_lit in zip(LAMP_XS, lit_states):
        # Post
        for y in range(LAMP_TOP_Y + 3, 14):
            canvas.put(lx, y, "│", fg=FG_POST)
        canvas.put(lx, 14, "┴", fg=FG_POST, bg=BG_NIGHT)

        # Lantern housing
        canvas.put(lx - 1, LAMP_TOP_Y, "╭", fg=FG_POST)
        canvas.put(lx, LAMP_TOP_Y, "─", fg=FG_POST)
        canvas.put(lx + 1, LAMP_TOP_Y, "╮", fg=FG_POST)
        canvas.put(lx - 1, LAMP_TOP_Y + 1, "│", fg=FG_POST)
        canvas.put(lx + 1, LAMP_TOP_Y + 1, "│", fg=FG_POST)
        canvas.put(lx - 1, LAMP_TOP_Y + 2, "╰", fg=FG_POST)
        canvas.put(lx, LAMP_TOP_Y + 2, "┬", fg=FG_POST)
        canvas.put(lx + 1, LAMP_TOP_Y + 2, "╯", fg=FG_POST)

        if is_lit:
            flicker = (tick % 4) in (0, 1)
            core = "◆" if flicker else "☀"
            canvas.put(lx, LAMP_TOP_Y + 1, core, fg=FG_LAMP_ON)
            # Soft radial halo around lantern
            halo_inner = [
                (lx - 2, LAMP_TOP_Y + 1, "░"),
                (lx + 2, LAMP_TOP_Y + 1, "░"),
                (lx, LAMP_TOP_Y - 1, "·"),
            ]
            for hx, hy, ch in halo_inner:
                canvas.put(hx, hy, ch, fg=FG_GLOW_1)
            halo_outer = [
                (lx - 3, LAMP_TOP_Y + 1, "·"),
                (lx + 3, LAMP_TOP_Y + 1, "·"),
                (lx - 2, LAMP_TOP_Y, "·"),
                (lx + 2, LAMP_TOP_Y, "·"),
                (lx - 2, LAMP_TOP_Y + 2, "·"),
                (lx + 2, LAMP_TOP_Y + 2, "·"),
            ]
            for hx, hy, ch in halo_outer:
                canvas.put(hx, hy, ch, fg=FG_GLOW_2)
        else:
            canvas.put(lx, LAMP_TOP_Y + 1, "·", fg=FG_LAMP_OFF)


def _draw_fox(
    canvas: Canvas,
    fox_x: int,
    is_lighting: bool,
    tick: int,
) -> None:
    # Fox stands on y=13 (street/sidewalk level), 3 rows tall (y=11..13)
    # Ears at y=11, face at y=12, tail/legs at y=13
    step = (tick // 2) % 2

    # Tail (white tip + orange brush)
    canvas.put(fox_x - 1, 12, "~", fg=FG_FOX_WHITE)
    canvas.put(fox_x, 12, "=", fg=FG_FOX)

    # Ears
    canvas.put(fox_x + 2, 11, "/", fg=FG_FOX_DARK)
    canvas.put(fox_x + 3, 11, "\\", fg=FG_FOX)
    canvas.put(fox_x + 4, 11, "_", fg=FG_FOX)
    canvas.put(fox_x + 5, 11, "/", fg=FG_FOX)
    canvas.put(fox_x + 6, 11, "\\", fg=FG_FOX_DARK)

    # Face & snout
    canvas.put(fox_x + 1, 12, "(", fg=FG_FOX)
    canvas.put(fox_x + 2, 12, "o", fg=FG_FOX_DARK)
    canvas.put(fox_x + 3, 12, ".", fg=FG_FOX_WHITE)
    canvas.put(fox_x + 4, 12, "o", fg=FG_FOX_DARK)
    canvas.put(fox_x + 5, 12, ")", fg=FG_FOX)
    canvas.put(fox_x + 6, 12, ">", fg=FG_FOX_WHITE)

    # Body & walking paws
    if is_lighting:
        paws = " /| |\\ "
    elif step == 0:
        paws = " /| |\\ "
    else:
        paws = " |\\ /| "
    for idx, ch in enumerate(paws):
        if ch != " ":
            canvas.put(fox_x + 1 + idx, 13, ch, fg=FG_FOX_DARK if ch in "/\\" else FG_FOX)

    # Lamplighter pole
    if is_lighting:
        # Fox stands at lx - 10, so snout is at lx - 4 and lantern left edge is lx - 1.
        canvas.put(fox_x + 7, 11, "/", fg=FG_POLE)
        canvas.put(fox_x + 8, 10, "/", fg=FG_POLE)
        canvas.put(fox_x + 8, 9, "│", fg=FG_POLE)
        spark = "*" if (tick % 2 == 0) else "+"
        canvas.put(fox_x + 8, 8, spark, fg=FG_SPARK)
    else:
        # Pole carried at a gentle angle while walking
        canvas.put(fox_x + 7, 12, "/", fg=FG_POLE)
        canvas.put(fox_x + 8, 11, "/", fg=FG_POLE)
        canvas.put(fox_x + 9, 10, "·", fg=FG_SPARK)


def _draw_snow(canvas: Canvas, flakes: list[Snowflake], tick: int) -> None:
    for flake in flakes:
        y = (flake.y + tick * flake.speed // 2) % (HEIGHT - 1)
        x = (flake.x + (tick // 3) * flake.drift) % WIDTH
        # Keep snow gentle against dark sky or street without erasing the fox
        if canvas.chars[y][x] in (" ", "·"):
            canvas.put(x, y, flake.char, fg=FG_SNOW)


def render_frame(tick: int, flakes: list[Snowflake] | None = None) -> list[str]:
    """Render one 60x18 frame for the given animation tick."""
    if flakes is None:
        flakes = make_snowflakes()
    cycle_tick = tick % CYCLE_TICKS
    fox_x, is_lighting, _ = fox_timeline(cycle_tick)
    lit_states = lamp_lit_states(cycle_tick)

    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky(canvas, tick)
    _draw_cottages(canvas, tick)
    _draw_street(canvas, lit_states)
    _draw_lamps(canvas, lit_states, tick)
    _draw_fox(canvas, fox_x, is_lighting, tick)
    _draw_snow(canvas, flakes, tick)
    return canvas.render_lines()


def run_once() -> int:
    """Print one finished colour picture and exit."""
    lines = render_frame(ONCE_TICK)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()
    return 0


def run_animation() -> int:
    """Run the continuous terminal animation until Ctrl+C."""
    flakes = make_snowflakes()
    interrupted = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal interrupted
        interrupted = True

    previous_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    tick = 0
    try:
        while not interrupted:
            lines = render_frame(tick, flakes=flakes)
            sys.stdout.write(HOME_CURSOR + "\n".join(lines))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.09)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A lamplighter fox on a quiet snowy street."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        return run_once()
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
