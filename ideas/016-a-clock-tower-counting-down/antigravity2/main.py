#!/usr/bin/env python3
"""A clock tower counting down to midnight in the snow."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI color helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J"
HOME_CURSOR = "\x1b[H"

C_SKY_STAR = "\x1b[38;5;250m"
C_STAR_BRIGHT = "\x1b[38;5;229m"
C_MOON = "\x1b[38;5;228m"
C_SNOW_BRIGHT = "\x1b[38;5;255m"
C_SNOW_SOFT = "\x1b[38;5;195m"
C_SNOW_DRIFT = "\x1b[38;5;253m"
C_TOWER_STONE = "\x1b[38;5;245m"
C_TOWER_DARK = "\x1b[38;5;240m"
C_ROOF_SNOW = "\x1b[38;5;255m"
C_CLOCK_FRAME = "\x1b[38;5;214m"
C_CLOCK_FACE = "\x1b[38;5;230m"
C_CLOCK_HAND = "\x1b[1;38;5;220m"
C_CLOCK_SECOND = "\x1b[1;38;5;203m"
C_WINDOW_WARM = "\x1b[38;5;220m"
C_DOOR_WOOD = "\x1b[38;5;130m"
C_PINE = "\x1b[38;5;28m"
C_PINE_DARK = "\x1b[38;5;22m"
C_TRUNK = "\x1b[38;5;94m"
C_LAMP_POST = "\x1b[38;5;244m"
C_LAMP_GLOW = "\x1b[1;38;5;221m"
C_CARROT = "\x1b[38;5;208m"
C_SCARF = "\x1b[38;5;196m"
C_HAT = "\x1b[38;5;238m"
C_BANNER = "\x1b[1;38;5;255m"
C_BANNER_GOLD = "\x1b[1;38;5;220m"
C_CHIME = "\x1b[1;38;5;228m"

FIREWORK_COLORS = (
    "\x1b[1;38;5;220m",
    "\x1b[1;38;5;203m",
    "\x1b[1;38;5;81m",
    "\x1b[1;38;5;213m",
    "\x1b[1;38;5;156m",
)

COUNTDOWN_START = 15
CELEBRATION_SECONDS = 5
CYCLE_SECONDS = COUNTDOWN_START + CELEBRATION_SECONDS

# 12 clock tick positions around center (row=7, col=29) inside 13x5 face
# (row_offset, col_offset) relative to center (7, 29)
SECOND_RIM_OFFSETS: list[tuple[int, int]] = [
    (-2, 0),   # 12
    (-2, 3),   # 1
    (-1, 5),   # 2
    (0, 5),    # 3
    (1, 5),    # 4
    (2, 3),    # 5
    (2, 0),    # 6
    (2, -3),   # 7
    (1, -5),   # 8
    (0, -5),   # 9
    (-1, -5),  # 10
    (-2, -3),  # 11
]

STARS: tuple[tuple[int, int, str], ...] = (
    (0, 4, "·"),
    (0, 12, "✦"),
    (0, 19, "."),
    (0, 40, "·"),
    (0, 47, "+"),
    (1, 8, "."),
    (1, 16, "·"),
    (1, 36, "✦"),
    (1, 44, "."),
    (2, 3, "+"),
    (2, 21, "·"),
    (2, 51, "·"),
    (3, 14, "·"),
    (3, 39, "."),
    (3, 55, "✦"),
    (4, 7, "."),
    (4, 48, "·"),
)


@dataclass
class Snowflake:
    x: float
    y: float
    vx: float
    vy: float
    char: str
    color: str


class Canvas:
    """Fixed-size 60x18 character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]
        self.protected: list[list[bool]] = [[False] * width for _ in range(height)]

    def set(
        self,
        row: int,
        col: int,
        ch: str,
        color: str = "",
        protect: bool = False,
    ) -> None:
        if 0 <= row < self.height and 0 <= col < self.width:
            self.chars[row][col] = ch
            self.colors[row][col] = color
            if protect:
                self.protected[row][col] = True

    def put_text(
        self,
        row: int,
        col: int,
        text: str,
        color: str = "",
        protect: bool = False,
    ) -> None:
        for idx, ch in enumerate(text):
            self.set(row, col + idx, ch, color, protect=protect)

    def render(self) -> str:
        lines: list[str] = []
        for r in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for c in range(self.width):
                col_code = self.colors[r][c]
                if col_code != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col_code:
                        parts.append(col_code)
                    cur_color = col_code
                parts.append(self.chars[r][c])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def create_snowflakes(count: int = 42, seed: int = 42) -> list[Snowflake]:
    rng = random.Random(seed)
    flakes: list[Snowflake] = []
    glyphs = ("*", "·", ".", "❄", "°")
    for _ in range(count):
        ch = rng.choice(glyphs)
        color = C_SNOW_BRIGHT if ch in ("*", "❄") else C_SNOW_SOFT
        flakes.append(
            Snowflake(
                x=rng.uniform(0, WIDTH - 1),
                y=rng.uniform(0, HEIGHT - 3),
                vx=rng.uniform(-0.18, 0.08),
                vy=rng.uniform(0.18, 0.45),
                char=ch,
                color=color,
            )
        )
    return flakes


