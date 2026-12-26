"""Terminal animation of an owl in a Santa hat hooting under the northern lights."""

from __future__ import annotations

import argparse
import math
import re
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME_CURSOR = "\033[H"
CLEAR_SCREEN = "\033[2J"

# 256-color ANSI helpers
def fg(code: int) -> str:
    return f"\033[38;5;{code}m"


def fg_bold(code: int) -> str:
    return f"\033[1;38;5;{code}m"


C_AURORA_1 = fg(46)       # bright emerald green
C_AURORA_2 = fg(48)       # mint green
C_AURORA_3 = fg(51)       # bright cyan
C_AURORA_4 = fg(141)      # soft violet
C_AURORA_5 = fg(207)      # aurora magenta-pink
C_STAR_BRIGHT = fg_bold(230)
C_STAR_DIM = fg(244)
C_MOON = fg_bold(229)
C_SNOW = fg_bold(255)
C_SNOW_DIM = fg(252)
C_PINE = fg(28)
C_PINE_LIGHT = fg(34)
C_BRANCH = fg(94)
C_BRANCH_DARK = fg(58)
C_HAT_RED = fg_bold(196)
C_HAT_SHADE = fg(124)
C_HAT_WHITE = fg_bold(255)
C_OWL_OUTER = fg(130)     # warm tawny brown
C_OWL_INNER = fg(180)     # light tan feathers
C_OWL_CHEST = fg(223)     # cream chest
C_EYE = fg_bold(226)      # bright golden eyes
C_EYE_PUPIL = fg_bold(232)
C_BEAK = fg_bold(214)     # orange-gold beak
C_HOOT = fg_bold(159)     # icy cyan-white hoot text
C_NOTE = fg_bold(220)     # golden musical notes
C_GROUND = fg(254)


def strip_ansi(text: str) -> str:
    """Return text without ANSI escape sequences."""
    return ANSI_RE.sub("", text)


def _new_canvas(width: int, height: int) -> tuple[list[list[str]], list[list[str]]]:
    chars = [[" " for _ in range(width)] for _ in range(height)]
    colors = [["" for _ in range(width)] for _ in range(height)]
    return chars, colors


def _put(
    chars: list[list[str]],
    colors: list[list[str]],
    x: int,
    y: int,
    ch: str,
    color: str = "",
) -> None:
    if 0 <= y < len(chars) and 0 <= x < len(chars[0]):
        chars[y][x] = ch
        colors[y][x] = color


def _put_text(
    chars: list[list[str]],
    colors: list[list[str]],
    x: int,
    y: int,
    text: str,
    color: str = "",
    skip_spaces: bool = False,
) -> None:
    for idx, ch in enumerate(text):
        if skip_spaces and ch == " ":
            continue
        _put(chars, colors, x + idx, y, ch, color)


def _draw_sky_and_stars(
    chars: list[list[str]],
    colors: list[list[str]],
    frame_idx: int,
) -> None:
    stars = [
        (3, 1, "*"), (8, 3, "."), (14, 0, "+"), (19, 2, "."),
        (25, 1, "*"), (32, 0, "."), (39, 2, "+"), (46, 1, "*"),
        (56, 2, "."), (5, 5, "."), (12, 6, "*"), (22, 4, "."),
        (43, 5, "."), (54, 6, "*"), (1, 8, "."), (57, 8, "+"),
    ]
    for i, (sx, sy, sym) in enumerate(stars):
        phase = (frame_idx + i * 3) % 12
        if phase < 3:
            _put(chars, colors, sx, sy, sym, C_STAR_BRIGHT)
        elif phase < 9:
            _put(chars, colors, sx, sy, "." if sym == "*" else sym, C_STAR_DIM)

    # Crescent moon in top-right sky
    _put_text(chars, colors, 53, 1, ".-.", C_MOON)
    _put_text(chars, colors, 52, 2, "( (", C_MOON)
    _put_text(chars, colors, 53, 3, "`-'", C_MOON)


def _draw_aurora(
    chars: list[list[str]],
    colors: list[list[str]],
    frame_idx: int,
) -> None:
    width = len(chars[0])
    t = frame_idx * 0.28
    palette = [C_AURORA_1, C_AURORA_2, C_AURORA_3, C_AURORA_4, C_AURORA_5]

    for x in range(width):
        # Leave space around the moon on the far right
        if x >= 49:
            continue
        wave1 = 2.2 + 1.6 * math.sin(x * 0.16 + t) + 0.6 * math.cos(x * 0.08 - t * 0.7)
        wave2 = 3.5 + 1.4 * math.sin(x * 0.12 - t * 0.8 + 1.5)

        for y in range(0, 7):
            d1 = abs(y - wave1)
            d2 = abs(y - wave2)
            d = min(d1, d2)
            if d < 0.55:
                ch = "▓"
            elif d < 1.05:
                ch = "▒"
            elif d < 1.55:
                ch = "░"
            else:
                continue

            band = int((x * 0.18 + y * 0.7 + frame_idx * 0.25)) % len(palette)
            _put(chars, colors, x, y, ch, palette[band])


