"""A raccoon tangled in a string of lights — 60x18 terminal animation."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
FRAME_DELAY = 0.14

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# Standard ANSI 16-color + bold/dim codes for broad terminal compatibility.
C_BORDER = "\x1b[36m"        # Cyan border
C_STAR_DIM = "\x1b[90m"      # Dark gray
C_STAR_BRIGHT = "\x1b[93m"   # Bright yellow
C_SNOW = "\x1b[97m"          # Bright white
C_TREE = "\x1b[32m"          # Green
C_TREE_BRIGHT = "\x1b[92m"   # Bright green
C_TRUNK = "\x1b[33m"         # Yellow/brown
C_BOX = "\x1b[33m"           # Cardboard brown/yellow
C_WIRE = "\x1b[32m"          # Dark green wire
C_RACCOON_LIGHT = "\x1b[37m" # Light gray fur
C_RACCOON_WHITE = "\x1b[97m" # White muzzle/ear trim
C_RACCOON_DARK = "\x1b[90m"  # Dark gray/charcoal mask & stripes
C_EYE = "\x1b[97;1m"         # Bright white bold eyes
C_EYE_WIDE = "\x1b[93;1m"    # Bright yellow surprised eyes
C_NOSE = "\x1b[95m"          # Cute pink/magenta nose
C_TEXT = "\x1b[97m"          # White text
C_SUBTITLE = "\x1b[96m"      # Bright cyan subtitle
C_SPEECH = "\x1b[93m"        # Yellow speech text

BULB_COLORS_BRIGHT = [
    "\x1b[91;1m",  # Bright Red
    "\x1b[93;1m",  # Bright Yellow
    "\x1b[92;1m",  # Bright Green
    "\x1b[96;1m",  # Bright Cyan
    "\x1b[95;1m",  # Bright Magenta
]

BULB_COLORS_DIM = [
    "\x1b[31m",    # Dim Red
    "\x1b[33m",    # Dim Yellow
    "\x1b[32m",    # Dim Green
    "\x1b[36m",    # Dim Cyan
    "\x1b[35m",    # Dim Magenta
]


@dataclass(frozen=True)
class Bulb:
    """A single light bulb on the string."""

    x: int
    y: int
    color_idx: int


# Stars: (x, y, phase_offset)
STARS = [
    (4, 1, 0),
    (12, 2, 2),
    (19, 1, 4),
    (25, 2, 1),
    (31, 1, 3),
    (48, 1, 5),
    (55, 2, 2),
    (53, 4, 1),
    (22, 4, 3),
]

# Snowflakes: (base_x, base_y, speed_div)
SNOWFLAKES = [
    (16, 1, 2),
    (24, 3, 3),
    (28, 1, 2),
    (46, 2, 2),
    (54, 3, 3),
    (57, 1, 2),
]

# Bulbs along the tree and tangled light string.
BULBS = [
    Bulb(7, 5, 0),    # On tree
    Bulb(9, 7, 1),    # On tree
    Bulb(4, 8, 2),    # On tree
    Bulb(20, 10, 3),  # Mid-air loop 1
    Bulb(24, 12, 4),  # Mid-air loop 2
    Bulb(27, 9, 0),   # Rising toward raccoon
    Bulb(37, 3, 1),   # Draped between raccoon ears!
    Bulb(32, 9, 2),   # Across raccoon chest
    Bulb(39, 9, 3),   # Across raccoon chest right
    Bulb(35, 11, 4),  # Across raccoon belly
    Bulb(44, 12, 0),  # Heading to tail
    Bulb(52, 8, 1),   # Wrapped around ringed tail!
    Bulb(56, 10, 2),  # Tail tip loop
]


class Canvas:
    """Fixed-size 2D character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[tuple[str, str]]] = [
            [(" ", "") for _ in range(width)] for _ in range(height)
        ]

    def set_cell(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Set a single cell if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.grid[y][x] = (ch[0], color)

    def draw_text(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        for idx, ch in enumerate(text):
            self.set_cell(x + idx, y, ch, color)

    def render(self, use_color: bool = True) -> str:
        """Render the canvas to a string with at most `height` lines."""
        lines: list[str] = []
        for row in self.grid:
            if not use_color:
                lines.append("".join(ch for ch, _ in row))
                continue

            parts: list[str] = []
            active_color = ""
            for ch, color in row:
                if color != active_color:
                    if active_color:
                        parts.append(RESET)
                    if color:
                        parts.append(color)
                    active_color = color
                parts.append(ch)
            if active_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _draw_border(canvas: Canvas) -> None:
    top = "╭" + "─" * (WIDTH - 2) + "╮"
    bottom = "╰" + "─" * (WIDTH - 2) + "╯"
    canvas.draw_text(0, 0, top, C_BORDER)
    canvas.draw_text(0, HEIGHT - 1, bottom, C_BORDER)
    for y in range(1, HEIGHT - 1):
        canvas.set_cell(0, y, "│", C_BORDER)
        canvas.set_cell(WIDTH - 1, y, "│", C_BORDER)


def _draw_sky_and_snow(canvas: Canvas, frame: int) -> None:
    # Twinkling stars
    for sx, sy, phase in STARS:
        cycle = (frame + phase) % 8
        if cycle < 2:
            canvas.set_cell(sx, sy, "✦", C_STAR_BRIGHT)
        elif cycle < 5:
            canvas.set_cell(sx, sy, "*", C_STAR_DIM)
        else:
            canvas.set_cell(sx, sy, "·", C_STAR_DIM)

    # Gently falling snow in sky area (rows 1..13)
    for bx, by, speed_div in SNOWFLAKES:
        sy = 1 + ((by + frame // speed_div) % 12)
        sx = bx + ((frame // 4 + by) % 3 - 1)
        if 1 <= sx < WIDTH - 1 and 1 <= sy <= 13:
            if canvas.grid[sy][sx][0] == " ":
                canvas.set_cell(sx, sy, "❄" if (bx + frame) % 7 == 0 else "·", C_SNOW)

    # Snowy ground at row 14
    snow_line = "▄" * (WIDTH - 2)
    canvas.draw_text(1, 14, snow_line, C_SNOW)


def _draw_tree_and_box(canvas: Canvas) -> None:
    # Snowy pine tree on the left (symmetric)
    canvas.draw_text(7, 3, "★", C_STAR_BRIGHT)
    canvas.draw_text(6, 4, "/ \\", C_TREE_BRIGHT)
    canvas.draw_text(5, 5, "/   \\", C_TREE)
    canvas.draw_text(4, 6, "/ ~   \\", C_TREE_BRIGHT)
    canvas.draw_text(3, 7, "/   ~   \\", C_TREE)
    canvas.draw_text(2, 8, "/  ~   ~  \\", C_TREE_BRIGHT)
    canvas.draw_text(1, 9, "/___________\\", C_TREE)
    canvas.draw_text(6, 10, "||", C_TRUNK)
    canvas.draw_text(6, 11, "||", C_TRUNK)

    # Overturned "LIGHTS" box at bottom-left
    canvas.draw_text(9, 11, "╭──────╮", C_BOX)
    canvas.draw_text(9, 12, "│LIGHTS│", C_BOX)
    canvas.draw_text(9, 13, "╰──────╯", C_BOX)


def _draw_raccoon(canvas: Canvas, frame: int) -> None:
    # Subtle breathing/wiggling bob every few frames
    wiggle = 1 if (frame % 12) in (5, 6) else 0
    ox = 31 + wiggle
    oy = 3

    # Ears (rows 3-4)
    canvas.draw_text(ox + 2, oy + 0, "/\\", C_RACCOON_DARK)
    canvas.draw_text(ox + 9, oy + 0, "/\\", C_RACCOON_DARK)
    canvas.draw_text(ox + 1, oy + 1, "/░ \\___/ ░\\", C_RACCOON_LIGHT)

    # Bandit mask top (row 5)
    canvas.draw_text(ox + 0, oy + 2, "(", C_RACCOON_LIGHT)
    canvas.draw_text(ox + 1, oy + 2, "▓▓▓▓", C_RACCOON_DARK)
    canvas.draw_text(ox + 5, oy + 2, "   ", C_RACCOON_WHITE)
    canvas.draw_text(ox + 8, oy + 2, "▓▓▓▓", C_RACCOON_DARK)
    canvas.draw_text(ox + 12, oy + 2, ")", C_RACCOON_LIGHT)

    # Eyes + centered nose (row 6)
    is_flash = (frame % 12) == 1
    is_blink = (frame % 16) == 9
    if is_blink:
        eye_ch = "─"
        eye_col = C_RACCOON_WHITE
    elif is_flash:
        eye_ch = "O"
        eye_col = C_EYE_WIDE
    else:
        eye_ch = "◉"
        eye_col = C_EYE

    canvas.draw_text(ox + 0, oy + 3, "(", C_RACCOON_LIGHT)
    canvas.draw_text(ox + 1, oy + 3, "▓", C_RACCOON_DARK)
    canvas.set_cell(ox + 2, oy + 3, " ", C_RACCOON_DARK)
    canvas.set_cell(ox + 3, oy + 3, eye_ch, eye_col)
    canvas.set_cell(ox + 4, oy + 3, " ", C_RACCOON_DARK)
    canvas.draw_text(ox + 5, oy + 3, "▓", C_RACCOON_DARK)
    canvas.set_cell(ox + 6, oy + 3, "▾", C_NOSE)
    canvas.draw_text(ox + 7, oy + 3, "▓", C_RACCOON_DARK)
    canvas.set_cell(ox + 8, oy + 3, " ", C_RACCOON_DARK)
    canvas.set_cell(ox + 9, oy + 3, eye_ch, eye_col)
    canvas.set_cell(ox + 10, oy + 3, " ", C_RACCOON_DARK)
    canvas.draw_text(ox + 11, oy + 3, "▓", C_RACCOON_DARK)
    canvas.draw_text(ox + 12, oy + 3, ")", C_RACCOON_LIGHT)

    # Cheeks, whiskers, and cute centered mouth (row 7)
    canvas.set_cell(ox - 1, oy + 4, "─", C_RACCOON_WHITE)
    canvas.draw_text(ox + 1, oy + 4, "╰──╰─ᴥ─╯──╯", C_RACCOON_LIGHT)
    canvas.set_cell(ox + 6, oy + 4, "ᴥ", C_RACCOON_WHITE)
    canvas.set_cell(ox + 13, oy + 4, "─", C_RACCOON_WHITE)

    # Plump torso & tugging paws (rows 8-13)
    paw_y_shift = -1 if (frame % 6) in (2, 3) else 0
    canvas.draw_text(ox + 2, oy + 5, "/░░░░░░░\\", C_RACCOON_LIGHT)
    canvas.draw_text(ox + 1, oy + 6, "│▒▒▒▒▒▒▒▒▒│", C_RACCOON_LIGHT)
    canvas.draw_text(ox + 1, oy + 7, "│░░░░░░░░░│", C_RACCOON_LIGHT)
    canvas.draw_text(ox + 2, oy + 8, "\\▒▒▒▒▒▒▒/", C_RACCOON_LIGHT)
    canvas.draw_text(ox + 3, oy + 9, "╰─┬─┬─╯", C_RACCOON_LIGHT)
    canvas.draw_text(ox + 5, oy + 10, "m m", C_RACCOON_DARK)

    # Little paws reaching out to tug the wire
    canvas.set_cell(ox + 0, oy + 6 + paw_y_shift, "m", C_RACCOON_DARK)
    canvas.set_cell(ox + 12, oy + 6, "m", C_RACCOON_DARK)

    # Ringed tail curving up on the right (cleanly separated from torso)
    tx = ox + 13
    ty = oy + 5
    tail_bob = 1 if (frame % 8) >= 4 else 0
    canvas.draw_text(tx + 5, ty + 0 - tail_bob, "╭─╮", C_RACCOON_DARK)
    canvas.draw_text(tx + 4, ty + 1 - tail_bob, "╭╯▓│", C_RACCOON_DARK)
    canvas.draw_text(tx + 3, ty + 2, "╭╯░▒│", C_RACCOON_LIGHT)
    canvas.draw_text(tx + 2, ty + 3, "╭╯▓▓│", C_RACCOON_DARK)
    canvas.draw_text(tx + 1, ty + 4, "╭╯░░│", C_RACCOON_LIGHT)
    canvas.draw_text(tx + 0, ty + 5, "╰───╯", C_RACCOON_DARK)


def _draw_light_string(canvas: Canvas, frame: int) -> None:
    # Green wire segments draping from LIGHTS box -> mid-air -> raccoon -> tail
    # Carefully routed so it wraps around ears, chest, belly, and tail without hiding the face.
    wire_segments = [
        # Out of box (17, 12) -> mid-air loop -> up to raccoon
        (17, 12, "──╮"),
        (19, 11, "╭─╯"),
        (19, 10, "│"),
        (20, 9, "╭──╮"),
        (23, 10, "│"),
        (23, 11, "│"),
        (23, 12, "╰──╮"),
        (26, 11, "╭─╯"),
        (26, 10, "│"),
        (26, 9, "╭─╮"),
        (28, 8, "╭╯"),
        # Draped over raccoon's ears (row 3-4, between the ears!)
        (35, 3, "╭───╮"),
        # Wrapped across raccoon's chest & belly (rows 9-11)
        (30, 9, "──╮"),
        (32, 9, "╭──────╮"),
        (39, 10, "╰─╮"),
        (33, 11, "──┴────╮"),
        (40, 12, "╰────╮"),
        # Wrapped around ringed tail
        (45, 12, "───╮"),
        (48, 11, "╭─╯"),
        (49, 10, "│"),
        (50, 9, "╭─╮"),
        (52, 8, "●─╮"),
        (55, 9, "╰╮"),
        (56, 10, "o"),
        (57, 11, "╰"),
    ]
    for wx, wy, wtext in wire_segments:
        canvas.draw_text(wx, wy, wtext, C_WIRE)

    # Animated bulbs
    is_all_flash = (frame % 12) == 1
    for idx, bulb in enumerate(BULBS):
        color_idx = bulb.color_idx % len(BULB_COLORS_BRIGHT)
        if is_all_flash:
            lit = True
            ch = "✦" if (idx + frame) % 2 == 0 else "●"
        else:
            lit = ((idx + frame // 2) % 3) != 0
            ch = "●" if lit else "o"

        color = BULB_COLORS_BRIGHT[color_idx] if lit else BULB_COLORS_DIM[color_idx]
        canvas.set_cell(bulb.x, bulb.y, ch, color)


def _draw_footer(canvas: Canvas, frame: int) -> None:
    captions = [
        '"uh oh... *bzzt!*"',
        '"almost got it..."',
        '"why is it blinking?!"',
        '"send help (and snacks)"',
    ]
    caption = captions[(frame // 10) % len(captions)]
    canvas.draw_text(3, 15, caption, C_SPEECH)
    canvas.draw_text(31, 15, "Tangled in Holiday Lights!", C_TEXT)
    canvas.draw_text(3, 16, "Press Ctrl+C to quit", C_SUBTITLE)
    canvas.draw_text(38, 16, "✦  *  ❄  *  ✦", C_STAR_BRIGHT)


def build_frame(frame: int = 0) -> Canvas:
    """Build a single 60x18 animation frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_border(canvas)
    _draw_sky_and_snow(canvas, frame)
    _draw_tree_and_box(canvas)
    _draw_raccoon(canvas, frame)
    _draw_light_string(canvas, frame)
    _draw_footer(canvas, frame)
    return canvas


def render_once(frame: int = 0, use_color: bool = True) -> str:
    """Render one finished frame as a string."""
    return build_frame(frame).render(use_color=use_color)


def run_animation(max_frames: int | None = None) -> int:
    """Run the terminal animation until interrupted or max_frames reached."""
    running = True

    def _handle_signal(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_sigint = signal.getsignal(signal.SIGINT)
    prev_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()

    frame = 0
    try:
        while running:
            if max_frames is not None and frame >= max_frames:
                break
            output = render_once(frame=frame, use_color=True)
            sys.stdout.write(HOME + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(FRAME_DELAY)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_sigint)
        signal.signal(signal.SIGTERM, prev_sigterm)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="A raccoon tangled in a string of lights (60x18 terminal animation)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(render_once(frame=0, use_color=True) + "\n")
        sys.stdout.flush()
        return 0

    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