def advance_snowflakes(flakes: list[Snowflake], tick: int, rng: random.Random) -> None:
    for f in flakes:
        sway = 0.08 * math.sin(tick * 0.25 + f.x * 0.3)
        f.x = (f.x + f.vx + sway) % WIDTH
        f.y += f.vy
        if f.y >= HEIGHT - 2:
            f.y = 0.0
            f.x = rng.uniform(0, WIDTH - 1)


def _draw_sky(canvas: Canvas, tick: int) -> None:
    for idx, (r, c, ch) in enumerate(STARS):
        twinkle = (tick + idx * 3) % 10
        color = C_STAR_BRIGHT if twinkle < 3 else C_SKY_STAR
        if twinkle == 9 and ch == "✦":
            ch = "+"
        canvas.set(r, c, ch, color)

    # Crescent moon in upper right
    canvas.set(0, 54, "·", C_MOON)
    canvas.set(1, 54, "☾", C_STAR_BRIGHT)
    canvas.set(1, 53, "·", C_MOON)
    canvas.set(2, 55, "·", C_MOON)


def _draw_pine_tree(canvas: Canvas, base_row: int, center_col: int, height: int) -> None:
    for i in range(height):
        r = base_row - height + 1 + i
        half_w = i
        if i == 0:
            canvas.set(r, center_col, "▲", C_ROOF_SNOW, protect=True)
        else:
            left = center_col - half_w
            right = center_col + half_w
            canvas.set(r, left, "/", C_ROOF_SNOW if i == 1 else C_PINE, protect=True)
            for c in range(left + 1, right):
                ch = "▓" if (c + i) % 2 == 0 else "░"
                color = C_PINE if i % 2 == 0 else C_PINE_DARK
                canvas.set(r, c, ch, color, protect=True)
            canvas.set(r, right, "\\", C_ROOF_SNOW if i == 1 else C_PINE, protect=True)
    # Trunk
    canvas.set(base_row + 1, center_col, "┃", C_TRUNK, protect=True)


def _draw_streetlamp(canvas: Canvas, tick: int) -> None:
    glow = C_LAMP_GLOW if tick % 6 != 0 else C_WINDOW_WARM
    canvas.put_text(10, 4, "╭─╮", C_LAMP_POST, protect=True)
    canvas.put_text(11, 4, "│✦│", glow, protect=True)
    canvas.put_text(12, 4, "╰┬╯", C_LAMP_POST, protect=True)
    canvas.set(13, 5, "│", C_LAMP_POST, protect=True)
    canvas.set(14, 5, "│", C_LAMP_POST, protect=True)
    # Subtle warm halo
    canvas.set(11, 3, "·", glow)
    canvas.set(11, 7, "·", glow)


def _draw_snowman(canvas: Canvas) -> None:
    # Hat
    canvas.put_text(9, 49, "▄▄▄", C_HAT, protect=True)
    canvas.put_text(10, 48, "▀▀▀▀▀", C_HAT, protect=True)
    # Head
    canvas.put_text(11, 48, "(o", C_SNOW_BRIGHT, protect=True)
    canvas.set(11, 50, ">", C_CARROT, protect=True)
    canvas.put_text(11, 51, "o)", C_SNOW_BRIGHT, protect=True)
    # Scarf with trailing tail
    canvas.put_text(12, 48, "═══╗", C_SCARF, protect=True)
    # Body
    canvas.put_text(13, 47, "(  • ", C_SNOW_BRIGHT, protect=True)
    canvas.set(13, 52, "║", C_SCARF, protect=True)
    canvas.set(13, 53, ")", C_SNOW_BRIGHT, protect=True)
    canvas.put_text(14, 46, "(   •   )", C_SNOW_BRIGHT, protect=True)


