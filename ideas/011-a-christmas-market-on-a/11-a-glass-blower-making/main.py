#!/usr/bin/env python3
"""A glass blower making a Christmas bauble on a snowy evening."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI 16/256-color foreground codes (standard library only, no external deps)
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME = "\x1b[H"

C_DEFAULT = ""
C_SNOW = "\x1b[97m"        # bright white
C_SKY = "\x1b[38;5;75m"      # soft winter blue
C_STAR = "\x1b[38;5;229m"    # pale starlight
C_WOOD_DARK = "\x1b[38;5;94m"
C_WOOD = "\x1b[38;5;130m"    # warm stall wood
C_WOOD_LIGHT = "\x1b[38;5;180m"
C_BRICK = "\x1b[38;5;124m"   # furnace brick
C_BRICK_HI = "\x1b[38;5;166m"
C_FIRE_RED = "\x1b[38;5;196m"
C_FIRE_ORG = "\x1b[38;5;208m"
C_FIRE_YEL = "\x1b[38;5;220m"
C_FIRE_WHT = "\x1b[38;5;231m"
C_PIPE = "\x1b[38;5;250m"     # iron blowpipe
C_SKIN = "\x1b[38;5;223m"
C_RED = "\x1b[38;5;196m"
C_GREEN = "\x1b[38;5;34m"
C_GOLD = "\x1b[38;5;220m"
C_CYAN = "\x1b[38;5;51m"
C_BLUE = "\x1b[38;5;39m"
C_MAGENTA = "\x1b[38;5;205m"
C_APRON = "\x1b[38;5;137m"
C_GROUND = "\x1b[38;5;153m"
C_CAPTION = "\x1b[38;5;223m"

BAUBLE_THEMES = [
    ("ruby", C_RED, C_GOLD),
    ("emerald", C_GREEN, C_GOLD),
    ("sapphire", C_BLUE, C_SNOW),
    ("golden", C_GOLD, C_RED),
]

FAIRY_COLORS = [C_RED, C_GOLD, C_GREEN, C_CYAN]

# Deterministic snowflake tracks so the scene is reproducible and smooth
SNOWFLAKES = [
    (2, 0, 1, "*"), (8, 3, 2, "."), (15, 1, 1, "+"), (22, 5, 2, "·"),
    (29, 2, 1, "*"), (36, 0, 2, "."), (43, 4, 1, "+"), (51, 1, 2, "*"),
    (57, 3, 1, "."), (5, 14, 1, "·"), (19, 15, 2, "*"), (33, 16, 1, "."),
    (46, 15, 2, "+"), (55, 14, 1, "*"), (12, 6, 1, "·"), (38, 8, 2, "."),
]


class Canvas:
    """Fixed 60x18 character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[C_DEFAULT] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = C_DEFAULT) -> None:
        """Draw text starting at (x, y), clipping safely to canvas bounds."""
        if not (0 <= y < self.height):
            return
        row_c = self.chars[y]
        row_col = self.colors[y]
        for i, ch in enumerate(text):
            cx = x + i
            if 0 <= cx < self.width:
                row_c[cx] = ch
                row_col[cx] = color

    def put_if_empty(self, x: int, y: int, ch: str, color: str = C_DEFAULT) -> None:
        """Draw a single character only if the target cell is a space."""
        if 0 <= x < self.width and 0 <= y < self.height:
            if self.chars[y][x] == " ":
                self.chars[y][x] = ch
                self.colors[y][x] = color

    def render(self) -> str:
        """Render the buffer into ANSI-colored lines (at most WIDTH x HEIGHT)."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = C_DEFAULT
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != cur_color:
                    parts.append(RESET if col == C_DEFAULT else col)
                    cur_color = col
                parts.append(ch)
            if cur_color != C_DEFAULT:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _draw_sky_and_stall(canvas: Canvas, tick: int) -> None:
    """Draw the starry evening sky, snow-topped market stall, and fairy lights."""
    # Row 0: evening sky with stars and stall banner
    sky_stars = [(3, "."), (10, "*"), (48, "."), (55, "*")]
    for sx, sch in sky_stars:
        col = C_STAR if (tick + sx) % 6 != 0 else C_SKY
        canvas.put(sx, 0, sch, col)

    banner = "~* GLASSBLOWER'S STALL *~"
    canvas.put(17, 0, banner, C_GOLD)

    # Row 1: snow-capped roof
    canvas.put(0, 1, "▄" * WIDTH, C_SNOW)
    # Row 2: timber eaves
    canvas.put(0, 2, "▓░" * (WIDTH // 2), C_WOOD)

    # Row 3: twinkling fairy lights under the eaves
    for x in range(1, WIDTH - 1, 4):
        idx = (x // 4 + tick // 4) % len(FAIRY_COLORS)
        bulbs = "*" if (x // 4 + tick // 3) % 2 == 0 else "o"
        canvas.put(x, 3, bulbs, FAIRY_COLORS[idx])
        for dx in (1, 2, 3):
            if x + dx < WIDTH - 1:
                canvas.put(x + dx, 3, "─", C_WOOD_DARK)

    # Bottom counter & snowy cobblestone ground (rows 14..16)
    canvas.put(0, 14, "▄" * WIDTH, C_WOOD_LIGHT)
    canvas.put(0, 15, "▓░" * (WIDTH // 2), C_WOOD_DARK)
    snow_ground = " .  *   ~  .   *   .  ~   *   .   ~  *   .   *   ~  .   *   "
    canvas.put(0, 16, snow_ground[:WIDTH], C_GROUND)


def _draw_furnace(canvas: Canvas, tick: int) -> None:
    """Draw the glowing glassblower's furnace on the left."""
    canvas.put(1, 4, "┌─────────┐", C_BRICK)
    canvas.put(1, 5, "│ ░░░░░░░ │", C_BRICK_HI)
    canvas.put(1, 6, "│╔═══════╗│", C_WOOD_LIGHT)
    canvas.put(1, 7, "│║       ║│", C_WOOD_LIGHT)
    canvas.put(1, 8, "│║       ║│", C_WOOD_LIGHT)
    canvas.put(1, 9, "│║       ║│", C_WOOD_LIGHT)
    canvas.put(1, 10, "│╚═══════╝│", C_WOOD_LIGHT)
    canvas.put(1, 11, "├─────────┤", C_BRICK)
    canvas.put(1, 12, "│▓▓▓▓▓▓▓▓▓│", C_BRICK_HI)
    canvas.put(1, 13, "│▓▓▓▓▓▓▓▓▓│", C_BRICK)

    # Animated flames inside the glory hole (cols 3..9, rows 7..9)
    flame_chars = ["~", "^", "*", "&", "@"]
    for y in range(7, 10):
        for x in range(3, 10):
            phase = (x * 3 + y * 5 + tick) % 7
            if y == 8 and 4 <= x <= 8:
                ch = "@" if phase % 2 == 0 else "*"
                col = C_FIRE_WHT if phase < 2 else C_FIRE_YEL
            elif y == 7:
                ch = flame_chars[phase % 3]
                col = C_FIRE_ORG if phase % 2 == 0 else C_FIRE_RED
            else:
                ch = flame_chars[(phase + 1) % 4]
                col = C_FIRE_YEL if phase % 2 == 0 else C_FIRE_ORG
            canvas.put(x, y, ch, col)

    # Rising embers above the furnace
    ember_y = 4 - (tick % 3)
    if ember_y >= 3:
        canvas.put_if_empty(5 + (tick % 3), ember_y, ".", C_FIRE_YEL)


