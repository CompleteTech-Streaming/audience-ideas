#!/usr/bin/env python3
"""Six geese sitting on nests as eggs hatch — Day 6 of Christmas."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# Standard ANSI foreground colors (widely supported across terminals)
WHITE = "\x1b[97m"
SILVER = "\x1b[37m"
GOLD = "\x1b[33m"
YELLOW = "\x1b[93m"
ORANGE = "\x1b[1;33m"
RED = "\x1b[91m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
CYAN = "\x1b[96m"
BLUE_DIM = "\x1b[36m"
GRAY = "\x1b[90m"
BOLD_WHITE = "\x1b[1;97m"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

# Stage constants for egg hatching progression
STAGE_SITTING = 0
STAGE_WOBBLE = 1
STAGE_CRACK = 2
STAGE_HATCHING = 3
STAGE_HATCHED = 4

STAGE_NAMES = ("sitting", "wobble", "crack", "hatching", "hatched")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


class Canvas:
    """Fixed-size 60x18 character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" "] * width for _ in range(height)]
        self.colors = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def draw_text(
        self, x: int, y: int, text: str, color: str = "", transparent_space: bool = False
    ) -> None:
        """Draw a string starting at (x, y)."""
        for idx, ch in enumerate(text):
            if transparent_space and ch == " ":
                continue
            self.put(x + idx, y, ch, color)

    def render_lines(self) -> list[str]:
        """Render the buffer into ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                color = self.colors[y][x]
                ch = self.chars[y][x]
                if color != current_color:
                    if color:
                        parts.append(color)
                    else:
                        parts.append(RESET)
                    current_color = color
                parts.append(ch)
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines

    def render(self) -> str:
        """Render the full frame as a newline-joined string."""
        return "\n".join(self.render_lines())


@dataclass(frozen=True)
class NestState:
    """Visual state of a single goose and its nest."""

    stage: int
    blink: bool = False
    wobble_offset: int = 0
    chirp: bool = False
    wing_up: bool = False


# Deterministic snowflake positions in sky/margins/gaps (x, speed, phase)
SNOWFLAKES = (
    (1, 1, 0),
    (19, 1, 5),
    (20, 2, 2),
    (38, 1, 9),
    (39, 1, 3),
    (57, 2, 7),
    (58, 1, 1),
)


def compute_nest_state(tick: int, index: int) -> NestState:
    """Compute deterministic animation state for goose `index` at `tick`."""
    # Full cycle lasts 120 ticks (~14.4s at 0.12s/tick), then resets smoothly.
    cycle = tick % 120
    # Stagger each goose's hatching start so they pop one after another.
    start = 8 + index * 12
    elapsed = cycle - start

    if elapsed < 0:
        stage = STAGE_SITTING
    elif elapsed < 10:
        stage = STAGE_WOBBLE
    elif elapsed < 20:
        stage = STAGE_CRACK
    elif elapsed < 30:
        stage = STAGE_HATCHING
    else:
        stage = STAGE_HATCHED

    # Periodic eye blink unique to each goose
    blink = ((tick + index * 7) % 29) in (0, 1)

    # Wobble left/right during wobble and hatching stages
    wobble_offset = 0
    if stage in (STAGE_WOBBLE, STAGE_HATCHING):
        wobble_offset = (-1, 0, 1, 0)[(tick + index) % 4]

    chirp = stage == STAGE_HATCHED and ((tick + index * 3) % 8 < 4)
    wing_up = stage == STAGE_HATCHED and ((tick + index) % 6 < 3)
    return NestState(
        stage=stage,
        blink=blink,
        wobble_offset=wobble_offset,
        chirp=chirp,
        wing_up=wing_up,
    )


def draw_goose_nest(canvas: Canvas, x0: int, y0: int, state: NestState) -> None:
    """Draw one goose sitting on a woven nest (18 cols x 7 rows) at (x0, y0)."""
    eye = "-" if state.blink else "o"
    # Goose looks down toward the egg when wobbling/cracking/hatching
    looking_down = state.stage in (STAGE_WOBBLE, STAGE_CRACK, STAGE_HATCHING)
    beak = "v" if looking_down else ">"

    # Row 0: Crown & optional music note when hatched
    canvas.draw_text(x0 + 5, y0 + 0, "__", WHITE)
    if state.chirp:
        canvas.draw_text(x0 + 12, y0 + 0, "♪", YELLOW)
    elif state.stage == STAGE_WOBBLE and state.wobble_offset != 0:
        canvas.draw_text(x0 + 12, y0 + 0, "~", CYAN)

    # Row 1: Head, eye, and orange beak
    canvas.draw_text(x0 + 4, y0 + 1, "(", WHITE)
    canvas.draw_text(x0 + 5, y0 + 1, eye, BOLD_WHITE)
    canvas.draw_text(x0 + 6, y0 + 1, " ", WHITE)
    canvas.draw_text(x0 + 7, y0 + 1, beak, ORANGE)

    # Row 2: Neck & upper back
    canvas.draw_text(x0 + 3, y0 + 2, "_/  \\___", WHITE)
    if state.stage == STAGE_CRACK:
        canvas.draw_text(x0 + 13, y0 + 2, "*", YELLOW)

    # Row 3: Plump goose body & wing
    if state.wing_up:
        canvas.draw_text(x0 + 2, y0 + 3, "(  ", WHITE)
        canvas.draw_text(x0 + 5, y0 + 3, "/^\\", SILVER)
        canvas.draw_text(x0 + 8, y0 + 3, "___)", WHITE)
    else:
        canvas.draw_text(x0 + 2, y0 + 3, "(    ", WHITE)
        canvas.draw_text(x0 + 7, y0 + 3, "____", SILVER)
        canvas.draw_text(x0 + 11, y0 + 3, ")", WHITE)

    # Row 4: Top rim of woven nest (or gosling head peeking out!)
    canvas.draw_text(x0 + 1, y0 + 4, ".═══════════.", GOLD)
    if state.stage == STAGE_HATCHED:
        # Gosling head peeking above the rim
        canvas.draw_text(x0 + 6, y0 + 4, "(", YELLOW)
        canvas.draw_text(x0 + 7, y0 + 4, "o", BOLD_WHITE)
        canvas.draw_text(x0 + 8, y0 + 4, ">", ORANGE)

    # Row 5: Nest interior + egg / cracking / hatching / broken shell
    canvas.draw_text(x0 + 0, y0 + 5, "(", GOLD)
    canvas.draw_text(x0 + 2, y0 + 5, "░░", GOLD)
    canvas.draw_text(x0 + 11, y0 + 5, "░░", GOLD)
    canvas.draw_text(x0 + 14, y0 + 5, ")", GOLD)

    egg_x = x0 + 5 + state.wobble_offset
    if state.stage == STAGE_SITTING:
        canvas.draw_text(x0 + 5, y0 + 5, " (", WHITE)
        canvas.draw_text(x0 + 7, y0 + 5, "O", BOLD_WHITE)
        canvas.draw_text(x0 + 8, y0 + 5, ") ", WHITE)
    elif state.stage == STAGE_WOBBLE:
        canvas.draw_text(egg_x, y0 + 5, "(", WHITE)
        canvas.draw_text(egg_x + 1, y0 + 5, "O", BOLD_WHITE)
        canvas.draw_text(egg_x + 2, y0 + 5, ")", WHITE)
    elif state.stage == STAGE_CRACK:
        canvas.draw_text(x0 + 5, y0 + 5, "(", WHITE)
        canvas.draw_text(x0 + 6, y0 + 5, "/v\\", YELLOW)
        canvas.draw_text(x0 + 9, y0 + 5, ")", WHITE)
    elif state.stage == STAGE_HATCHING:
        canvas.draw_text(egg_x, y0 + 5, "\\", WHITE)
        canvas.draw_text(egg_x + 1, y0 + 5, "o", YELLOW)
        canvas.draw_text(egg_x + 2, y0 + 5, ">", ORANGE)
        canvas.draw_text(egg_x + 3, y0 + 5, " /", WHITE)
    else:  # STAGE_HATCHED
        canvas.draw_text(x0 + 5, y0 + 5, "\\___/", WHITE)

    # Row 6: Bottom rim of woven nest
    canvas.draw_text(x0 + 1, y0 + 6, "`═══════════'", GOLD)


def draw_snow(canvas: Canvas, tick: int) -> None:
    """Draw gentle falling snowflakes in sky and margins."""
    for x, speed, phase in SNOWFLAKES:
        y = (tick * speed // 3 + phase) % (HEIGHT - 2) + 1
        # Only draw on empty cells so geese and nests stay crisp
        if canvas.chars[y][x] == " ":
            glyph = "*" if (tick + phase) % 4 < 2 else "·"
            color = CYAN if glyph == "*" else BLUE_DIM
            canvas.put(x, y, glyph, color)


def render_frame(tick: int, states: list[NestState] | None = None) -> str:
    """Render a full 60x18 frame for a given tick or explicit list of 6 NestStates."""
    canvas = Canvas(WIDTH, HEIGHT)

    if states is None:
        states = [compute_nest_state(tick, i) for i in range(6)]

    # Row 0: Festive header banner (60 cols)
    title = " Day 6: Six Geese a-Laying "
    left_garland = "~*~*~*~*~*~*~*"
    right_garland = "*~*~*~*~*~*~*~"
    canvas.draw_text(1, 0, left_garland, GREEN)
    canvas.draw_text(16, 0, title, BOLD_WHITE)
    canvas.draw_text(44, 0, right_garland, GREEN)
    # Festive red berries on garland
    for bx in (2, 8, 50, 56):
        canvas.put(bx, 0, "o", RED)
    # Twinkling stars around title
    star_color = YELLOW if tick % 4 < 2 else CYAN
    canvas.put(15, 0, "*", star_color)
    canvas.put(43, 0, "*", star_color)

    # Row 1: Quiet winter sky with stars
    for sx in (6, 20, 38, 52):
        canvas.put(sx, 1, "·" if (tick + sx) % 6 else "+", BLUE_DIM)

    # Rows 2..8: Top 3 geese, Rows 9..15: Bottom 3 geese
    col_positions = (3, 22, 41)
    row_positions = (2, 9)
    for idx, state in enumerate(states[:6]):
        row_idx = idx // 3
        col_idx = idx % 3
        draw_goose_nest(canvas, col_positions[col_idx], row_positions[row_idx], state)

    # Overlay gentle snowflakes on empty background cells
    draw_snow(canvas, tick)

    # Row 16: Snowy straw ground
    for x in range(WIDTH):
        if x % 5 == 0:
            canvas.put(x, 16, "~", BRIGHT_GREEN)
        elif x % 5 == 2:
            canvas.put(x, 16, "_", SILVER)
        else:
            canvas.put(x, 16, ".", GREEN)

    # Row 17: Status bar with hatch count
    sitting_count = sum(1 for s in states[:6] if s.stage == STAGE_SITTING)
    hatching_count = sum(
        1 for s in states[:6] if s.stage in (STAGE_WOBBLE, STAGE_CRACK, STAGE_HATCHING)
    )
    hatched_count = sum(1 for s in states[:6] if s.stage == STAGE_HATCHED)
    status = (
        f" Eggs:{sitting_count}  Hatching:{hatching_count}  "
        f"Goslings:{hatched_count}/6  |  Ctrl+C to exit"
    )
    canvas.draw_text(0, 17, status[:WIDTH], SILVER)
    canvas.draw_text(1, 17, f"Eggs:{sitting_count}", WHITE)
    canvas.draw_text(9, 17, f"Hatching:{hatching_count}", CYAN)
    canvas.draw_text(21, 17, f"Goslings:{hatched_count}/6", YELLOW)

    return canvas.render()


def once_states() -> list[NestState]:
    """Return a rich snapshot showing all hatching stages for --once."""
    return [
        NestState(stage=STAGE_HATCHED, chirp=True, wing_up=True),
        NestState(stage=STAGE_CRACK, wobble_offset=0),
        NestState(stage=STAGE_HATCHED, chirp=False, wing_up=False),
        NestState(stage=STAGE_SITTING, blink=False),
        NestState(stage=STAGE_HATCHING, wobble_offset=0),
        NestState(stage=STAGE_HATCHED, chirp=True, wing_up=False),
    ]


def run_once(stream=None) -> None:
    """Print a single finished color picture (<= 60x18) and exit."""
    out = stream if stream is not None else sys.stdout
    out.write(render_frame(tick=18, states=once_states()) + "\n")
    out.flush()


def run_animation(fps: float = 8.0, max_frames: int | None = None) -> None:
    """Run the terminal animation loop until Ctrl+C."""
    delay = 1.0 / fps
    running = True

    def handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    previous_sigterm = signal.signal(signal.SIGTERM, handle_sigterm)
    is_tty = sys.stdout.isatty()

    try:
        if is_tty:
            sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR + CLEAR_HOME)
            sys.stdout.flush()

        tick = 0
        while running:
            frame = render_frame(tick)
            if is_tty:
                sys.stdout.write(HOME + frame)
            else:
                sys.stdout.write(frame + "\n")
            sys.stdout.flush()

            tick += 1
            if max_frames is not None and tick >= max_frames:
                break
            time.sleep(delay)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        signal.signal(signal.SIGTERM, previous_sigterm)
        if is_tty:
            sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        else:
            sys.stdout.write(RESET)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Six geese sitting on nests as eggs hatch."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