def _draw_clock_face(canvas: Canvas, seconds_left: int, tick: int) -> None:
    is_midnight = seconds_left == 0
    frame_color = C_BANNER_GOLD if (is_midnight and tick % 2 == 0) else C_CLOCK_FRAME

    # Box around cols 22..36, rows 4..10
    canvas.put_text(4, 22, "╔═════════════╗", frame_color, protect=True)
    for r in range(5, 10):
        canvas.set(r, 22, "║", frame_color, protect=True)
        canvas.put_text(r, 23, " " * 13, C_CLOCK_FACE, protect=True)
        canvas.set(r, 36, "║", frame_color, protect=True)
    canvas.put_text(10, 22, "╚═════════════╝", frame_color, protect=True)

    # Numerals & tick marks inside (center is row=7, col=29)
    canvas.put_text(5, 28, "12", C_BANNER_GOLD if is_midnight else C_CLOCK_FACE, protect=True)
    canvas.set(9, 29, "6", C_CLOCK_FACE, protect=True)
    canvas.set(7, 24, "9", C_CLOCK_FACE, protect=True)
    canvas.set(7, 34, "3", C_CLOCK_FACE, protect=True)
    for r_off, c_off in SECOND_RIM_OFFSETS:
        if (r_off, c_off) not in ((-2, 0), (2, 0), (0, -5), (0, 5)):
            canvas.set(7 + r_off, 29 + c_off, "·", C_TOWER_STONE, protect=True)

    # Hands:
    # Hour hand points slightly left of 12 before midnight, straight up at midnight
    if is_midnight:
        canvas.set(6, 29, "│", C_CLOCK_HAND, protect=True)
        canvas.set(7, 29, "✦", C_BANNER_GOLD, protect=True)
    else:
        # Minute hand points toward 11/12, hour hand at 11/12
        canvas.set(6, 28, "\\", C_CLOCK_HAND, protect=True)
        canvas.set(6, 29, "│", C_CLOCK_HAND, protect=True)
        canvas.set(7, 29, "●", C_CLOCK_HAND, protect=True)

        # Sweeping second marker around the 12 rim positions
        sec_of_minute = (60 - seconds_left) % 60
        rim_idx = (sec_of_minute // 5) % 12
        r_off, c_off = SECOND_RIM_OFFSETS[rim_idx]
        canvas.set(7 + r_off, 29 + c_off, "•", C_CLOCK_SECOND, protect=True)


def _draw_clock_tower(canvas: Canvas, seconds_left: int, tick: int) -> None:
    is_midnight = seconds_left == 0

    # Spire (rows 0..3)
    finial = "✦" if (not is_midnight or tick % 2 == 0) else "✸"
    canvas.set(0, 29, finial, C_BANNER_GOLD, protect=True)
    canvas.put_text(1, 28, "/^\\", C_ROOF_SNOW, protect=True)
    canvas.put_text(2, 26, "/░░▒░░\\", C_TOWER_STONE, protect=True)
    canvas.set(2, 26, "/", C_ROOF_SNOW, protect=True)
    canvas.set(2, 32, "\\", C_ROOF_SNOW, protect=True)
    canvas.put_text(3, 22, "/═════════════\\", C_ROOF_SNOW, protect=True)

    # Clock housing & face (rows 4..10)
    _draw_clock_face(canvas, seconds_left, tick)

    # Tower shaft (rows 11..14, cols 24..34)
    win_color = C_BANNER_GOLD if is_midnight else C_WINDOW_WARM
    canvas.put_text(11, 24, "│░▓▓░░░▓▓░│", C_TOWER_STONE, protect=True)
    canvas.put_text(11, 26, "▓▓", win_color, protect=True)
    canvas.put_text(11, 31, "▓▓", win_color, protect=True)

    canvas.put_text(12, 24, "│░▓▓░░░▓▓░│", C_TOWER_STONE, protect=True)
    canvas.put_text(12, 26, "▓▓", win_color, protect=True)
    canvas.put_text(12, 31, "▓▓", win_color, protect=True)

    canvas.put_text(13, 24, "│░░░╭─╮░░░│", C_TOWER_STONE, protect=True)
    canvas.put_text(13, 28, "╭─╮", C_DOOR_WOOD, protect=True)

    canvas.put_text(14, 24, "│░░░│▓│░░░│", C_TOWER_STONE, protect=True)
    canvas.put_text(14, 28, "│▓│", C_DOOR_WOOD, protect=True)


def _draw_celebration(canvas: Canvas, tick: int) -> None:
    # Chime notes around the belfry/spire
    chime_phase = tick % 4
    left_note = "♪" if chime_phase % 2 == 0 else "♫"
    right_note = "♫" if chime_phase % 2 == 0 else "♪"
    canvas.set(3, 21 - (chime_phase % 2), left_note, C_CHIME, protect=True)
    canvas.set(3, 37 + (chime_phase % 2), right_note, C_CHIME, protect=True)
    canvas.set(5, 19, "~", C_CHIME)
    canvas.set(5, 39, "~", C_CHIME)

    # Festive bursts in the sky
    bursts = (
        (2, 11, tick % 3),
        (2, 46, (tick + 1) % 3),
        (4, 15, (tick + 2) % 3),
    )
    for idx, (br, bc, phase) in enumerate(bursts):
        color = FIREWORK_COLORS[(idx + tick) % len(FIREWORK_COLORS)]
        if phase == 0:
            canvas.set(br, bc, "✦", color)
        elif phase == 1:
            for dr, dc in ((-1, 0), (1, 0), (0, -2), (0, 2)):
                canvas.set(br + dr, bc + dc, "*", color)
        else:
            for dr, dc in ((-1, -2), (-1, 2), (1, -2), (1, 2)):
                canvas.set(br + dr, bc + dc, "·", color)


def _draw_ground_and_banner(canvas: Canvas, seconds_left: int, tick: int) -> None:
    drift_pattern = "▃▄▅▆▇█▇▆▅▄▃▂▁▂▃▄▅▆▇█▇▆▅▄▃"
    for c in range(WIDTH):
        ch = drift_pattern[c % len(drift_pattern)]
        canvas.set(15, c, ch, C_SNOW_DRIFT, protect=True)
    # Keep tower doorway visible on row 15
    canvas.put_text(15, 28, "╰─╯", C_DOOR_WOOD, protect=True)

    for c in range(WIDTH):
        ch = "░" if c % 3 != 0 else "▒"
        canvas.set(16, c, ch, C_SNOW_SOFT, protect=True)

    if seconds_left == 0:
        msg = "★  00:00:00  •  MIDNIGHT! HAPPY NEW YEAR!  ★"
        color = C_BANNER_GOLD if tick % 2 == 0 else C_BANNER
    else:
        sec_display = 60 - seconds_left
        clock_str = f"23:59:{sec_display:02d}"
        unit = "SECOND" if seconds_left == 1 else "SECONDS"
        msg = f"❄  {clock_str}  •  {seconds_left} {unit} TO MIDNIGHT  ❄"
        color = C_BANNER

    start_col = max(0, (WIDTH - len(msg)) // 2)
    canvas.put_text(17, start_col, msg[:WIDTH], color, protect=True)


def compute_seconds_left(elapsed_seconds: float) -> int:
    """Return remaining seconds to midnight in a 20-second loop."""
    phase = int(elapsed_seconds) % CYCLE_SECONDS
    if phase < COUNTDOWN_START:
        return COUNTDOWN_START - phase
    return 0


def render_frame(
    seconds_left: int,
    tick: int,
    flakes: list[Snowflake],
) -> str:
    """Render a single 60x18 frame as an ANSI-colored string."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky(canvas, tick)
    _draw_pine_tree(canvas, base_row=13, center_col=12, height=5)
    _draw_pine_tree(canvas, base_row=13, center_col=42, height=4)
    _draw_streetlamp(canvas, tick)
    _draw_snowman(canvas)
    _draw_clock_tower(canvas, seconds_left, tick)
    if seconds_left == 0:
        _draw_celebration(canvas, tick)
    _draw_ground_and_banner(canvas, seconds_left, tick)

    for f in flakes:
        r = int(f.y)
        c = int(f.x)
        if 0 <= r < HEIGHT - 2 and 0 <= c < WIDTH and not canvas.protected[r][c]:
            canvas.set(r, c, f.char, f.color)

    return canvas.render()


def run_once(seconds_left: int = 3) -> None:
    """Print one finished 60x18 color frame and exit."""
    flakes = create_snowflakes(count=42, seed=42)
    rng = random.Random(42)
    for t in range(18):
        advance_snowflakes(flakes, t, rng)
    frame = render_frame(seconds_left=seconds_left, tick=18, flakes=flakes)
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 8.0) -> None:
    """Run the live terminal animation until Ctrl+C."""
    flakes = create_snowflakes(count=42, seed=42)
    rng = random.Random(99)
    start = time.monotonic()
    frame_delay = 1.0 / fps
    tick = 0

    def _handle_sigint(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            elapsed = time.monotonic() - start
            seconds_left = compute_seconds_left(elapsed)
            frame = render_frame(seconds_left=seconds_left, tick=tick, flakes=flakes)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            advance_snowflakes(flakes, tick, rng)
            tick += 1
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A clock tower counting down to midnight in the snow."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one frame in color and exit.",
    )
    parser.add_argument(
        "--seconds",
        type=int,
        default=3,
        help="Seconds to midnight for --once mode (default: 3).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        seconds = max(0, min(COUNTDOWN_START, args.seconds))
        run_once(seconds_left=seconds)
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
