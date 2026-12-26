#!/usr/bin/env python3
"""A string quartet of foxes in winter coats — terminal animation."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI helpers (256-color foreground)
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
HOME = "\x1b[H"

# Palette (256-color indices)
C_BORDER = 110      # frosty steel blue
C_SKY_STAR = 250    # soft silver
C_SNOW = 255        # bright snow white
C_SNOW_DIM = 248    # distant snow
C_NOTE_GOLD = 220   # warm musical note
C_NOTE_PINK = 211   # soft rose note
C_NOTE_ICE = 159    # ice blue note
C_FOX = 208         # vibrant fox orange
C_FOX_DARK = 166    # darker orange shading
C_WHITE = 255       # white cheeks / tail tip
C_NOSE = 232        # black nose / eyes / boots
C_WOOD = 130        # violin / cello wood
C_WOOD_LIGHT = 179  # bow / highlights
C_STAGE = 94        # warm wooden stage
C_PINE = 28         # winter pine / garland
C_LIGHT_GOLD = 220  # warm bulb
C_LIGHT_RED = 196   # festive red bulb
C_LIGHT_GREEN = 46  # festive green bulb
C_GOLD = 221        # banner / footlights


@dataclass(frozen=True)
class FoxConfig:
    name: str
    instrument: str
    x: int
    coat_color: int
    scarf_color: int
    hat_color: int
    hat_style: str  # "beanie", "earmuffs", "beret", "tophat"
    is_cello: bool = False


QUARTET: tuple[FoxConfig, ...] = (
    FoxConfig(
        name="Vixen",
        instrument="Violin I",
        x=2,
        coat_color=160,   # crimson coat
        scarf_color=221,  # gold scarf
        hat_color=160,
        hat_style="beanie",
    ),
    FoxConfig(
        name="Bramble",
        instrument="Violin II",
        x=16,
        coat_color=28,    # forest green coat
        scarf_color=196,  # festive red scarf
        hat_color=220,
        hat_style="earmuffs",
    ),
    FoxConfig(
        name="Clover",
        instrument="Viola",
        x=30,
        coat_color=25,    # royal winter blue coat
        scarf_color=214,  # amber scarf
        hat_color=25,
        hat_style="beret",
    ),
    FoxConfig(
        name="Barnaby",
        instrument="Cello",
        x=44,
        coat_color=88,    # deep burgundy coat
        scarf_color=34,   # pine green scarf
        hat_color=236,    # charcoal top hat
        hat_style="tophat",
        is_cello=True,
    ),
)

MOVEMENTS: tuple[str, ...] = (
    "I. Frosty Allegro",
    "II. Midnight Nocturne",
    "III. Hearthside Waltz",
    "IV. Snowfall Finale",
)

# Deterministic snow & star positions for crisp, flicker-free rendering
STARS: tuple[tuple[int, int, str], ...] = (
    (4, 1, "·"), (11, 2, "*"), (19, 1, "·"), (27, 2, "✦"),
    (35, 1, "·"), (42, 2, "*"), (50, 1, "·"), (56, 2, "✦"),
    (8, 3, "·"), (23, 3, "·"), (38, 3, "·"), (53, 3, "·"),
)

SNOWFLAKES: tuple[tuple[int, int, int, str], ...] = (
    # (x_base, y_phase, speed, char)
    (3, 0, 1, "❄"), (9, 3, 1, "*"), (15, 1, 2, "·"),
    (22, 4, 1, "❄"), (29, 2, 1, "*"), (34, 5, 2, "·"),
    (41, 1, 1, "❄"), (47, 3, 1, "*"), (54, 0, 2, "·"),
    (6, 5, 1, "·"), (18, 2, 1, "*"), (31, 0, 1, "·"),
    (45, 4, 1, "❄"), (57, 2, 1, "*"),
)


class Canvas:
    """Fixed-size 60x18 character + 256-color grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[int | None]] = [[None] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: int | None = None) -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: int | None = None) -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render_lines(self, use_color: bool = True) -> list[str]:
        lines: list[str] = []
        for y in range(self.height):
            if not use_color:
                lines.append("".join(self.chars[y]))
                continue
            parts: list[str] = []
            last_color: int | None = None
            for x in range(self.width):
                ch = self.chars[y][x]
                col = self.colors[y][x]
                if col != last_color:
                    if col is None:
                        parts.append(RESET)
                    else:
                        parts.append(f"\x1b[38;5;{col}m")
                    last_color = col
                parts.append(ch)
            if last_color is not None:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def _draw_frame_and_sky(canvas: Canvas, tick: int) -> None:
    # Top garland border (row 0)
    canvas.put(0, 0, "╭", C_BORDER)
    canvas.put(WIDTH - 1, 0, "╮", C_BORDER)
    light_colors = (C_LIGHT_GOLD, C_LIGHT_RED, C_LIGHT_GREEN)
    for x in range(1, WIDTH - 1):
        if x in (2, WIDTH - 3):
            canvas.put(x, 0, "❄", C_SNOW)
        elif x % 4 == 2 and 4 <= x <= WIDTH - 5:
            bulb_idx = (x // 4 + tick // 4) % len(light_colors)
            canvas.put(x, 0, "●", light_colors[bulb_idx])
        else:
            canvas.put(x, 0, "─", C_PINE if x % 2 == 0 else C_BORDER)

    # Side borders (rows 1..16)
    for y in range(1, HEIGHT - 1):
        canvas.put(0, y, "│", C_BORDER)
        canvas.put(WIDTH - 1, y, "│", C_BORDER)

    # Bottom border (row 17)
    canvas.put(0, HEIGHT - 1, "╰", C_BORDER)
    canvas.put(WIDTH - 1, HEIGHT - 1, "╯", C_BORDER)
    for x in range(1, WIDTH - 1):
        canvas.put(x, HEIGHT - 1, "─", C_BORDER)

    # Stars in upper sky
    for sx, sy, sch in STARS:
        twinkle = (tick + sx) % 8 == 0
        canvas.put(sx, sy, sch, C_SNOW if twinkle else C_SKY_STAR)

    # Drifting snowflakes in sky & background (rows 1..12)
    for x_base, y_phase, speed, sch in SNOWFLAKES:
        sy = 1 + ((tick // speed + y_phase) % 12)
        sway = 1 if ((tick + y_phase) // 3) % 2 == 0 else 0
        sx = 1 + ((x_base + sway) % (WIDTH - 2))
        if canvas.chars[sy][sx] == " ":
            col = C_SNOW if sch == "❄" else C_SNOW_DIM
            canvas.put(sx, sy, sch, col)


def _draw_fox(canvas: Canvas, fox: FoxConfig, tick: int, idx: int) -> None:
    x = fox.x
    # Subtle rhythm: head bob, blinking & bow stroke
    blinking = (tick + idx * 5) % 19 == 0
    bow_phase = (tick + idx) % 4

    # Hat / accessories centered on x + 6 (rows 3..6)
    if fox.hat_style == "beanie":
        canvas.put(x + 6, 3, "●", C_SNOW)
        canvas.text(x + 4, 4, "▄███▄", fox.hat_color)
    elif fox.hat_style == "earmuffs":
        canvas.text(x + 3, 4, "╭─────╮", fox.hat_color)
    elif fox.hat_style == "beret":
        canvas.text(x + 3, 4, "▄████▄", fox.hat_color)
    elif fox.hat_style == "tophat":
        canvas.text(x + 4, 3, "▄███▄", fox.hat_color)
        canvas.text(x + 3, 4, "▀▀▀▀▀▀▀", fox.hat_color)

    # Ears (row 5)
    canvas.put(x + 3, 5, "/", C_FOX_DARK)
    canvas.put(x + 4, 5, "\\", C_FOX)
    canvas.put(x + 8, 5, "/", C_FOX)
    canvas.put(x + 9, 5, "\\", C_FOX_DARK)

    # Forehead (row 6)
    canvas.put(x + 2, 6, "/", C_FOX)
    canvas.text(x + 3, 6, "███████", C_FOX)
    canvas.put(x + 10, 6, "\\", C_FOX)
    if fox.hat_style == "earmuffs":
        canvas.put(x + 1, 6, "●", fox.hat_color)
        canvas.put(x + 11, 6, "●", fox.hat_color)

    # Face (row 7): white cheeks, eyes, black nose
    eye = "-" if blinking else "o"
    canvas.put(x + 2, 7, "(", C_WHITE)
    canvas.put(x + 3, 7, " ", C_WHITE)
    canvas.put(x + 4, 7, eye, C_NOSE)
    canvas.put(x + 5, 7, " ", C_FOX)
    canvas.put(x + 6, 7, ".", C_NOSE)
    canvas.put(x + 7, 7, " ", C_FOX)
    canvas.put(x + 8, 7, eye, C_NOSE)
    canvas.put(x + 9, 7, " ", C_WHITE)
    canvas.put(x + 10, 7, ")", C_WHITE)

    # Winter scarf (row 8)
    canvas.put(x + 3, 8, "\\", C_WHITE)
    canvas.text(x + 4, 8, "═▓═▓═", fox.scarf_color)
    canvas.put(x + 9, 8, "/", C_WHITE)

    # Winter coat (rows 9..11) centered on x + 6
    canvas.put(x + 3, 9, "/", fox.coat_color)
    canvas.put(x + 4, 9, "█", fox.coat_color)
    canvas.put(x + 5, 9, "│", C_SNOW)
    canvas.put(x + 6, 9, "▓", fox.scarf_color)  # scarf end
    canvas.put(x + 7, 9, "│", C_SNOW)
    canvas.put(x + 8, 9, "█", fox.coat_color)
    canvas.put(x + 9, 9, "\\", fox.coat_color)

    canvas.put(x + 3, 10, "│", fox.coat_color)
    canvas.text(x + 4, 10, "██", fox.coat_color)
    canvas.put(x + 6, 10, "●", C_GOLD)  # coat button
    canvas.text(x + 7, 10, "██", fox.coat_color)
    canvas.put(x + 9, 10, "│", fox.coat_color)

    canvas.put(x + 3, 11, "╰", fox.coat_color)
    canvas.text(x + 4, 11, "─────", fox.coat_color)
    canvas.put(x + 9, 11, "╯", fox.coat_color)

    # Boots (row 12)
    canvas.put(x + 4, 12, "┘", C_NOSE)
    canvas.put(x + 8, 12, "└", C_NOSE)

    # Fluffy fox tail on the left with white tip (wagging)
    tail_wag = 1 if (tick + idx) % 6 < 3 else 0
    canvas.put(x + 0 + tail_wag, 10, "▀", C_WHITE)
    canvas.put(x + 1, 11, "█", C_FOX)
    canvas.put(x + 2, 11, "▄", C_FOX_DARK)

    # Instrument & animated bow
    if fox.is_cello:
        cx = x + 11
        canvas.put(cx, 8, "┬", C_WOOD)
        canvas.put(cx, 9, "│", C_WOOD)
        canvas.text(cx - 1, 10, "(│)", C_WOOD)
        canvas.text(cx - 1, 11, "(│)", C_WOOD)
        canvas.put(cx, 12, "│", C_SNOW_DIM)  # endpin
        # Sweeping cello bow across strings
        if bow_phase in (0, 1):
            canvas.put(cx - 2, 10, "─", C_WOOD_LIGHT)
            canvas.put(cx - 1, 10, "─", C_WOOD_LIGHT)
            canvas.put(cx, 10, "┼", C_WOOD_LIGHT)
        else:
            canvas.put(cx, 10, "┼", C_WOOD_LIGHT)
            canvas.put(cx + 1, 10, "─", C_WOOD_LIGHT)
            canvas.put(cx + 2, 10, "─", C_WOOD_LIGHT)
    else:
        vx = x + 10
        canvas.put(vx, 8, "┬", C_WOOD)
        canvas.put(vx, 9, "▄", C_WOOD)
        canvas.put(vx, 10, "▀", C_WOOD)
        # Moving violin/viola bow
        if bow_phase in (0, 1):
            canvas.put(vx + 1, 9, "╱", C_WOOD_LIGHT)
            canvas.put(vx + 1, 10, "╱", C_WOOD_LIGHT)
        else:
            canvas.put(vx + 1, 9, "╲", C_WOOD_LIGHT)
            canvas.put(vx + 2, 10, "╲", C_WOOD_LIGHT)


def _draw_notes(canvas: Canvas, tick: int) -> None:
    note_chars = ("♪", "♫", "♩", "♬")
    note_colors = (C_NOTE_GOLD, C_NOTE_PINK, C_NOTE_ICE, C_NOTE_GOLD)
    for idx, fox in enumerate(QUARTET):
        # Two rising notes per musician
        for j in range(2):
            phase = (tick + idx * 3 + j * 4) % 8
            ny = 4 - (phase // 2)
            if 1 <= ny <= 4:
                nx = fox.x + 10 + ((phase + j) % 3) - 1
                if 1 <= nx < WIDTH - 1 and canvas.chars[ny][nx] == " ":
                    ch = note_chars[(idx + j + tick // 4) % len(note_chars)]
                    col = note_colors[(idx + j) % len(note_colors)]
                    canvas.put(nx, ny, ch, col)


def _draw_stage_and_caption(canvas: Canvas, tick: int, once: bool) -> None:
    # Row 13: Stage floor with warm footlights
    for x in range(1, WIDTH - 1):
        if x in (9, 23, 37, 51):
            canvas.put(x, 13, "●", C_GOLD)
        else:
            canvas.put(x, 13, "─", C_STAGE)

    # Row 14: Gentle snowdrifts & music stands
    for x in range(1, WIDTH - 1):
        drift = "▄" if ((x // 3) % 2 == 0) else " "
        canvas.put(x, 14, drift, C_SNOW if x % 2 == 0 else C_SNOW_DIM)
    for fox in QUARTET:
        mx = fox.x + 11 if not fox.is_cello else fox.x + 12
        if mx + 1 < WIDTH - 1:
            canvas.put(mx, 14, "╤", C_WOOD_LIGHT)

    # Row 15: Soft snow bank
    for x in range(1, WIDTH - 1):
        canvas.put(x, 15, "·" if x % 7 == 0 else " ", C_SNOW_DIM)

    # Row 16: Movement caption
    movement = MOVEMENTS[0] if once else MOVEMENTS[(tick // 24) % len(MOVEMENTS)]
    if once:
        caption = f"♪ Fox String Quartet — {movement} ♪"
    else:
        caption = f"♪ {movement}  [Ctrl+C to exit] ♪"
    cx = max(2, (WIDTH - len(caption)) // 2)
    canvas.text(cx, 16, caption[: WIDTH - 4], C_GOLD)


def render_frame(tick: int = 0, once: bool = False, use_color: bool = True) -> str:
    """Render one 60x18 frame of the fox string quartet."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_frame_and_sky(canvas, tick)
    for idx, fox in enumerate(QUARTET):
        _draw_fox(canvas, fox, tick, idx)
    _draw_notes(canvas, tick)
    _draw_stage_and_caption(canvas, tick, once=once)
    return "\n".join(canvas.render_lines(use_color=use_color))


def run_animation(fps: float = 4.0, max_frames: int | None = None) -> int:
    """Run the terminal animation until Ctrl+C (or max_frames)."""
    interval = 1.0 / max(fps, 0.5)
    is_tty = sys.stdout.isatty()
    tick = 0

    def _handle_sigterm(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    prev_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGTERM, _handle_sigterm)

    try:
        if is_tty:
            sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR)
            sys.stdout.flush()

        while max_frames is None or tick < max_frames:
            frame = render_frame(tick=tick, once=False, use_color=True)
            if is_tty:
                sys.stdout.write(HOME + frame + "\n")
            else:
                sys.stdout.write(frame + "\n")
            sys.stdout.flush()
            tick += 1
            if max_frames is not None and tick >= max_frames:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    finally:
        signal.signal(signal.SIGTERM, prev_sigterm)
        if is_tty:
            sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        else:
            sys.stdout.write(RESET)
        sys.stdout.flush()

    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A string quartet of foxes in winter coats."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colour codes.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        print(render_frame(tick=2, once=True, use_color=not args.no_color))
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