def _draw_rack(canvas: Canvas, tick: int, finished_count: int) -> None:
    """Draw the wooden display rack with finished colourful baubles on the right."""
    canvas.put(41, 4, "┌───────────────┐", C_WOOD)
    canvas.put(41, 5, "│  BAUBLE RACK  │", C_GOLD)
    canvas.put(41, 6, "│ ┬   ┬   ┬   ┬ │", C_WOOD_LIGHT)
    canvas.put(41, 7, "│ │   │   │   │ │", C_WOOD_LIGHT)
    canvas.put(41, 8, "│               │", C_WOOD)
    canvas.put(41, 9, "│               │", C_WOOD)
    canvas.put(41, 10, "│ ┬   ┬   ┬   ┬ │", C_WOOD_LIGHT)
    canvas.put(41, 11, "│ │   │   │   │ │", C_WOOD_LIGHT)
    canvas.put(41, 12, "│               │", C_WOOD)
    canvas.put(41, 13, "└───────────────┘", C_WOOD)

    rack_slots = [
        (42, 8, C_RED, C_GOLD),
        (46, 8, C_GREEN, C_SNOW),
        (50, 8, C_BLUE, C_CYAN),
        (54, 8, C_GOLD, C_RED),
        (42, 12, C_MAGENTA, C_SNOW),
        (46, 12, C_CYAN, C_GOLD),
        (50, 12, C_RED, C_SNOW),
        (54, 12, C_GREEN, C_GOLD),
    ]
    for i, (rx, ry, b_col, s_col) in enumerate(rack_slots):
        sparkle = (tick + i * 2) % 8 == 0
        glyph = "*" if sparkle else ("@" if i % 2 == 0 else "O")
        col = s_col if sparkle else b_col
        canvas.put(rx, ry, "(", b_col)
        canvas.put(rx + 1, ry, glyph, col)
        canvas.put(rx + 2, ry, ")", b_col)

    # Show a tiny tally badge on row 9
    tally = f"Made: {finished_count:02d}"
    canvas.put(45, 9, tally, C_WOOD_LIGHT)


