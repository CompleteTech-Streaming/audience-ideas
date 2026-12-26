"""Terminal animation: A row of nutcracker soldiers marching past."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
FRAME_DELAY = 0.16

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# 256-color palette
SKY_TOP = 17
SKY_BOT = 18
STAR_GOLD = 220
SNOW_WHITE = 255
SNOW_DIM = 250
PINE_DARK = 22
PINE_LIGHT = 28
GOLD = 220
GOLD_DARK = 178
CRIMSON = 160
CRIMSON_LIGHT = 196
BLACK = 16
CHARCOAL = 236
PEACH = 223
CHEEK = 210
WHITE = 231
BLUE_PANTS = 25
GROUND_SNOW = 254
GROUND_ICE = 153
COBBLE_BG = 237
COBBLE_FG = 242
WARM_WINDOW = 221
BANNER_BG = 52
BANNER_FG = 220


@dataclass
class Cell:
    ch: str = " "
    fg: int | None = None
    bg: int | None = None


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def make_canvas(width: int = WIDTH, height: int = HEIGHT) -> list[list[Cell]]:
    """Create a blank canvas of Cells."""
    return [[Cell() for _ in range(width)] for _ in range(height)]


def put_char(
    canvas: list[list[Cell]],
    x: int,
    y: int,
    ch: str,
    fg: int | None = None,
    bg: int | None = None,
) -> None:
    """Safely draw a single character onto the canvas if within bounds."""
    if 0 <= y < len(canvas) and 0 <= x < len(canvas[0]):
        cell = canvas[y][x]
        cell.ch = ch
        if fg is not None:
            cell.fg = fg
        if bg is not None:
            cell.bg = bg


def put_text(
    canvas: list[list[Cell]],
    x: int,
    y: int,
    text: str,
    fg: int | None = None,
    bg: int | None = None,
) -> None:
    """Draw a string horizontally starting at (x, y)."""
    for idx, ch in enumerate(text):
        put_char(canvas, x + idx, y, ch, fg=fg, bg=bg)


def draw_background(canvas: list[list[Cell]], frame: int) -> None:
    """Draw the snowy night sky, twinkling stars, falling snow, and parade street."""
    # Sky fill (rows 0..14)
    for y in range(15):
        bg = SKY_TOP if y < 7 else SKY_BOT
        for x in range(WIDTH):
            canvas[y][x] = Cell(" ", WHITE, bg)

    # Top festive banner (row 0)
    for x in range(WIDTH):
        canvas[0][x] = Cell(" ", BANNER_FG, BANNER_BG)
    banner = "*  THE NUTCRACKER PARADE  *"
    put_text(canvas, (WIDTH - len(banner)) // 2, 0, banner, fg=GOLD, bg=BANNER_BG)
    put_text(canvas, 1, 0, "♦ ✦", fg=CRIMSON_LIGHT, bg=BANNER_BG)
    put_text(canvas, WIDTH - 4, 0, "✦ ♦", fg=CRIMSON_LIGHT, bg=BANNER_BG)

    # Crescent moon in top-left sky (rows 1..2)
    put_text(canvas, 3, 1, "▄▀", fg=STAR_GOLD, bg=SKY_TOP)
    put_text(canvas, 3, 2, "▀▄", fg=STAR_GOLD, bg=SKY_TOP)

    # Twinkling stars in upper sky (rows 1..3)
    stars = [(10, 1), (18, 2), (26, 1), (34, 2), (43, 1), (51, 2), (57, 1)]
    for idx, (sx, sy) in enumerate(stars):
        twinkle = (frame + idx) % 6
        ch = "✦" if twinkle < 2 else ("*" if twinkle < 4 else "·")
        fg = STAR_GOLD if twinkle < 3 else SNOW_DIM
        put_char(canvas, sx, sy, ch, fg=fg, bg=SKY_TOP)

    # Falling snowflakes across rows 1..14
    snow_seeds = [
        (7, 1), (14, 4), (21, 2), (29, 6), (36, 3),
        (41, 5), (48, 2), (54, 7), (58, 4), (11, 9),
        (24, 10), (39, 8), (50, 11), (4, 12),
    ]
    for idx, (bx, by) in enumerate(snow_seeds):
        sy = 1 + ((by + frame) % 14)
        sx = (bx + ((frame // 2 + idx) % 3) - 1) % WIDTH
        bg = SKY_TOP if sy < 7 else SKY_BOT
        ch = "*" if idx % 3 == 0 else "·"
        put_char(canvas, sx, sy, ch, fg=SNOW_WHITE, bg=bg)

    # Snowy curb (row 15) and cobblestone street (row 16)
    for x in range(WIDTH):
        snow_ch = "▄" if (x + frame) % 7 == 0 else "█"
        put_char(canvas, x, 15, snow_ch, fg=GROUND_SNOW, bg=SKY_BOT)
        cobble_ch = "▓" if (x + frame) % 2 == 0 else "▒"
        put_char(canvas, x, 16, cobble_ch, fg=COBBLE_FG, bg=COBBLE_BG)

    # Bottom musical march bar (row 17)
    for x in range(WIDTH):
        canvas[17][x] = Cell(" ", GOLD, BANNER_BG)
    beat = frame % 2 == 0
    left_note = "♪ ♫" if beat else "♫ ♪"
    right_note = "♫ ♪" if beat else "♪ ♫"
    center_msg = "LEFT  RIGHT  LEFT  RIGHT" if frame % 4 < 2 else "CLACK!  MARCHING  PAST!"
    put_text(canvas, 2, 17, left_note, fg=GOLD, bg=BANNER_BG)
    put_text(canvas, (WIDTH - len(center_msg)) // 2, 17, center_msg, fg=SNOW_WHITE, bg=BANNER_BG)
    put_text(canvas, WIDTH - 5, 17, right_note, fg=GOLD, bg=BANNER_BG)


def draw_nutcracker(
    canvas: list[list[Cell]],
    x0: int,
    y0: int,
    frame: int,
    plume_color: int,
) -> None:
    """Draw a 10-wide, 12-tall nutcracker soldier at (x0, y0) with ground at y0+11."""
    phase = frame % 4
    # Subtle 1-row bounce on passing strides for upper body
    bob = -1 if phase in (1, 3) else 0
    y = y0 + bob
    jaw_open = phase in (1, 3)

    # Row 0: Plume & shako hat crown
    put_text(canvas, x0 + 4, y + 0, "▄", fg=plume_color)
    put_text(canvas, x0 + 5, y + 0, "▄", fg=GOLD)
    put_text(canvas, x0 + 2, y + 1, "▄████▄", fg=BLACK)

    # Row 2: Shako hat with gold emblem
    put_text(canvas, x0 + 2, y + 2, "██", fg=BLACK)
    put_text(canvas, x0 + 4, y + 2, "▀▄", fg=GOLD)
    put_text(canvas, x0 + 6, y + 2, "██", fg=BLACK)

    # Row 3: Hat brim (gold)
    put_text(canvas, x0 + 1, y + 3, "▀▀▀▀▀▀▀▀", fg=GOLD)

    # Row 4: White hair sides, peach face, dark eyes
    put_char(canvas, x0 + 1, y + 4, "▌", fg=WHITE)
    put_text(canvas, x0 + 2, y + 4, " ", bg=PEACH)
    put_char(canvas, x0 + 3, y + 4, "▀", fg=BLACK, bg=PEACH)
    put_text(canvas, x0 + 4, y + 4, "  ", bg=PEACH)
    put_char(canvas, x0 + 6, y + 4, "▀", fg=BLACK, bg=PEACH)
    put_text(canvas, x0 + 7, y + 4, " ", bg=PEACH)
    put_char(canvas, x0 + 8, y + 4, "▐", fg=WHITE)

    # Row 5: Rosy cheeks + white mustache
    put_char(canvas, x0 + 1, y + 5, "▌", fg=WHITE)
    put_char(canvas, x0 + 2, y + 5, "▄", fg=CHEEK, bg=PEACH)
    put_text(canvas, x0 + 3, y + 5, "▄██▄", fg=WHITE, bg=PEACH)
    put_char(canvas, x0 + 7, y + 5, "▄", fg=CHEEK, bg=PEACH)
    put_char(canvas, x0 + 8, y + 5, "▐", fg=WHITE)

    # Row 6: Nutcracker jaw (clacks open on phases 1 and 3)
    put_char(canvas, x0 + 1, y + 6, "▌", fg=WHITE)
    if jaw_open:
        put_text(canvas, x0 + 2, y + 6, "▀", fg=WHITE, bg=BLACK)
        put_text(canvas, x0 + 3, y + 6, "    ", fg=WHITE, bg=BLACK)
        put_text(canvas, x0 + 7, y + 6, "▀", fg=WHITE, bg=BLACK)
    else:
        put_text(canvas, x0 + 2, y + 6, "▄", fg=PEACH, bg=PEACH)
        put_text(canvas, x0 + 3, y + 6, "▀▀▀▀", fg=WHITE, bg=CRIMSON)
        put_text(canvas, x0 + 7, y + 6, "▄", fg=PEACH, bg=PEACH)
    put_char(canvas, x0 + 8, y + 6, "▐", fg=WHITE)

    # Row 7: Gold epaulets + crimson tunic
    put_char(canvas, x0 + 0, y + 7, "▄", fg=GOLD)
    put_text(canvas, x0 + 1, y + 7, "████████", fg=CRIMSON)
    put_char(canvas, x0 + 9, y + 7, "▄", fg=GOLD)

    # Row 8: Arms swinging + tunic + gold cross-belt
    left_arm_fwd = phase == 0
    right_arm_fwd = phase == 2
    put_char(canvas, x0 + 0, y + 8, "▀" if left_arm_fwd else "█", fg=CRIMSON_LIGHT)
    put_text(canvas, x0 + 1, y + 8, "▌", fg=GOLD, bg=CRIMSON)
    put_text(canvas, x0 + 2, y + 8, "██", fg=CRIMSON)
    put_text(canvas, x0 + 4, y + 8, "▀▄", fg=GOLD, bg=CRIMSON)
    put_text(canvas, x0 + 6, y + 8, "██", fg=CRIMSON)
    put_text(canvas, x0 + 8, y + 8, "▐", fg=GOLD, bg=CRIMSON)
    put_char(canvas, x0 + 9, y + 8, "▀" if right_arm_fwd else "█", fg=CRIMSON_LIGHT)

    # Row 9: Black belt with gold buckle
    put_text(canvas, x0 + 1, y + 9, "███", fg=BLACK)
    put_text(canvas, x0 + 4, y + 9, "██", fg=GOLD)
    put_text(canvas, x0 + 6, y + 9, "███", fg=BLACK)

    # Row 10-11: White trousers & black boots (no gap from belt at y+9)
    if phase == 0:
        # Left leg forward, right leg back
        put_text(canvas, x0 + 2, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 6, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 1, y + 11, "▄██", fg=BLACK)
        put_text(canvas, x0 + 6, y + 11, "██▄", fg=BLACK)
    elif phase == 2:
        # Right leg forward, left leg back
        put_text(canvas, x0 + 2, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 6, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 2, y + 11, "██▄", fg=BLACK)
        put_text(canvas, x0 + 5, y + 11, "▄██", fg=BLACK)
    elif phase == 1:
        # Left leg lifted, right boot planted on ground (y0+11)
        put_text(canvas, x0 + 2, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 6, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 1, y + 11, "▄██", fg=BLACK)
        put_text(canvas, x0 + 6, y + 11, "██", fg=WHITE)
        put_text(canvas, x0 + 6, y0 + 11, "██▄", fg=BLACK)
    else:
        # Right leg lifted, left boot planted on ground (y0+11)
        put_text(canvas, x0 + 2, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 6, y + 10, "██", fg=WHITE)
        put_text(canvas, x0 + 2, y + 11, "██", fg=WHITE)
        put_text(canvas, x0 + 6, y + 11, "██▄", fg=BLACK)
        put_text(canvas, x0 + 1, y0 + 11, "▄██", fg=BLACK)


def render_frame(frame: int) -> str:
    """Render a single 60x18 ANSI-colored frame as a newline-joined string."""
    canvas = make_canvas(WIDTH, HEIGHT)
    draw_background(canvas, frame)

    # 5 soldiers spaced 13 columns apart, wrapping across a 65-column parade loop
    period = 65
    spacing = 13
    plume_colors = [CRIMSON_LIGHT, PINE_LIGHT, GOLD, CRIMSON_LIGHT, PINE_LIGHT]

    for idx in range(5):
        x = ((idx * spacing + frame) % period) - 10
        draw_nutcracker(canvas, x, 3, frame, plume_colors[idx % len(plume_colors)])

    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        last_fg: int | None = None
        last_bg: int | None = None
        for cell in row:
            if cell.fg != last_fg or cell.bg != last_bg:
                codes: list[str] = []
                if cell.fg is not None:
                    codes.append(f"38;5;{cell.fg}")
                if cell.bg is not None:
                    codes.append(f"48;5;{cell.bg}")
                parts.append(f"\x1b[{';'.join(codes)}m")
                last_fg = cell.fg
                last_bg = cell.bg
            parts.append(cell.ch)
        parts.append("\x1b[0m")
        lines.append("".join(parts))

    return "\n".join(lines)


def run_animation(max_frames: int | None = None) -> None:
    """Run the continuous terminal animation until Ctrl+C."""
    stop = False

    def _handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _handle_sigterm)

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    frame = 0
    try:
        while not stop:
            if max_frames is not None and frame >= max_frames:
                break
            sys.stdout.write("\x1b[H")
            sys.stdout.write(render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(FRAME_DELAY)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the nutcracker parade program."""
    parser = argparse.ArgumentParser(
        description="A row of nutcracker soldiers marching past."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print a single colored frame and exit.",
    )
    parser.add_argument(
        "--frame",
        type=int,
        default=1,
        help="Frame index to display when using --once (default: 1).",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(render_frame(args.frame))
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