def _draw_trees_and_ground(
    chars: list[list[str]],
    colors: list[list[str]],
) -> None:
    # Distant pine silhouettes on the left and right
    left_trees = [
        (2, 13, "/\\"),
        (1, 14, "/│\\"),
        (0, 15, "/─┴─\\"),
        (7, 14, "/\\"),
        (6, 15, "/│\\"),
    ]
    for x, y, txt in left_trees:
        _put_text(chars, colors, x, y, txt, C_PINE)

    right_trees = [
        (51, 13, "/\\"),
        (50, 14, "/│\\"),
        (49, 15, "/─┴─\\"),
        (56, 14, "/\\"),
        (55, 15, "/│\\"),
    ]
    for x, y, txt in right_trees:
        _put_text(chars, colors, x, y, txt, C_PINE_LIGHT)

    # Snowy hills along the bottom two rows
    _put_text(chars, colors, 0, 16, "  _.._       .---.                    .---.       _.._    ", C_SNOW_DIM, skip_spaces=True)
    _put_text(chars, colors, 0, 17, "▁▂▃▄▅▄▃▂▁▂▃▄▅▆▅▄▃▂▁▂▃▄▅▆▆▅▄▃▂▁▂▃▄▅▆▅▄▃▂▁▂▃▄▅▄▃▂▁▂▃▄▅▆▅▄▃▂▁▂▃", C_GROUND)

    # Sturdy branch from left-center across to the owl's perch
    _put_text(chars, colors, 10, 14, "══════╦═══════════════════╦══════", C_BRANCH)
    _put_text(chars, colors, 12, 13, "▄▄▄", C_SNOW)
    _put_text(chars, colors, 36, 13, "▄▄▄▄", C_SNOW)
    _put_text(chars, colors, 16, 15, "\\", C_BRANCH_DARK)
    _put_text(chars, colors, 36, 15, "/", C_BRANCH_DARK)


def _draw_owl_in_santa_hat(
    chars: list[list[str]],
    colors: list[list[str]],
    frame_idx: int,
) -> None:
    # Owl centered around x=26..34, y=5..14
    ox = 23
    oy = 5

    cycle = frame_idx % 24
    is_hooting = 8 <= cycle <= 17
    is_blinking = cycle in (3, 4)

    # Santa hat (rows oy..oy+2), centered around ox+6
    _put_text(chars, colors, ox + 5, oy + 0, "▄██▄", C_HAT_RED)
    _put_text(chars, colors, ox + 9, oy + 0, "(*)", C_HAT_WHITE)
    _put_text(chars, colors, ox + 3, oy + 1, "▄█████▄", C_HAT_RED)
    _put_text(chars, colors, ox + 1, oy + 2, "(=========)", C_HAT_WHITE)

    # Owl head & eyes (oy+3 .. oy+5)
    _put_text(chars, colors, ox + 1, oy + 3, "/", C_OWL_OUTER)
    _put_text(chars, colors, ox + 2, oy + 3, "  .---.  ", C_OWL_INNER)
    _put_text(chars, colors, ox + 11, oy + 3, "\\", C_OWL_OUTER)

    if is_blinking:
        eye_l, eye_r = "(-)", "(-)"
        eye_color = C_OWL_CHEST
    elif is_hooting:
        eye_l, eye_r = "(O)", "(O)"
        eye_color = C_EYE
    else:
        eye_l, eye_r = "(o)", "(o)"
        eye_color = C_EYE

    _put_text(chars, colors, ox + 1, oy + 4, "|", C_OWL_OUTER)
    _put_text(chars, colors, ox + 2, oy + 4, " ", C_OWL_INNER)
    _put_text(chars, colors, ox + 3, oy + 4, eye_l, eye_color)
    _put_text(chars, colors, ox + 6, oy + 4, " ", C_OWL_INNER)
    _put_text(chars, colors, ox + 7, oy + 4, eye_r, eye_color)
    _put_text(chars, colors, ox + 10, oy + 4, " ", C_OWL_INNER)
    _put_text(chars, colors, ox + 11, oy + 4, "|", C_OWL_OUTER)

    # Beak: open 'O' when hooting, closed 'v' otherwise
    beak = "O" if (is_hooting and cycle % 2 == 0) else "v"
    _put_text(chars, colors, ox + 2, oy + 5, "\\", C_OWL_OUTER)
    _put_text(chars, colors, ox + 3, oy + 5, "   ", C_OWL_INNER)
    _put(chars, colors, ox + 6, oy + 5, beak, C_BEAK)
    _put_text(chars, colors, ox + 7, oy + 5, "   ", C_OWL_INNER)
    _put_text(chars, colors, ox + 10, oy + 5, "/", C_OWL_OUTER)

    # Plump feathered body & wings (oy+6 .. oy+8)
    _put_text(chars, colors, ox + 1, oy + 6, "/|", C_OWL_OUTER)
    _put_text(chars, colors, ox + 3, oy + 6, " ^ ^ ^ ", C_OWL_CHEST)
    _put_text(chars, colors, ox + 10, oy + 6, "|\\", C_OWL_OUTER)

    _put_text(chars, colors, ox + 1, oy + 7, "/", C_OWL_OUTER)
    _put_text(chars, colors, ox + 2, oy + 7, "  ^ v ^  ", C_OWL_CHEST)
    _put_text(chars, colors, ox + 11, oy + 7, "\\", C_OWL_OUTER)

    _put_text(chars, colors, ox + 2, oy + 8, "\\", C_OWL_OUTER)
    _put_text(chars, colors, ox + 3, oy + 8, "  ^ ^  ", C_OWL_CHEST)
    _put_text(chars, colors, ox + 10, oy + 8, "/", C_OWL_OUTER)

    # Talons gripping the branch at oy+9 (y=14)
    _put_text(chars, colors, ox + 4, oy + 9, "╨", C_BEAK)
    _put_text(chars, colors, ox + 8, oy + 9, "╨", C_BEAK)

    # Hoot bubble and rising musical notes
    if is_hooting:
        bob = (cycle - 8) // 3
        msg = "Hoo-hoo!" if cycle % 4 < 2 else "Hoo!"
        _put_text(chars, colors, ox + 13, oy + 4 - min(bob, 1), msg, C_HOOT)
        note_y = max(1, oy + 2 - bob)
        _put(chars, colors, ox + 14 + (cycle % 3), note_y, "♪", C_NOTE)
        if bob >= 1:
            _put(chars, colors, ox + 19, max(1, note_y - 1), "♫", C_NOTE)