def _draw_glassblower(canvas: Canvas, blowing: bool, arm_extend: bool) -> None:
    """Draw the cozy winter-clad glassblower facing left toward the bauble."""
    # Pom-pom and winter beanie
    canvas.put(31, 4, "*", C_SNOW)
    canvas.put(30, 5, "╭─╮", C_RED)
    canvas.put(29, 6, "▄███▄", C_SNOW)
    # Face: cheeks puff out while blowing!
    if blowing:
        canvas.put(29, 7, "(o  )", C_SKIN)
        canvas.put(28, 7, "═", C_PIPE)
    else:
        canvas.put(29, 7, "(^ ^)", C_SKIN)
    # Warm striped scarf
    canvas.put(29, 8, "╞═══╡", C_GREEN)
    canvas.put(34, 8, "~", C_RED)
    # Torso & leather apron
    canvas.put(29, 9, "│▓▓▓│", C_APRON)
    canvas.put(29, 10, "│▓▓▓│", C_APRON)
    canvas.put(29, 11, "└─┬─┘", C_APRON)
    # Arms reaching for the blowpipe
    if arm_extend:
        canvas.put(27, 9, "─┘", C_WOOD_LIGHT)
    else:
        canvas.put(28, 9, "┘", C_WOOD_LIGHT)
    # Boots
    canvas.put(29, 12, "│ │", C_WOOD_DARK)
    canvas.put(29, 13, "▀ ▀", C_WOOD_DARK)


def _draw_pipe_and_bauble(
    canvas: Canvas,
    phase_name: str,
    progress: float,
    theme_idx: int,
    tick: int,
) -> None:
    """Draw the iron blowpipe and the evolving molten/finished bauble."""
    _, main_col, accent_col = BAUBLE_THEMES[theme_idx % len(BAUBLE_THEMES)]

    if phase_name == "gather":
        # Pipe extends left into the furnace mouth
        canvas.put(12, 8, "════════════════", C_PIPE)
        canvas.put(28, 8, "═", C_PIPE)
        # Glowing white-hot gather at col 10..11
        pulse = C_FIRE_WHT if tick % 2 == 0 else C_FIRE_YEL
        canvas.put(10, 8, "(@)", pulse)

    elif phase_name == "blow":
        # Pipe held in center-left; bauble inflates from small -> medium -> full
        canvas.put(20, 8, "════════", C_PIPE)
        if progress < 0.35:
            canvas.put(17, 8, "(o)", C_FIRE_ORG)
        elif progress < 0.70:
            canvas.put(16, 7, "╭─╮", C_FIRE_ORG)
            canvas.put(15, 8, "( * )", C_FIRE_YEL)
            canvas.put(16, 9, "╰─╯", C_FIRE_ORG)
        else:
            # Transitioning from hot orange to the bauble's festive colour
            col = main_col if progress > 0.85 else C_FIRE_RED
            canvas.put(15, 6, "╭───╮", col)
            canvas.put(14, 7, "│ ~*~ │", col)
            canvas.put(14, 8, "│ ~~~ │", col)
            canvas.put(15, 9, "╰───╯", col)

    elif phase_name == "decorate":
        canvas.put(21, 8, "═══════", C_PIPE)
        # Full bauble with brass cap & shimmering festive swirl
        canvas.put(16, 5, "_╤_", C_GOLD)
        canvas.put(15, 6, "╭───╮", main_col)
        canvas.put(14, 7, "│", main_col)
        canvas.put(15, 7, " ~*~ ", accent_col if tick % 2 == 0 else C_SNOW)
        canvas.put(20, 7, "│", main_col)
        canvas.put(14, 8, "│", main_col)
        canvas.put(15, 8, " ~~~ ", accent_col)
        canvas.put(20, 8, "│", main_col)
        canvas.put(15, 9, "╰───╯", main_col)
        # Sparkles around the freshly decorated bauble
        if tick % 2 == 0:
            canvas.put_if_empty(13, 6, "*", accent_col)
            canvas.put_if_empty(21, 10, "+", C_SNOW)
        else:
            canvas.put_if_empty(13, 10, "+", C_SNOW)
            canvas.put_if_empty(21, 6, "*", accent_col)

    else:  # "admire"
        # Pipe lowered slightly, finished bauble gleaming
        canvas.put(21, 9, "═══════", C_PIPE)
        canvas.put(16, 5, "_╤_", C_GOLD)
        canvas.put(15, 6, "╭───╮", main_col)
        canvas.put(14, 7, "│", main_col)
        canvas.put(15, 7, " ✦*✦ ", accent_col)
        canvas.put(20, 7, "│", main_col)
        canvas.put(14, 8, "│", main_col)
        canvas.put(15, 8, " ~~~ ", main_col)
        canvas.put(20, 8, "│", main_col)
        canvas.put(15, 9, "╰───╯", main_col)
        canvas.put_if_empty(13, 7, "*", C_SNOW)
        canvas.put_if_empty(21, 7, "*", accent_col)


