#!/usr/bin/env python3
"""A winter street where the lamps switch on one after another."""

from __future__ import annotations

import argparse
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
LAMP_XS = (7, 22, 38, 53)

# ANSI SGR color codes
RESET = "\x1b[0m"
DIM_BLUE = "\x1b[34m"
DARK_GRAY = "\x1b[90m"
SILVER = "\x1b[37m"
BRIGHT_WHITE = "\x1b[97m"
CYAN_WHITE = "\x1b[96m"
MOON_YELLOW = "\x1b[93m"
WARM_YELLOW = "\x1b[93m"
WARM_AMBER = "\x1b[33m"
LAMP_GLOW_BG = "\x1b[43;97m"
LAMP_FLICKER = "\x1b[33m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
RED = "\x1b[31m"
BRIGHT_RED = "\x1b[91m"
BROWN = "\x1b[33m"
BLUE_SNOW = "\x1b[36m"

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"


class Canvas:
    """A 60x18 character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_str(self, x: int, y: int, text: str, color: str = "") -> None:
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def get(self, x: int, y: int) -> tuple[str, str]:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.chars[y][x], self.colors[y][x]
        return " ", ""

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                ch = self.chars[y][x]
                col = self.colors[y][x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def lamp_states_for_frame(frame: int) -> list[int]:
    """Return state (0=off, 1=flicker, 2=on) for each of the 4 lamps.

    Cycle length is 96 frames:
    - Frames 0..7: all off (twilight)
    - Lamp 0 lights up around frame 8
    - Lamp 1 lights up around frame 20
    - Lamp 2 lights up around frame 32
    - Lamp 3 lights up around frame 44
    - Frames 48..79: all 4 lamps glow warmly
    - Frames 80..95: lamps switch off one by one to restart the loop
    """
    t = frame % 96
    on_times = (8, 20, 32, 44)
    off_times = (80, 84, 88, 92)
    states: list[int] = []
    for on_t, off_t in zip(on_times, off_times):
        if t < on_t:
            states.append(0)
        elif t < on_t + 3:
            # Brief warm-up flicker
            states.append(1 if (t - on_t) % 2 == 0 else 2)
        elif t < off_t:
            states.append(2)
        else:
            states.append(0)
    return states


def _draw_sky(canvas: Canvas, frame: int) -> None:
    # Crescent moon in upper right
    canvas.put_str(55, 0, "_", MOON_YELLOW)
    canvas.put_str(54, 1, "/ )", MOON_YELLOW)
    canvas.put_str(53, 2, "(_/", MOON_YELLOW)

    # Twinkling stars
    stars = [
        (3, 0), (11, 1), (18, 0), (26, 1), (34, 0), (42, 1),
        (49, 0), (8, 2), (29, 0), (46, 2), (58, 1),
    ]
    for idx, (sx, sy) in enumerate(stars):
        phase = (frame + idx * 3) % 12
        if phase < 3:
            ch, col = "+", BRIGHT_WHITE
        elif phase < 7:
            ch, col = "*", MOON_YELLOW
        else:
            ch, col = ".", DARK_GRAY
        canvas.put(sx, sy, ch, col)


def _draw_smoke(canvas: Canvas, x: int, top_y: int, frame: int) -> None:
    # Gentle curling chimney smoke
    drift = (frame // 3) % 4
    offsets = [(0, 0), (1 if drift % 2 == 0 else 0, -1), (1, -2)]
    chars = ["(", "~", "."]
    for i, (dx, dy) in enumerate(offsets):
        sy = top_y + dy
        if 0 <= sy < HEIGHT:
            canvas.put(x + dx + (1 if (frame + i) % 6 >= 3 else 0), sy, chars[i], DARK_GRAY)


def _draw_house_left(canvas: Canvas, frame: int, lit_count: int) -> None:
    # Cozy cottage (cols 10..18)
    canvas.put_str(11, 4, "||", RED)
    _draw_smoke(canvas, 11, 3, frame)

    # Snow-covered pitched roof
    canvas.put_str(12, 4, "/~~~\\", BRIGHT_WHITE)
    canvas.put_str(11, 5, "/     \\", SILVER)
    canvas.put_str(10, 6, "/~~~~~~~\\", BRIGHT_WHITE)

    # Cottage walls (rows 7..13, cols 10..18)
    for y in range(7, 14):
        canvas.put(10, y, "|", SILVER)
        canvas.put(18, y, "|", SILVER)
        canvas.put_str(11, y, "       ", "")

    # Warm window & cozy door
    win_col = WARM_YELLOW if lit_count >= 1 else DARK_GRAY
    canvas.put_str(11, 8, "+-+", SILVER)
    canvas.put(11, 9, "|", SILVER)
    canvas.put(12, 9, "#", win_col)
    canvas.put(13, 9, "|", SILVER)
    canvas.put_str(11, 10, "+-+", SILVER)

    # Door
    canvas.put_str(15, 10, ".-.", BROWN)
    for y in range(11, 14):
        canvas.put_str(15, y, "| |", BROWN)
    canvas.put(17, 12, ".", WARM_YELLOW)


def _draw_house_center(canvas: Canvas, frame: int, lit_count: int) -> None:
    # Tall winter townhouse / bakery (cols 26..34)
    canvas.put_str(32, 3, "||", RED)
    _draw_smoke(canvas, 32, 2, frame + 2)

    # Steep gable roof with snow
    canvas.put_str(28, 3, "/~~\\", BRIGHT_WHITE)
    canvas.put_str(27, 4, "/    \\", SILVER)
    canvas.put_str(26, 5, "/      \\", SILVER)
    canvas.put_str(25, 6, "/~~~~~~~~\\", BRIGHT_WHITE)

    # Walls (rows 7..13, cols 26..34)
    for y in range(7, 14):
        canvas.put(26, y, "|", SILVER)
        canvas.put(34, y, "|", SILVER)
        canvas.put_str(27, y, "       ", "")

    # Upper windows
    win_col = WARM_YELLOW if lit_count >= 2 else DARK_GRAY
    canvas.put_str(27, 7, "[=]", win_col)
    canvas.put_str(31, 7, "[=]", win_col)

    # Shopfront window & door
    canvas.put_str(27, 10, "+-+ +-+", SILVER)
    canvas.put(27, 11, "|", SILVER)
    canvas.put(28, 11, "#", win_col)
    canvas.put(29, 11, "|", SILVER)
    canvas.put(31, 11, "|", BROWN)
    canvas.put(32, 11, " ", "")
    canvas.put(33, 11, "|", BROWN)
    canvas.put_str(27, 12, "+-+ |.|", SILVER)
    canvas.put_str(27, 13, "    | |", BROWN)


def _draw_house_right(canvas: Canvas, frame: int, lit_count: int) -> None:
    # Cozy cottage (cols 41..49)
    canvas.put_str(42, 4, "||", RED)
    _draw_smoke(canvas, 42, 3, frame + 4)

    canvas.put_str(43, 4, "/~~~\\", BRIGHT_WHITE)
    canvas.put_str(42, 5, "/     \\", SILVER)
    canvas.put_str(41, 6, "/~~~~~~~\\", BRIGHT_WHITE)

    for y in range(7, 14):
        canvas.put(41, y, "|", SILVER)
        canvas.put(49, y, "|", SILVER)
        canvas.put_str(42, y, "       ", "")

    win_col = WARM_YELLOW if lit_count >= 3 else DARK_GRAY
    canvas.put_str(42, 8, "+-+", SILVER)
    canvas.put(42, 9, "|", SILVER)
    canvas.put(43, 9, "*", win_col)
    canvas.put(44, 9, "|", SILVER)
    canvas.put_str(42, 10, "+-+", SILVER)

    # Wreath on door
    canvas.put_str(46, 10, ".-.", BROWN)
    canvas.put_str(46, 11, "|o|", GREEN)
    canvas.put_str(46, 12, "| |", BROWN)
    canvas.put_str(46, 13, "| |", BROWN)


def _draw_pine_tree(canvas: Canvas, cx: int, base_y: int) -> None:
    # Compact 5-wide snow-dusted pine tree
    canvas.put(cx, base_y - 4, "*", WARM_YELLOW)
    canvas.put_str(cx - 1, base_y - 3, "/^\\", BRIGHT_GREEN)
    canvas.put_str(cx - 2, base_y - 2, "/~*~\\", GREEN)
    canvas.put_str(cx - 2, base_y - 1, "~~|~~", BRIGHT_WHITE)
    canvas.put(cx, base_y, "|", BROWN)


def _draw_street(canvas: Canvas, lamp_states: list[int]) -> None:
    # Snowy sidewalk curb (row 14) and cobblestone street (rows 15..16)
    for x in range(WIDTH):
        canvas.put(x, 14, "_", BRIGHT_WHITE)
        if x % 4 == 0:
            canvas.put(x, 15, ".", DIM_BLUE)
        elif x % 4 == 2:
            canvas.put(x, 15, "_", DIM_BLUE)
        if x % 5 == 1:
            canvas.put(x, 16, "~", BLUE_SNOW)

    # Cast warm light pools onto the snow and street under lit lamps
    for x, state in zip(LAMP_XS, lamp_states):
        if state == 0:
            continue
        radius = 4 if state == 2 else 2
        pool_col = WARM_YELLOW if state == 2 else WARM_AMBER
        for dx in range(-radius, radius + 1):
            px = x + dx
            if 0 <= px < WIDTH:
                if abs(dx) <= 1:
                    canvas.put(px, 14, "=", pool_col)
                    canvas.put(px, 15, ":", pool_col)
                elif abs(dx) <= 3:
                    canvas.put(px, 14, "-", pool_col)
                    canvas.put(px, 15, ".", pool_col)
                else:
                    canvas.put(px, 15, ".", WARM_AMBER)
                if state == 2 and abs(dx) <= 2:
                    canvas.put(px, 16, ".", WARM_AMBER)


def _draw_lamps(canvas: Canvas, lamp_states: list[int]) -> None:
    for x, state in zip(LAMP_XS, lamp_states):
        # Cast-iron post
        for y in range(11, 14):
            canvas.put(x, y, "|", DARK_GRAY)
        canvas.put_str(x - 1, 14, "_|_", SILVER if state == 0 else WARM_AMBER)

        if state == 0:
            # Unlit lantern
            canvas.put_str(x - 1, 8, ".-.", DARK_GRAY)
            canvas.put_str(x - 1, 9, "| |", DARK_GRAY)
            canvas.put_str(x - 1, 10, "`+'", DARK_GRAY)
        elif state == 1:
            # Flickering / warming up
            canvas.put_str(x - 1, 8, ".-.", WARM_AMBER)
            canvas.put(x - 1, 9, "(", WARM_AMBER)
            canvas.put(x, 9, "+", WARM_YELLOW)
            canvas.put(x + 1, 9, ")", WARM_AMBER)
            canvas.put_str(x - 1, 10, "`+'", WARM_AMBER)
        else:
            # Fully lit glowing lantern + warm halo
            canvas.put_str(x - 1, 8, ".-.", WARM_AMBER)
            canvas.put(x - 2, 9, ":", WARM_YELLOW)
            canvas.put(x - 1, 9, "(", WARM_YELLOW)
            canvas.put(x, 9, "@", LAMP_GLOW_BG)
            canvas.put(x + 1, 9, ")", WARM_YELLOW)
            canvas.put(x + 2, 9, ":", WARM_YELLOW)
            canvas.put_str(x - 1, 10, "`+'", WARM_AMBER)
            canvas.put(x, 7, "'", WARM_YELLOW)


def _draw_snowfall(canvas: Canvas, frame: int) -> None:
    # Deterministic gentle falling snow across the sky and street
    rng = random.Random(42)
    num_flakes = 26
    for i in range(num_flakes):
        base_x = rng.randint(0, WIDTH - 1)
        base_y = rng.randint(0, HEIGHT - 2)
        speed = 1 if i % 3 != 0 else 2
        sway = ((frame + i) // 4) % 3 - 1
        x = (base_x + sway) % WIDTH
        y = (base_y + (frame * speed) // 2) % (HEIGHT - 1)
        existing_ch, _ = canvas.get(x, y)
        if existing_ch == " ":
            ch = "*" if i % 4 == 0 else "."
            col = BRIGHT_WHITE if i % 2 == 0 else CYAN_WHITE
            canvas.put(x, y, ch, col)


def _draw_footer(canvas: Canvas, lamp_states: list[int], interactive: bool) -> None:
    lit_count = sum(1 for s in lamp_states if s == 2)
    indicators = " ".join("(*)" if s == 2 else "(+)" if s == 1 else "( )" for s in lamp_states)
    if interactive:
        text = f" * Winter Street *  Lamps {lit_count}/4  {indicators}  Ctrl+C: quit"
    else:
        text = f" * Winter Street *  Lamps lit: {lit_count}/4   {indicators}"
    canvas.put_str(0, HEIGHT - 1, text[:WIDTH], SILVER)
    # Highlight the lit lamp indicators in warm yellow
    idx = text.find("(")
    if idx != -1:
        for i, state in enumerate(lamp_states):
            pos = idx + i * 4
            if pos + 2 < WIDTH and state > 0:
                col = WARM_YELLOW if state == 2 else WARM_AMBER
                canvas.put_str(pos, HEIGHT - 1, "(*)" if state == 2 else "(+)", col)


def render_frame(frame: int, interactive: bool = True) -> str:
    """Render a single 60x18 frame of the winter street."""
    canvas = Canvas(WIDTH, HEIGHT)
    lamp_states = lamp_states_for_frame(frame)
    lit_count = sum(1 for s in lamp_states if s == 2)

    _draw_sky(canvas, frame)
    _draw_pine_tree(canvas, 2, 13)
    _draw_house_left(canvas, frame, lit_count)
    _draw_house_center(canvas, frame, lit_count)
    _draw_house_right(canvas, frame, lit_count)
    _draw_pine_tree(canvas, 57, 13)
    _draw_street(canvas, lamp_states)
    _draw_lamps(canvas, lamp_states)
    _draw_snowfall(canvas, frame)
    _draw_footer(canvas, lamp_states, interactive=interactive)
    return canvas.render()


def run_once() -> None:
    """Print one finished picture (all 4 lamps lit) and exit."""
    # Frame 60 is right in the middle of the all-lamps-lit window
    print(render_frame(60, interactive=False))


def run_animation(fps: float = 8.0) -> None:
    """Run the continuous terminal animation until Ctrl+C."""
    delay = 1.0 / fps
    frame = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            output = render_frame(frame, interactive=True)
            sys.stdout.write(HOME_CURSOR + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A winter street where the lamps switch on one after another."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