def _draw_snow(
    chars: list[list[str]],
    colors: list[list[str]],
    frame_idx: int,
) -> None:
    width = len(chars[0])
    height = len(chars)
    flakes = [
        (4, 0, "*"), (11, 3, "."), (17, 1, "*"), (24, 2, "."),
        (37, 1, "*"), (44, 4, "."), (52, 5, "*"), (58, 2, "."),
        (9, 7, "."), (19, 9, "*"), (41, 8, "."), (48, 10, "*"),
    ]
    for i, (fx, fy, sym) in enumerate(flakes):
        y = (fy + frame_idx + (i % 3)) % (height - 2)
        x = (fx + int(math.sin((frame_idx + i) * 0.4) * 1.5)) % width
        if chars[y][x] == " ":
            _put(chars, colors, x, y, sym, C_SNOW if sym == "*" else C_SNOW_DIM)


def render_frame(
    frame_idx: int,
    width: int = WIDTH,
    height: int = HEIGHT,
    use_color: bool = True,
) -> list[str]:
    """Render a single 60x18 frame as a list of lines."""
    chars, colors = _new_canvas(width, height)

    _draw_sky_and_stars(chars, colors, frame_idx)
    _draw_aurora(chars, colors, frame_idx)
    _draw_trees_and_ground(chars, colors)
    _draw_owl_in_santa_hat(chars, colors, frame_idx)
    _draw_snow(chars, colors, frame_idx)

    lines: list[str] = []
    for y in range(height):
        if not use_color:
            lines.append("".join(chars[y]))
            continue
        row_parts: list[str] = []
        active_color = ""
        for x in range(width):
            col = colors[y][x]
            if col != active_color:
                if active_color:
                    row_parts.append(RESET)
                if col:
                    row_parts.append(col)
                active_color = col
            row_parts.append(chars[y][x])
        if active_color:
            row_parts.append(RESET)
        lines.append("".join(row_parts))
    return lines


def run_animation(frames: int | None = None, fps: float = 10.0) -> int:
    """Run the terminal animation until interrupted or frame limit reached."""
    delay = 1.0 / max(fps, 1.0)
    frame_idx = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while frames is None or frame_idx < frames:
            lines = render_frame(frame_idx)
            sys.stdout.write(HOME_CURSOR + "\n".join(lines))
            sys.stdout.flush()
            frame_idx += 1
            if frames is None or frame_idx < frames:
                time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="An owl in a Santa hat hooting under the northern lights."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=None,
        help="Optional number of animation frames to render before exiting.",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=10.0,
        help="Animation speed in frames per second (default: 10).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        # Frame 12 shows the owl mid-hoot with vivid aurora and musical notes
        lines = render_frame(12, use_color=True)
        sys.stdout.write("\n".join(lines) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation(frames=args.frames, fps=args.fps)


if __name__ == "__main__":
    raise SystemExit(main())
