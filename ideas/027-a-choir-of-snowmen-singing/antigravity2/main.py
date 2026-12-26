#!/usr/bin/env python3
"""A choir of snowmen singing under a streetlamp."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

# ANSI 256-color helpers
FG_NIGHT_STAR = "38;5;229"
FG_DIM_STAR = "38;5;153"
FG_MOON = "38;5;228"
FG_SNOW_FALL = "38;5;195"
FG_SNOW_WARM = "38;5;223"
FG_LAMP_POST = "38;5;242"
FG_LAMP_TRIM = "38;5;179"
FG_LAMP_CORE = "38;5;226"
FG_LAMP_GLOW = "38;5;221"
FG_SNOWMAN = "38;5;255"
FG_SNOWMAN_SHADE = "38;5;252"
FG_COAL = "38;5;234"
FG_CARROT = "38;5;208"
FG_BOOK = "38;5;230"
FG_BOOK_EDGE = "38;5;180"
FG_GROUND_WARM = "38;5;222"
FG_GROUND_MID = "38;5;195"
FG_GROUND_COOL = "38;5;153"
FG_LYRIC = "38;5;229"

BG_NIGHT = "48;5;17"
BG_GLOW_DARK = "48;5;58"
BG_LYRIC_BAR = "48;5;18"

NOTE_COLORS = (
    "38;5;213",  # soft pink
    "38;5;123",  # bright cyan
    "38;5;221",  # warm gold
    "38;5;156",  # mint green
)

LYRICS = (
    '♪ "Silent night, snowy night, all is calm, all is bright" ♪',
    '♫ "Let it snow, let it glow, hear the winter choir sing!" ♫',
    '♪ "Fa la la la la, la la la la — harmony beneath the lamp" ♪',
    '♫ "Starlight shines on frosted hats, carols drift into the sky" ♫',
)


@dataclass(frozen=True)
class SnowmanSpec:
    """Visual and animation parameters for one choir snowman."""

    x: int
    base_y: int
    hat_style: str  # "top", "beanie", "earmuffs", "santa"
    scarf_fg: str
    hat_fg: str
    phase: int
    voice_note: str


CHOIR: tuple[SnowmanSpec, ...] = (
    SnowmanSpec(
        x=14,
        base_y=14,
        hat_style="top",
        scarf_fg="38;5;45",
        hat_fg="38;5;238",
        phase=0,
        voice_note="♩",
    ),
    SnowmanSpec(
        x=25,
        base_y=14,
        hat_style="beanie",
        scarf_fg="38;5;196",
        hat_fg="38;5;196",
        phase=2,
        voice_note="♪",
    ),
    SnowmanSpec(
        x=36,
        base_y=14,
        hat_style="santa",
        scarf_fg="38;5;46",
        hat_fg="38;5;160",
        phase=4,
        voice_note="♫",
    ),
    SnowmanSpec(
        x=47,
        base_y=14,
        hat_style="earmuffs",
        scarf_fg="38;5;220",
        hat_fg="38;5;207",
        phase=6,
        voice_note="♪",
    ),
)

STARS: tuple[tuple[int, int, str, int], ...] = (
    (2, 1, "✦", 0),
    (16, 0, "·", 3),
    (23, 1, "*", 5),
    (31, 0, "·", 2),
    (40, 1, "✦", 4),
    (47, 0, "*", 1),
    (56, 2, "·", 6),
    (19, 2, "·", 7),
    (35, 2, "*", 3),
)

SNOWFLAKES: tuple[tuple[int, int, int, str], ...] = (
    (3, 1, 1, "*"),
    (11, 4, 2, "·"),
    (17, 2, 1, "·"),
    (22, 5, 3, "*"),
    (28, 1, 2, "·"),
    (33, 3, 1, "*"),
    (39, 0, 2, "·"),
    (44, 4, 1, "*"),
    (50, 2, 3, "·"),
    (54, 5, 2, "*"),
    (58, 1, 1, "·"),
    (14, 6, 2, "·"),
    (25, 0, 1, "·"),
    (42, 6, 3, "·"),
    (52, 3, 1, "*"),
)


class Canvas:
    """Fixed-size character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.fgs: list[list[str | None]] = [[None] * width for _ in range(height)]
        self.bgs: list[list[str | None]] = [[BG_NIGHT] * width for _ in range(height)]

    def put(
        self,
        x: int,
        y: int,
        ch: str,
        fg: str | None = None,
        bg: str | None = None,
    ) -> None:
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            if fg is not None:
                self.fgs[y][x] = fg
            if bg is not None:
                self.bgs[y][x] = bg

    def text(
        self,
        x: int,
        y: int,
        s: str,
        fg: str | None = None,
        bg: str | None = None,
    ) -> None:
        for idx, ch in enumerate(s):
            if ch != " ":
                self.put(x + idx, y, ch, fg=fg, bg=bg)

    def text_opaque(
        self,
        x: int,
        y: int,
        s: str,
        fg: str | None = None,
        bg: str | None = None,
    ) -> None:
        for idx, ch in enumerate(s):
            self.put(x + idx, y, ch, fg=fg, bg=bg)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_fg: str | None = None
            cur_bg: str | None = None
            for x in range(self.width):
                fg = self.fgs[y][x]
                bg = self.bgs[y][x]
                if fg != cur_fg or bg != cur_bg:
                    codes: list[str] = []
                    if bg != cur_bg:
                        codes.append(bg if bg is not None else "49")
                    if fg != cur_fg:
                        codes.append(fg if fg is not None else "39")
                    parts.append(f"\x1b[{';'.join(codes)}m")
                    cur_fg = fg
                    cur_bg = bg
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _is_in_lamp_cone(x: int, y: int) -> bool:
    """Return True if (x, y) lies inside the streetlamp's warm light cone."""
    if y < 4 or y > 15:
        return False
    center_x = 7.0 + (y - 4) * 0.45
    half_width = 2.2 + (y - 4) * 0.65
    return abs(x - center_x) <= half_width