def _draw_snow(canvas: Canvas, tick: int) -> None:
    """Overlay gentle falling snow on open-air empty cells."""
    for base_x, base_y, speed, glyph in SNOWFLAKES:
        y = (base_y + (tick * speed) // 3) % (HEIGHT - 1)
        sway = int(round(math.sin((tick + base_x) * 0.25)))
        x = (base_x + sway) % WIDTH
        # Keep snow outside the furnace, rack, and glassblower's immediate space
        if 4 <= y <= 13 and (x <= 12 or 27 <= x <= 35 or x >= 40):
            continue
        canvas.put_if_empty(x, y, glyph, C_SNOW)


def render_frame(tick: int, once: bool = False) -> str:
    """Build one 60x18 ANSI-colored frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)

    cycle_len = 100
    step = tick % cycle_len
    theme_idx = tick // cycle_len
    finished_count = 8 + theme_idx

    if step < 20:
        phase_name = "gather"
        progress = step / 20.0
        blowing = False
        arm_extend = True
        status = "Gathering molten glass from the furnace..."
    elif step < 58:
        phase_name = "blow"
        progress = (step - 20) / 38.0
        blowing = True
        arm_extend = False
        theme_name = BAUBLE_THEMES[theme_idx % len(BAUBLE_THEMES)][0]
        status = f"Blowing a {theme_name} Christmas bauble..."
    elif step < 82:
        phase_name = "decorate"
        progress = (step - 58) / 24.0
        blowing = False
        arm_extend = False
        status = "Swirling gold onto the warm bauble..."
    else:
        phase_name = "admire"
        progress = (step - 82) / 18.0
        blowing = False
        arm_extend = False
        status = "A shimmering bauble ready for the tree!"

    _draw_sky_and_stall(canvas, tick)
    _draw_furnace(canvas, tick)
    _draw_rack(canvas, tick, finished_count)
    _draw_glassblower(canvas, blowing=blowing, arm_extend=arm_extend)
    _draw_pipe_and_bauble(canvas, phase_name, progress, theme_idx, tick)
    _draw_snow(canvas, tick)

    # Row 17: concise caption
    hint = "Snowy Market" if once else "[Ctrl+C to exit]"
    left_pad = f" {status}"
    right_pad = f"{hint} "
    gap = max(1, WIDTH - len(left_pad) - len(right_pad))
    caption = (left_pad + (" " * gap) + right_pad)[:WIDTH]
    canvas.put(0, HEIGHT - 1, caption, C_CAPTION)

    return canvas.render()


def run_animation(fps: float = 10.0) -> int:
    """Run the continuous terminal animation until Ctrl+C."""
    stop = False

    def _handle_sig(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    delay = 1.0 / fps
    tick = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while not stop:
            frame = render_frame(tick, once=False)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A glass blower making a bauble at a snowy Christmas market."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI execution."""
    args = parse_args(argv)
    if args.once:
        # Tick 68 shows the glowing, decorated ruby bauble at its peak moment.
        print(render_frame(68, once=True))
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
