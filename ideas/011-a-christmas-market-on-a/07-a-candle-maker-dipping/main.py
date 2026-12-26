#!/usr/bin/env python3
"""A candle maker dipping candles at a Christmas market on a snowy evening."""

from __future__ import annotations

import argparse
import random
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME_CURSOR = "\x1b[H"

# 256-color palette
C_SKY_STAR = 230
C_SNOW_BRIGHT = 255
C_SNOW_SOFT = 195
C_SNOW_BLUE = 153
C_WOOD_DARK = 94
C_WOOD_MED = 130
C_WOOD_LIGHT = 179
C_AWNING_RED = 160
C_AWNING_GREEN = 28
C_AWNING_CREAM = 230
C_SIGN_BG = 52
C_SIGN_FG = 229
C_HAT_RED = 196
C_SKIN = 223
C_SCARF = 34
C_COAT = 25
C_APRON = 180
C_WAX_GOLD = 220
C_WAX_AMBER = 214
C_WAX_CREAM = 229
C_WAX_RED = 196
C_WAX_GREEN = 35
C_COPPER = 166
C_COPPER_DARK = 130
C_FLAME_CORE = 226
C_FLAME_OUTER = 208
C_EMBER = 196
C_STEAM = 250
C_WICK = 245
C_LIGHT_RED = 196
C_LIGHT_GOLD = 226
C_LIGHT_GREEN = 46
C_LIGHT_BLUE = 51
C_GROUND = 240
C_FOOTER = 189


@dataclass
class Snowflake:
    x: float
    y: float
    speed_y: float
    drift_x: float
    char: str
    color: int