def _draw_sky_and_moon(canvas: Canvas, tick: int) -> None:
    # Crescent moon in upper right
    canvas.put(54, 1, "☽", fg=FG_MOON)

    for sx, sy, glyph, offset in STARS:
        twinkle = (tick + offset) % 8
        fg = FG_NIGHT_STAR if twinkle < 5 else FG_DIM_STAR
        ch = glyph if twinkle != 7 else "·"
        canvas.put(sx, sy, ch, fg=fg)


def _draw_lamp_glow(canvas: Canvas, tick: int) -> None:
    flicker = (tick // 2) % 4
    for y in range(4, 15):
        for x in range(1, 22):
            if _is_in_lamp_cone(x, y):
                canvas.put(x, y, " ", bg=BG_GLOW_DARK)
                if y < 13 and (x + y + flicker) % 7 == 0:
                    canvas.put(x, y, "░", fg="38;5;94", bg=BG_GLOW_DARK)


def _draw_streetlamp(canvas: Canvas, tick: int) -> None:
    # Ornate top and lantern housing at x=4..10, y=1..14
    flicker = tick % 6
    core_ch = "◉" if flicker not in (2, 5) else "◎"
    core_fg = FG_LAMP_CORE if flicker != 5 else FG_LAMP_GLOW

    canvas.text(6, 1, "▄█▄", fg=FG_LAMP_TRIM)
    canvas.text(4, 2, "╭─────╮", fg=FG_LAMP_TRIM)
    canvas.text(4, 3, "│", fg=FG_LAMP_TRIM)
    canvas.text_opaque(5, 3, "░░░░░", fg=FG_LAMP_GLOW, bg=BG_GLOW_DARK)
    canvas.put(7, 3, core_ch, fg=core_fg, bg=BG_GLOW_DARK)
    canvas.text(10, 3, "│", fg=FG_LAMP_TRIM)
    canvas.text(4, 4, "╰═╦═╦═╯", fg=FG_LAMP_TRIM)

    for y in range(5, 13):
        canvas.put(7, y, "║", fg=FG_LAMP_POST)
    canvas.text(6, 13, "╔╩╗", fg=FG_LAMP_POST)
    canvas.text(5, 14, "╚═══╝", fg=FG_LAMP_POST)


def _draw_ground(canvas: Canvas, tick: int) -> None:
    # Snowy ground on rows 14..16
    shimmer = tick % 5
    for y in range(14, 17):
        for x in range(WIDTH):
            dist_from_lamp = abs(x - 10)
            if dist_from_lamp < 10:
                fg = FG_GROUND_WARM
            elif dist_from_lamp < 22:
                fg = FG_GROUND_MID
            else:
                fg = FG_GROUND_COOL

            if y == 14:
                ch = "▁" if (x + shimmer) % 9 != 0 else "▂"
            elif y == 15:
                ch = "░" if dist_from_lamp < 16 else "▒"
            else:
                ch = "▓" if (x % 4 != 0) else "▒"
            canvas.put(x, y, ch, fg=fg, bg=BG_NIGHT)


def _draw_snowman(canvas: Canvas, spec: SnowmanSpec, tick: int) -> None:
    # Subtle sway of 0 or 1 column on alternating beats
    sway = 0
    if ((tick + spec.phase) // 4) % 4 == 1:
        sway = 0
    x = spec.x + sway
    by = spec.base_y

    # Singing mouth cycle: wide O -> medium o -> soft ◡ -> small o
    mouth_cycle = (tick + spec.phase) % 8
    if mouth_cycle in (0, 1):
        mouth = "O"
    elif mouth_cycle in (2, 3, 6):
        mouth = "o"
    elif mouth_cycle == 4:
        mouth = "◡"
    else:
        mouth = "○"

    # Hat (y = by - 9 .. by - 8)
    if spec.hat_style == "top":
        canvas.text(x + 3, by - 9, "▄▄▄", fg=spec.hat_fg)
        canvas.text(x + 2, by - 8, "▀▀▀▀▀", fg=spec.hat_fg)
    elif spec.hat_style == "beanie":
        canvas.put(x + 4, by - 9, "●", fg=FG_SNOWMAN)
        canvas.text(x + 2, by - 8, "▄███▄", fg=spec.hat_fg)
    elif spec.hat_style == "santa":
        canvas.text(x + 2, by - 9, "◢█▄", fg=spec.hat_fg)
        canvas.put(x + 5, by - 9, "●", fg=FG_SNOWMAN)
        canvas.text(x + 2, by - 8, "▀▀▀▀▀", fg=FG_SNOWMAN)
    else:  # earmuffs
        canvas.text(x + 2, by - 8, "╭───╮", fg=spec.hat_fg)

    # Head (y = by - 7)
    canvas.text(x + 1, by - 7, "(", fg=FG_SNOWMAN)
    canvas.put(x + 2, by - 7, "•", fg=FG_COAL)
    canvas.put(x + 3, by - 7, " ", fg=FG_SNOWMAN)
    canvas.put(x + 4, by - 7, "▸", fg=FG_CARROT)
    canvas.put(x + 5, by - 7, mouth, fg=FG_COAL)
    canvas.text(x + 6, by - 7, ")", fg=FG_SNOWMAN)
    if spec.hat_style == "earmuffs":
        canvas.put(x + 0, by - 7, "●", fg=spec.hat_fg)
        canvas.put(x + 7, by - 7, "●", fg=spec.hat_fg)

    # Scarf (y = by - 6)
    canvas.put(x + 1, by - 6, "╭", fg=spec.scarf_fg)
    canvas.text(x + 2, by - 6, "═════", fg=spec.scarf_fg)
    canvas.put(x + 7, by - 6, "╮", fg=spec.scarf_fg)

    # Upper torso + songbook + dangling scarf tail (y = by - 5 .. by - 3)
    canvas.put(x + 0, by - 5, "╭", fg=FG_SNOWMAN)
    canvas.put(x + 1, by - 5, "│", fg=spec.scarf_fg)
    canvas.text(x + 2, by - 5, "╭─┬─╮", fg=FG_BOOK_EDGE)
    canvas.put(x + 8, by - 5, "╮", fg=FG_SNOWMAN)

    canvas.put(x + 0, by - 4, "├", fg=FG_SNOWMAN)
    canvas.put(x + 1, by - 4, "╵", fg=spec.scarf_fg)
    canvas.put(x + 2, by - 4, "│", fg=FG_BOOK_EDGE)
    canvas.put(x + 3, by - 4, spec.voice_note, fg=FG_CARROT)
    canvas.put(x + 4, by - 4, "│", fg=FG_BOOK_EDGE)
    canvas.put(x + 5, by - 4, "♪", fg=FG_COAL)
    canvas.put(x + 6, by - 4, "│", fg=FG_BOOK_EDGE)
    canvas.put(x + 8, by - 4, "┤", fg=FG_SNOWMAN)

    canvas.put(x + 0, by - 3, "│", fg=FG_SNOWMAN)
    canvas.text(x + 2, by - 3, "╰─┴─╯", fg=FG_BOOK_EDGE)
    canvas.put(x + 8, by - 3, "│", fg=FG_SNOWMAN)

    # Lower body (y = by - 2 .. by - 1)
    canvas.text(x + 0, by - 2, "│", fg=FG_SNOWMAN)
    canvas.put(x + 4, by - 2, "•", fg=FG_COAL)
    canvas.text(x + 8, by - 2, "│", fg=FG_SNOWMAN)
    canvas.text(x + 0, by - 1, "╰───────╯", fg=FG_SNOWMAN_SHADE)


def _draw_musical_notes(canvas: Canvas, tick: int) -> None:
    glyphs = ("♪", "♫", "♩", "♬")
    for idx, spec in enumerate(CHOIR):
        for wave in range(2):
            age = (tick + spec.phase + wave * 4) % 8
            ny = (spec.base_y - 10) - (age // 2)
            if 0 <= ny < spec.base_y - 9:
                drift = int(round(math.sin((tick + idx + wave * 2) * 0.6)))
                nx = spec.x + 3 + drift + (wave * 2 - 1)
                glyph = glyphs[(idx + wave + tick // 4) % len(glyphs)]
                fg = NOTE_COLORS[(idx + wave) % len(NOTE_COLORS)]
                canvas.put(nx, ny, glyph, fg=fg)


def _draw_snowfall(canvas: Canvas, tick: int) -> None:
    for idx, (base_x, base_y, speed, glyph) in enumerate(SNOWFLAKES):
        y = (base_y + (tick * speed) // 2) % 14
        x = (base_x + (tick // 3) * (1 if idx % 2 == 0 else -1)) % WIDTH
        # Only draw snow on empty sky/glow cells so snowmen stay crisp
        if canvas.chars[y][x] in (" ", "░"):
            fg = FG_SNOW_WARM if _is_in_lamp_cone(x, y) else FG_SNOW_FALL
            canvas.put(x, y, glyph, fg=fg)


def _draw_lyric_bar(canvas: Canvas, tick: int, once: bool) -> None:
    lyric = LYRICS[(tick // 16) % len(LYRICS)]
    bar = lyric[:WIDTH].center(WIDTH)
    canvas.text_opaque(0, HEIGHT - 1, bar, fg=FG_LYRIC, bg=BG_LYRIC_BAR)
    if not once:
        hint = "Ctrl+C"
        start = WIDTH - len(hint)
        if bar[start:].strip() == "":
            canvas.text_opaque(start, HEIGHT - 1, hint, fg="38;5;146", bg=BG_LYRIC_BAR)


def render_frame(tick: int, once: bool = False) -> str:
    """Render a single 60x18 ANSI frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_moon(canvas, tick)
    _draw_lamp_glow(canvas, tick)
    _draw_snowfall(canvas, tick)
    _draw_ground(canvas, tick)
    _draw_streetlamp(canvas, tick)
    for spec in CHOIR:
        _draw_snowman(canvas, spec, tick)
    _draw_musical_notes(canvas, tick)
    _draw_lyric_bar(canvas, tick, once=once)
    return canvas.render()


def run_animation(frame_delay: float = 0.12) -> int:
    """Run the live terminal animation until Ctrl+C."""
    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_sigint = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _stop)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    tick = 0
    try:
        while running:
            sys.stdout.write(HOME_CURSOR + render_frame(tick, once=False))
            sys.stdout.flush()
            tick += 1
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_sigint)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A choir of snowmen singing under a streetlamp."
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
        sys.stdout.write(render_frame(tick=10, once=True) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
