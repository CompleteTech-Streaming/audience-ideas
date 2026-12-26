"""Frozen Harbour — a terminal animation of boats covered in festive lights."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
CLEAR_HOME = "\x1b[H\x1b[2J"
HOME = "\x1b[H"

# ANSI 256-color foreground helpers for crisp, vibrant night-harbour colours
FG_SKY_STAR = "\x1b[38;5;229m"
FG_MOON = "\x1b[38;5;223m"
FG_SNOW = "\x1b[38;5;255m"
FG_SNOW_DIM = "\x1b[38;5;250m"
FG_ICE_LIGHT = "\x1b[38;5;159m"
FG_ICE_MID = "\x1b[38;5;117m"
FG_ICE_DARK = "\x1b[38;5;68m"
FG_WATER = "\x1b[38;5;24m"
FG_WOOD_DARK = "\x1b[38;5;94m"
FG_WOOD_MID = "\x1b[38;5;130m"
FG_HULL_NAVY = "\x1b[38;5;33m"
FG_HULL_RED = "\x1b[38;5;167m"
FG_HULL_TEAL = "\x1b[38;5;37m"
FG_MAST = "\x1b[38;5;180m"
FG_ROOF_SNOW = "\x1b[38;5;195m"
FG_COTTAGE = "\x1b[38;5;244m"
FG_WARM_WINDOW = "\x1b[38;5;220m"
FG_LIGHTHOUSE_RED = "\x1b[38;5;196m"
FG_LIGHTHOUSE_WHITE = "\x1b[38;5;255m"
FG_BEAM = "\x1b[38;5;228m"
FG_SMOKE = "\x1b[38;5;245m"
FG_TITLE = "\x1b[38;5;159m"

FESTIVE_LIGHTS = (
    "\x1b[38;5;196m",  # bright red
    "\x1b[38;5;220m",  # warm gold
    "\x1b[38;5;46m",   # emerald green
    "\x1b[38;5;51m",   # ice cyan
    "\x1b[38;5;213m",  # festive pink
)

DIM_REFLECTIONS = (
    "\x1b[38;5;124m",  # dim red
    "\x1b[38;5;178m",  # dim gold
    "\x1b[38;5;28m",   # dim green
    "\x1b[38;5;30m",   # dim cyan
    "\x1b[38;5;133m",  # dim pink
)

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class Canvas:
    """Fixed-size 60x18 character and ANSI-colour buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[tuple[str, str]]] = [
            [(" ", "") for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if inside bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.grid[y][x] = (ch, color)

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        """Draw a string horizontally starting at (x, y), clipping to bounds."""
        for i, ch in enumerate(s):
            if ch != " ":
                self.put(x + i, y, ch, color)

    def fill_text(self, x: int, y: int, s: str, color: str = "") -> None:
        """Draw a string horizontally including spaces (overwriting background)."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Serialize the canvas into ANSI-coloured lines."""
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            current_color = ""
            for ch, color in row:
                if color != current_color:
                    if current_color:
                        parts.append(RESET)
                    if color:
                        parts.append(color)
                    current_color = color
                parts.append(ch)
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


# Deterministic star positions: (x, y, phase_offset)
STARS = [
    (4, 0, 0), (12, 1, 2), (19, 0, 1), (26, 2, 3), (33, 0, 0),
    (41, 1, 2), (48, 0, 1), (56, 2, 3), (8, 2, 1), (22, 1, 3),
    (37, 2, 0), (45, 2, 2), (57, 0, 1),
]

# Deterministic snowflake seeds: (start_x, start_y, speed_div, glyph)
SNOWFLAKES = [
    (2, 1, 1, "*"), (7, 4, 2, "·"), (14, 0, 1, "·"), (20, 3, 2, "*"),
    (25, 1, 1, "·"), (30, 5, 2, "*"), (35, 2, 1, "·"), (42, 0, 2, "*"),
    (47, 4, 1, "·"), (56, 2, 2, "*"), (58, 4, 1, "·"), (11, 6, 2, "·"),
    (28, 7, 1, "*"), (39, 6, 2, "·"), (49, 5, 1, "·"), (16, 8, 2, "*"),
]


def draw_sky(canvas: Canvas, frame: int) -> None:
    """Draw twinkling stars and crescent moon."""
    for x, y, phase in STARS:
        tick = (frame + phase) % 6
        if tick == 0:
            canvas.put(x, y, "✦", FG_SKY_STAR)
        elif tick in (1, 2, 4):
            canvas.put(x, y, "·", FG_SNOW_DIM)
        else:
            canvas.put(x, y, "+", FG_SKY_STAR)

    # Crescent moon in upper right
    canvas.put(52, 1, "☾", FG_MOON)


def draw_lighthouse_and_quay(canvas: Canvas, frame: int) -> None:
    """Draw snow-dusted lighthouse on the left headland and distant cottages on the right."""
    # Left headland & lighthouse
    canvas.put(3, 2, "▲", FG_ROOF_SNOW)
    lantern_color = FG_BEAM if frame % 2 == 0 else FG_WARM_WINDOW
    canvas.put(3, 3, "◉", lantern_color)

    # Rotating lighthouse beam
    beam_phase = frame % 4
    if beam_phase == 0:
        canvas.text(4, 3, "─═··", FG_BEAM)
    elif beam_phase == 1:
        canvas.text(4, 2, "╱", FG_BEAM)
        canvas.text(5, 2, "·", FG_BEAM)
    elif beam_phase == 2:
        canvas.text(0, 3, "··─", FG_BEAM)
    else:
        canvas.text(4, 3, "╲", FG_BEAM)
        canvas.text(5, 4, "·", FG_BEAM)

    canvas.fill_text(2, 4, "░█░", FG_LIGHTHOUSE_RED)
    canvas.fill_text(2, 5, "░█░", FG_LIGHTHOUSE_WHITE)
    canvas.fill_text(2, 6, "░█░", FG_LIGHTHOUSE_RED)
    canvas.fill_text(0, 7, "▄█████▄", FG_COTTAGE)
    canvas.fill_text(0, 7, "▀", FG_ROOF_SNOW)
    canvas.put(6, 7, "▀", FG_ROOF_SNOW)

    # Distant harbour cottages on the right (cols 45-59, rows 4-7)
    # Smoke curling from chimneys
    smoke_y_shift = frame % 2
    canvas.put(47, 3 - smoke_y_shift, "∘", FG_SMOKE)
    canvas.put(55, 2 + smoke_y_shift, "~", FG_SMOKE)

    canvas.text(46, 4, "▄▄▄▄▄", FG_ROOF_SNOW)
    canvas.text(53, 4, "▄▄▄▄▄▄", FG_ROOF_SNOW)
    canvas.fill_text(46, 5, "█▪█▪█", FG_COTTAGE)
    canvas.put(47, 5, "▪", FG_WARM_WINDOW)
    canvas.put(49, 5, "▪", FG_WARM_WINDOW)

    canvas.fill_text(53, 5, "█▪██▪█", FG_COTTAGE)
    canvas.put(54, 5, "▪", FG_WARM_WINDOW)
    canvas.put(57, 5, "▪", FG_WARM_WINDOW)

    # Snow-topped stone quay wall
    canvas.fill_text(44, 6, "════════════════", FG_ICE_MID)
    canvas.fill_text(44, 7, "▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓", FG_COTTAGE)
    # Pier bollards with festive quay lights
    for idx, bx in enumerate((45, 50, 55, 59)):
        canvas.put(bx, 6, "┬", FG_WOOD_DARK)
        c = FESTIVE_LIGHTS[(idx + frame) % len(FESTIVE_LIGHTS)]
        canvas.put(bx, 5 if idx % 2 == 0 else 6, "*", c)


def draw_frozen_harbour(canvas: Canvas, frame: int) -> None:
    """Draw ice shelves, frozen harbour surface, and dark icy water channels."""
    # Distant frozen shoreline horizon at row 8
    for x in range(7, 44):
        canvas.put(x, 8, "▁" if x % 2 == 0 else "_", FG_ICE_DARK)

    # Ice & water bands from row 9 to 16
    for y in range(9, 17):
        for x in range(WIDTH):
            if y == 9:
                ch = "░" if (x + y) % 4 == 0 else "·"
                canvas.put(x, y, ch, FG_ICE_DARK)
            elif y in (10, 11, 12):
                if (x * 3 + y) % 11 == 0:
                    canvas.put(x, y, "~", FG_WATER)
                elif (x + y) % 6 == 0:
                    canvas.put(x, y, "─", FG_ICE_MID)
                else:
                    canvas.put(x, y, "·", FG_ICE_DARK)
            elif y in (13, 14):
                if (x + y * 2) % 9 == 0:
                    canvas.put(x, y, "╱" if x % 2 == 0 else "╲", FG_ICE_LIGHT)
                elif (x + y) % 5 == 0:
                    canvas.put(x, y, "─", FG_ICE_MID)
                else:
                    canvas.put(x, y, "░", FG_ICE_DARK)
            elif y == 15:
                if (x + frame) % 13 == 0:
                    canvas.put(x, y, "~", FG_WATER)
                elif x % 5 == 0:
                    canvas.put(x, y, "═", FG_ICE_MID)
                else:
                    canvas.put(x, y, "·", FG_ICE_LIGHT)
            else:  # row 16 organic foreground snowdrift
                drift = ("▁", "▂", "▃", "▂", "▁", " ", "▁", "▂")[x % 8]
                if drift != " ":
                    canvas.put(x, y, drift, FG_ROOF_SNOW)

    # Subtle water shimmer in open ice leads
    shimmer_x = (10 + frame * 2) % 38 + 10
    canvas.put(shimmer_x, 12, "~", FG_ICE_LIGHT)


def draw_boat_trawler(canvas: Canvas, frame: int) -> None:
    """Draw Boat 1 (left-center): festive trawler/sailboat covered in lights."""
    # Mast & rigging (x=15, rows 4-9)
    canvas.put(15, 4, "★", FG_WARM_WINDOW)
    for y in range(5, 10):
        canvas.put(15, y, "│", FG_MAST)

    # Diagonal stays & yardarm draped in twinkling lights
    light_coords = [
        (14, 5), (16, 5),
        (13, 6), (17, 6),
        (12, 7), (14, 7), (16, 7), (18, 7),
        (10, 8), (11, 8), (13, 8), (17, 8), (19, 8), (20, 8),
        (9, 9), (21, 9),
    ]
    # Rigging lines behind lights
    canvas.put(14, 5, "╱", FG_MAST)
    canvas.put(16, 5, "╲", FG_MAST)
    canvas.put(13, 6, "╱", FG_MAST)
    canvas.put(17, 6, "╲", FG_MAST)
    canvas.put(12, 7, "╱", FG_MAST)
    canvas.put(18, 7, "╲", FG_MAST)

    # Cabin
    canvas.fill_text(13, 9, "┌─▪─┐", FG_WOOD_MID)
    canvas.put(15, 9, "▪", FG_WARM_WINDOW)

    # Hull (rows 10-11)
    canvas.fill_text(9, 10, "╲█████████████╱", FG_HULL_RED)
    canvas.fill_text(10, 11, "▀███████████▀", FG_HULL_NAVY)

    # Twinkling lights along rigging and gunwale
    for i, (lx, ly) in enumerate(light_coords):
        c = FESTIVE_LIGHTS[(i + frame) % len(FESTIVE_LIGHTS)]
        glyph = "*" if (i + frame) % 3 == 0 else "•"
        canvas.put(lx, ly, glyph, c)

    # Hull string lights
    for i, lx in enumerate(range(10, 22, 2)):
        c = FESTIVE_LIGHTS[(i + frame + 2) % len(FESTIVE_LIGHTS)]
        canvas.put(lx, 10, "•", c)

    # Ice reflections beneath Boat 1
    for i, lx in enumerate(range(11, 21, 2)):
        c = DIM_REFLECTIONS[(i + frame) % len(DIM_REFLECTIONS)]
        canvas.put(lx, 12, ":" if (i + frame) % 2 == 0 else "·", c)


def draw_boat_schooner(canvas: Canvas, frame: int) -> None:
    """Draw Boat 2 (right-center): two-masted harbour schooner draped in lights."""
    # Two masts (x=31 and x=38) — sits cleanly left of the quay at x=44
    canvas.put(31, 5, "✦", FG_WARM_WINDOW)
    canvas.put(38, 4, "★", FG_WARM_WINDOW)
    for y in range(6, 11):
        canvas.put(31, y, "│", FG_MAST)
    for y in range(5, 11):
        canvas.put(38, y, "│", FG_MAST)

    # Swooping festoon between masts and bowsprit
    festoon = [
        (27, 9), (28, 8), (29, 7), (30, 6),
        (32, 6), (33, 7), (34, 7), (35, 7), (36, 6), (37, 5),
        (39, 6), (40, 7), (41, 8), (42, 9),
    ]
    # Cabin on deck
    canvas.fill_text(33, 9, "┌▪─▪┐", FG_WOOD_DARK)
    canvas.put(34, 9, "▪", FG_WARM_WINDOW)
    canvas.put(36, 9, "▪", FG_WARM_WINDOW)

    # Hull (rows 10-11)
    canvas.fill_text(26, 10, "─╲███████████████╱─", FG_HULL_TEAL)
    canvas.fill_text(28, 11, "▀█████████████▀", FG_HULL_NAVY)

    # Festoon lights
    for i, (lx, ly) in enumerate(festoon):
        c = FESTIVE_LIGHTS[(i + frame + 1) % len(FESTIVE_LIGHTS)]
        glyph = "o" if (i + frame) % 4 == 0 else "*"
        canvas.put(lx, ly, glyph, c)

    # Porthole & hull lights
    for i, lx in enumerate(range(29, 42, 2)):
        c = FESTIVE_LIGHTS[(i + frame) % len(FESTIVE_LIGHTS)]
        canvas.put(lx, 10, "•", c)

    # Shimmering reflections in the ice below Boat 2
    for i, lx in enumerate(range(29, 41, 2)):
        c = DIM_REFLECTIONS[(i + frame + 1) % len(DIM_REFLECTIONS)]
        canvas.put(lx, 12, ":" if (i + frame) % 2 == 0 else "·", c)
        if i % 2 == 0:
            canvas.put(lx, 13, "·", c)


def draw_dinghy(canvas: Canvas, frame: int) -> None:
    """Draw Boat 3 (foreground): small wooden dinghy with a warm bow lantern."""
    # Little mast/pole & lantern
    canvas.put(23, 12, "│", FG_MAST)
    lantern_c = FG_WARM_WINDOW if frame % 2 == 0 else FG_BEAM
    canvas.put(23, 11, "◈", lantern_c)

    # Hull (rows 13-14)
    canvas.fill_text(19, 13, "╲█████████╱", FG_WOOD_MID)
    canvas.fill_text(20, 14, "▀███████▀", FG_WOOD_DARK)

    # Tiny string of lights along the gunwale
    for i, lx in enumerate((21, 23, 25, 27)):
        c = FESTIVE_LIGHTS[(i + frame + 3) % len(FESTIVE_LIGHTS)]
        canvas.put(lx, 13, "•", c)

    # Reflection beneath dinghy
    for i, lx in enumerate((21, 23, 25, 27)):
        c = DIM_REFLECTIONS[(i + frame + 3) % len(DIM_REFLECTIONS)]
        canvas.put(lx, 15, "·", c)


def draw_snow(canvas: Canvas, frame: int) -> None:
    """Overlay gently falling snowflakes across the harbour."""
    for sx, sy, speed_div, glyph in SNOWFLAKES:
        y = (sy + frame // speed_div) % (HEIGHT - 2)
        x = (sx + (frame // (speed_div * 2)) % 3) % WIDTH
        # Avoid overwriting bright boat lights or lanterns
        existing_ch, _ = canvas.grid[y][x]
        if existing_ch in (" ", "·", "░", "~", "─"):
            canvas.put(x, y, glyph, FG_SNOW if glyph == "*" else FG_SNOW_DIM)


def draw_footer(canvas: Canvas, once: bool) -> None:
    """Draw a clean 1-row caption at row 17."""
    if once:
        msg = "  ❄  FROZEN HARBOUR  •  Boats Covered in Lights  ❄  "
    else:
        msg = "  ❄  FROZEN HARBOUR  •  Ctrl+C to sail home  ❄  "
    pad_left = max(0, (WIDTH - len(msg)) // 2)
    canvas.fill_text(0, HEIGHT - 1, " " * WIDTH, FG_TITLE)
    canvas.text(pad_left, HEIGHT - 1, msg, FG_TITLE)


def render_frame(frame: int, once: bool = False) -> str:
    """Render a complete 60x18 ANSI-coloured frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky(canvas, frame)
    draw_lighthouse_and_quay(canvas, frame)
    draw_frozen_harbour(canvas, frame)
    draw_boat_trawler(canvas, frame)
    draw_boat_schooner(canvas, frame)
    draw_dinghy(canvas, frame)
    draw_snow(canvas, frame)
    draw_footer(canvas, once=once)
    return canvas.render()


def run_animation(fps: float = 4.0) -> None:
    """Run the live terminal animation until Ctrl+C / SIGINT."""
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, handle_sigint)

    delay = 1.0 / fps
    sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    try:
        frame = 0
        while running:
            output = render_frame(frame, once=False)
            sys.stdout.write(HOME + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(
        description="A frozen harbour with boats covered in lights."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one coloured frame and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the frozen harbour program."""
    args = parse_args(argv)
    if args.once:
        print(render_frame(frame=0, once=True))
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