class Canvas:
    """Fixed 60x18 character buffer with 256-color foreground/background."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.fg: list[list[int | None]] = [[None] * width for _ in range(height)]
        self.bg: list[list[int | None]] = [[None] * width for _ in range(height)]

    def put(
        self,
        x: int,
        y: int,
        ch: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            if fg is not None:
                self.fg[y][x] = fg
            if bg is not None:
                self.bg[y][x] = bg

    def put_text(
        self,
        x: int,
        y: int,
        text: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, fg=fg, bg=bg)

    def render(self, color: bool = True) -> str:
        lines: list[str] = []
        for y in range(self.height):
            if not color:
                lines.append("".join(self.chars[y]))
                continue
            row_parts: list[str] = []
            cur_fg: int | None = None
            cur_bg: int | None = None
            for x in range(self.width):
                fg = self.fg[y][x]
                bg = self.bg[y][x]
                if fg != cur_fg or bg != cur_bg:
                    codes: list[str] = []
                    if fg is None and bg is None:
                        codes.append("0")
                    else:
                        if fg != cur_fg:
                            if fg is None:
                                codes.append("39")
                            else:
                                codes.append(f"38;5;{fg}")
                        if bg != cur_bg:
                            if bg is None:
                                codes.append("49")
                            else:
                                codes.append(f"48;5;{bg}")
                    row_parts.append(f"\x1b[{';'.join(codes)}m")
                    cur_fg, cur_bg = fg, bg
                row_parts.append(self.chars[y][x])
            if cur_fg is not None or cur_bg is not None:
                row_parts.append(RESET)
            lines.append("".join(row_parts))
        return "\n".join(lines)


def make_snowflakes(seed: int = 42, count: int = 26) -> list[Snowflake]:
    rng = random.Random(seed)
    chars = ["*", ".", "+", "·"]
    colors = [C_SNOW_BRIGHT, C_SNOW_SOFT, C_SNOW_BLUE]
    flakes: list[Snowflake] = []
    for _ in range(count):
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 2),
                speed_y=rng.uniform(0.18, 0.42),
                drift_x=rng.uniform(-0.12, 0.16),
                char=rng.choice(chars),
                color=rng.choice(colors),
            )
        )
    return flakes


def step_snowflakes(flakes: list[Snowflake], tick: int) -> None:
    for idx, f in enumerate(flakes):
        wobble = 0.08 if ((tick + idx) % 6) < 3 else -0.05
        f.x = (f.x + f.drift_x + wobble) % WIDTH
        f.y = f.y + f.speed_y
        if f.y >= HEIGHT - 2:
            f.y = 0.0


def dip_animation_state(tick: int) -> tuple[int, int, int, bool]:
    """Return (dip_number_1_to_4, rod_offset_y, batch_number, is_submerged).

    Each dip cycle takes 16 ticks:
      0..3:   raised, holding/cooling
      4..6:   lowering toward vat
      7..10:  submerged in hot wax vat
      11..13: lifting up with fresh wax layer
      14..15: pause at top
    4 dips = 64 ticks per batch.
    """
    cycle_len = 16
    dips_per_batch = 4
    batch_len = cycle_len * dips_per_batch
    batch_num = (tick // batch_len) + 1
    in_batch = tick % batch_len
    dip_idx = in_batch // cycle_len  # 0..3
    phase = in_batch % cycle_len

    if phase <= 3:
        offset_y = 0
        submerged = False
        thickness = dip_idx
    elif phase <= 6:
        offset_y = 1
        submerged = False
        thickness = dip_idx
    elif phase <= 10:
        offset_y = 2
        submerged = True
        thickness = dip_idx + 1
    elif phase <= 13:
        offset_y = 1
        submerged = False
        thickness = dip_idx + 1
    else:
        offset_y = 0
        submerged = False
        thickness = dip_idx + 1

    return thickness, offset_y, batch_num, submerged


def draw_sky_and_snow(canvas: Canvas, flakes: list[Snowflake], tick: int) -> None:
    stars = [(2, 0), (11, 0), (24, 0), (39, 0), (52, 0), (57, 1), (1, 2)]
    for i, (sx, sy) in enumerate(stars):
        ch = "*" if (tick + i) % 8 < 5 else "."
        canvas.put(sx, sy, ch, fg=C_SKY_STAR)

    for f in flakes:
        ix = int(f.x) % WIDTH
        iy = int(f.y) % (HEIGHT - 2)
        # Keep snow outside the covered stall interior (cols 6..54, rows 2..13)
        in_stall = 5 <= ix <= 54 and 2 <= iy <= 13
        if not in_stall:
            canvas.put(ix, iy, f.char, fg=f.color)


def draw_stall_structure(canvas: Canvas, tick: int) -> None:
    # Snow-capped roof (row 1, cols 5..54)
    canvas.put_text(5, 1, "▄" * 50, fg=C_SNOW_BRIGHT)

    # Striped festive awning (row 2, cols 4..55)
    canvas.put(4, 2, "╱", fg=C_SNOW_SOFT)
    for x in range(5, 55):
        stripe = ((x - 5) // 2) % 3
        if stripe == 0:
            fg = C_AWNING_RED
        elif stripe == 1:
            fg = C_AWNING_CREAM
        else:
            fg = C_AWNING_GREEN
        canvas.put(x, 2, "▓", fg=fg)
    canvas.put(55, 2, "╲", fg=C_SNOW_SOFT)

    # Eaves with twinkling lights and sign (row 3)
    canvas.put(4, 3, "╞", fg=C_WOOD_DARK)
    light_colors = [C_LIGHT_RED, C_LIGHT_GOLD, C_LIGHT_GREEN, C_LIGHT_BLUE]
    for x in range(5, 55):
        if x in (7, 11, 15, 44, 48, 52):
            c_idx = (x + tick // 3) % len(light_colors)
            bulb = "o" if (tick + x) % 4 != 0 else "*"
            canvas.put(x, 3, bulb, fg=light_colors[c_idx])
        else:
            canvas.put(x, 3, "═", fg=C_WOOD_DARK)
    canvas.put(55, 3, "╡", fg=C_WOOD_DARK)

    sign = " BEESWAX CANDLES "
    sign_x = 21
    canvas.put(sign_x - 1, 3, "[", fg=C_WOOD_LIGHT, bg=C_SIGN_BG)
    canvas.put_text(sign_x, 3, sign, fg=C_SIGN_FG, bg=C_SIGN_BG)
    canvas.put(sign_x + len(sign), 3, "]", fg=C_WOOD_LIGHT, bg=C_SIGN_BG)

    # Wooden stall posts (rows 4..13)
    for y in range(4, 14):
        canvas.put(5, y, "│", fg=C_WOOD_DARK)
        canvas.put(54, y, "│", fg=C_WOOD_DARK)

    # Countertop (row 14)
    canvas.put_text(2, 14, "▄▄▄", fg=C_SNOW_BRIGHT)
    canvas.put(5, 14, "┴", fg=C_WOOD_DARK)
    canvas.put_text(6, 14, "═" * 48, fg=C_WOOD_MED)
    canvas.put(54, 14, "┴", fg=C_WOOD_DARK)
    canvas.put_text(55, 14, "▄▄▄", fg=C_SNOW_BRIGHT)


def draw_candle_maker(canvas: Canvas, rod_offset_y: int, tick: int) -> None:
    # Knit winter hat with pom-pom
    canvas.put(11, 4, "*", fg=C_SNOW_BRIGHT)
    canvas.put_text(9, 5, "▄███▄", fg=C_HAT_RED)

    # Face (gentle blink occasionally)
    eye = "-" if (tick % 29) == 0 else "^"
    canvas.put_text(8, 6, f"( {eye}.{eye} )", fg=C_SKIN)

    # Scarf & collar
    canvas.put_text(8, 7, "╭─", fg=C_COAT)
    canvas.put_text(10, 7, "═══", fg=C_SCARF)
    canvas.put_text(13, 7, "─╮", fg=C_COAT)

    # Torso & apron
    canvas.put(8, 8, "│", fg=C_COAT)
    canvas.put_text(9, 8, "▓▓▓▓▓", fg=C_APRON)
    canvas.put(14, 8, "│", fg=C_COAT)

    canvas.put(8, 9, "│", fg=C_COAT)
    canvas.put_text(9, 9, "▓▓▓▓▓", fg=C_APRON)
    canvas.put(14, 9, "│", fg=C_COAT)

    canvas.put_text(8, 10, "╰─┬─┬─╯", fg=C_COAT)
    canvas.put(10, 11, "│", fg=C_WOOD_DARK)
    canvas.put(12, 11, "│", fg=C_WOOD_DARK)
    canvas.put(10, 12, "│", fg=C_WOOD_DARK)
    canvas.put(12, 12, "│", fg=C_WOOD_DARK)
    canvas.put_text(9, 13, "══╧═╧══", fg=C_WOOD_DARK)

    # Arm extending to hold the dipping pole (hand 'o' at x=16, y=6+rod_offset_y)
    if rod_offset_y == 0:
        canvas.put_text(15, 6, "─o", fg=C_SKIN)
    elif rod_offset_y == 1:
        canvas.put_text(15, 7, "─o", fg=C_SKIN)
    else:
        canvas.put(14, 7, "╲", fg=C_COAT)
        canvas.put_text(15, 8, "─o", fg=C_SKIN)


def draw_dipping_candles(
    canvas: Canvas,
    thickness: int,
    rod_offset_y: int,
    submerged: bool,
) -> None:
    rod_y = 6 + rod_offset_y
    # Wooden dipping pole held from x=17 to x=33
    canvas.put_text(17, rod_y, "──┬───┬───┬───┬──", fg=C_WOOD_LIGHT)

    candle_xs = [19, 23, 27, 31]
    candle_colors = [C_WAX_GOLD, C_WAX_RED, C_WAX_CREAM, C_WAX_GREEN]

    for idx, cx in enumerate(candle_xs):
        col = candle_colors[idx]
        # Short wick string from rod to candle top
        canvas.put(cx, rod_y + 1, "│", fg=C_WICK)

        # Candle body rows (2 rows tall; clipped by wax vat surface at y=11)
        for dy in (2, 3):
            cy = rod_y + dy
            if submerged and cy >= 11:
                continue
            if thickness == 0:
                canvas.put(cx, cy, "|", fg=C_WICK)
            elif thickness == 1:
                canvas.put(cx, cy, "│", fg=C_WAX_CREAM)
            elif thickness == 2:
                canvas.put(cx, cy, "┃", fg=col)
            elif thickness == 3:
                canvas.put(cx, cy, "▓", fg=col)
            else:
                canvas.put(cx, cy, "█", fg=col)
                if cx + 1 < 36:
                    canvas.put(cx + 1, cy, "▌", fg=col)


def draw_wax_vat_and_hearth(canvas: Canvas, tick: int, submerged: bool) -> None:
    # Rising warm steam above the vat
    steam_cols = [21, 25, 29, 33]
    for i, sx in enumerate(steam_cols):
        sy = 9 - ((tick // 2 + i) % 3)
        ch = "~" if (tick + i) % 2 == 0 else "."
        if canvas.chars[sy][sx] == " ":
            canvas.put(sx, sy, ch, fg=C_STEAM)

    # Copper vat rim & melted beeswax (rows 10..12, cols 18..36)
    canvas.put(18, 10, "╭", fg=C_COPPER)
    for x in range(19, 36):
        canvas.put(x, 10, "═", fg=C_COPPER)
    canvas.put(36, 10, "╮", fg=C_COPPER)

    # Melted wax surface at row 11
    canvas.put(18, 11, "│", fg=C_COPPER)
    for x in range(19, 36):
        if submerged and (tick % 2 == 0):
            wave = "~" if (x + tick) % 2 == 0 else "≈"
        else:
            wave = "≈" if (x + tick // 2) % 3 != 0 else "~"
        wax_c = C_WAX_GOLD if (x + tick) % 2 == 0 else C_WAX_AMBER
        canvas.put(x, 11, wave, fg=wax_c)
    canvas.put(36, 11, "│", fg=C_COPPER)

    # Copper vat base at row 12
    canvas.put(18, 12, "╰", fg=C_COPPER_DARK)
    canvas.put_text(19, 12, "─" * 17, fg=C_COPPER_DARK)
    canvas.put(36, 12, "╯", fg=C_COPPER_DARK)

    # Hearth embers under the vat (row 13)
    canvas.put(20, 13, "╭", fg=C_GROUND)
    for x in range(21, 34):
        phase = (x + tick) % 4
        if phase == 0:
            canvas.put(x, 13, "^", fg=C_FLAME_CORE)
        elif phase == 1:
            canvas.put(x, 13, "*", fg=C_FLAME_OUTER)
        elif phase == 2:
            canvas.put(x, 13, "▄", fg=C_EMBER)
        else:
            canvas.put(x, 13, "^", fg=C_FLAME_OUTER)
    canvas.put(34, 13, "╮", fg=C_GROUND)


def draw_display_rack(canvas: Canvas, tick: int) -> None:
    # Wooden shelf frame on the right (cols 40..51, rows 5..13)
    canvas.put_text(40, 5, "╭──────────╮", fg=C_WOOD_MED)
    for y in range(6, 14):
        canvas.put(40, y, "│", fg=C_WOOD_MED)
        canvas.put(51, y, "│", fg=C_WOOD_MED)

    # Top shelf: lit display candles with flickering flames (rows 6..7)
    flame_a = ")" if (tick // 2) % 2 == 0 else "("
    flame_b = "(" if (tick // 3) % 2 == 0 else "^"
    canvas.put(42, 6, flame_a, fg=C_FLAME_CORE)
    canvas.put(45, 6, flame_b, fg=C_FLAME_OUTER)
    canvas.put(48, 6, flame_a, fg=C_FLAME_CORE)

    canvas.put(42, 7, "█", fg=C_WAX_RED)
    canvas.put(45, 7, "█", fg=C_WAX_GOLD)
    canvas.put(48, 7, "█", fg=C_WAX_GREEN)

    # Shelf divider 1
    canvas.put_text(40, 8, "├──────────┤", fg=C_WOOD_MED)

    # Middle shelf: cooling dipped candles (rows 9..10)
    for sx, col in ((42, C_WAX_CREAM), (44, C_WAX_GOLD), (46, C_WAX_RED), (48, C_WAX_GREEN)):
        canvas.put(sx, 9, "│", fg=C_WICK)
        canvas.put(sx, 10, "█", fg=col)

    # Shelf divider 2
    canvas.put_text(40, 11, "├──────────┤", fg=C_WOOD_MED)

    # Bottom shelf: beeswax blocks & coiled wicks (rows 12..13)
    canvas.put_text(42, 12, "▓▓", fg=C_WAX_GOLD)
    canvas.put_text(45, 12, "░░", fg=C_WAX_CREAM)
    canvas.put_text(48, 12, "◎◎", fg=C_WICK)
    canvas.put_text(40, 13, "╰──────────╯", fg=C_WOOD_MED)


def draw_ground_and_footer(
    canvas: Canvas,
    tick: int,
    thickness: int,
    batch_num: int,
) -> None:
    # Snowy cobblestones (rows 15..16)
    for x in range(WIDTH):
        ch15 = "▓" if (x % 4 != 0) else "▒"
        fg15 = C_SNOW_SOFT if (x % 5 != 0) else C_SNOW_BLUE
        canvas.put(x, 15, ch15, fg=fg15)

        if (x + 2) % 9 == 0:
            canvas.put(x, 16, "*", fg=C_SNOW_BRIGHT)
        elif x % 3 == 0:
            canvas.put(x, 16, "░", fg=C_SNOW_BLUE)
        else:
            canvas.put(x, 16, "▒", fg=C_GROUND)

    # Bottom status line (row 17)
    dip_display = max(1, min(4, thickness))
    status = (
        f"  *  Snowy Christmas Market  *  Dip {dip_display}/4"
        f"  *  Batch #{batch_num:<2d}  "
    )
    padded = status[:WIDTH].ljust(WIDTH)
    canvas.put_text(0, 17, padded, fg=C_FOOTER)
    # Highlight stars on footer
    for i, ch in enumerate(padded):
        if ch == "*":
            star_c = C_FLAME_CORE if (tick + i) % 4 < 2 else C_SNOW_BRIGHT
            canvas.put(i, 17, "*", fg=star_c)


def render_frame(
    tick: int,
    flakes: list[Snowflake],
    color: bool = True,
) -> str:
    """Build and render one 60x18 frame for the given tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    thickness, rod_offset_y, batch_num, submerged = dip_animation_state(tick)

    draw_sky_and_snow(canvas, flakes, tick)
    draw_stall_structure(canvas, tick)
    draw_candle_maker(canvas, rod_offset_y, tick)
    draw_wax_vat_and_hearth(canvas, tick, submerged)
    draw_dipping_candles(canvas, thickness, rod_offset_y, submerged)
    draw_display_rack(canvas, tick)
    draw_ground_and_footer(canvas, tick, thickness, batch_num)

    return canvas.render(color=color)


def run_once(color: bool = True) -> None:
    flakes = make_snowflakes(seed=2026, count=28)
    # Tick 46: Dip 3/4, freshly dipped beeswax candles lifted above the steaming vat
    frame = render_frame(tick=46, flakes=flakes, color=color)
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 10.0) -> None:
    flakes = make_snowflakes(seed=2026, count=28)
    delay = 1.0 / max(1.0, fps)
    tick = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(tick=tick, flakes=flakes, color=True)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            step_snowflakes(flakes, tick)
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A candle maker dipping candles at a snowy Christmas market."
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
        run_once(color=True)
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
