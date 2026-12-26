"""A clock tower counting down to midnight in the snow."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color helpers
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

# 256-color palette for rich winter night + warm tower glow
C_SKY_STAR = "\x1b[38;5;250m"
C_STAR_GOLD = "\x1b[38;5;222m"
C_SNOW_BRIGHT = "\x1b[38;5;255m"
C_SNOW_DIM = "\x1b[38;5;153m"
C_SNOW_GROUND = "\x1b[38;5;195m"
C_TREE = "\x1b[38;5;29m"
C_TREE_SNOW = "\x1b[38;5;159m"
C_TRUNK = "\x1b[38;5;94m"
C_TOWER_STONE = "\x1b[38;5;103m"
C_TOWER_DARK = "\x1b[38;5;60m"
C_ROOF = "\x1b[38;5;67m"
C_ROOF_SNOW = "\x1b[38;5;255m"
C_GOLD = "\x1b[38;5;220m"
C_CLOCK_RIM = "\x1b[38;5;178m"
C_CLOCK_FACE = "\x1b[38;5;230m"
C_CLOCK_HAND = "\x1b[38;5;196m"
C_CLOCK_MIN = "\x1b[38;5;214m"
C_WINDOW_GLOW = "\x1b[38;5;221m"
C_LAMP_GLOW = "\x1b[38;5;228m"
C_BANNER = "\x1b[1;38;5;229m"
C_FIREWORK_1 = "\x1b[38;5;220m"
C_FIREWORK_2 = "\x1b[38;5;204m"
C_FIREWORK_3 = "\x1b[38;5;87m"
C_MUTED = "\x1b[38;5;244m"


def supports_color() -> bool:
    """Return True to render with ANSI colors."""
    return True


class Canvas:
    """Character + color cell buffer of WIDTH x HEIGHT."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.colors: list[list[str]] = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self, use_color: bool = True) -> str:
        lines: list[str] = []
        for y in range(self.height):
            if not use_color:
                lines.append("".join(self.chars[y]))
                continue
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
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


class SnowSystem:
    """Manages drifting snowflakes across the 60x18 sky."""

    def __init__(self, seed: int = 2026, count: int = 44) -> None:
        rng = random.Random(seed)
        glyphs = ["*", "·", "❄", "°", "·", "*"]
        self.flakes: list[dict[str, float | str]] = []
        for _ in range(count):
            self.flakes.append(
                {
                    "x": rng.uniform(0, WIDTH - 1),
                    "y": rng.uniform(0, HEIGHT - 3),
                    "vy": rng.uniform(0.22, 0.55),
                    "vx": rng.uniform(-0.18, 0.18),
                    "phase": rng.uniform(0, math.tau),
                    "glyph": rng.choice(glyphs),
                    "bright": rng.random() > 0.45,
                }
            )

    def step(self, tick: int) -> None:
        for f in self.flakes:
            sway = 0.18 * math.sin(tick * 0.18 + float(f["phase"]))
            f["x"] = (float(f["x"]) + float(f["vx"]) + sway) % WIDTH
            f["y"] = float(f["y"]) + float(f["vy"])
            if float(f["y"]) >= HEIGHT - 2:
                f["y"] = 0.0
                f["x"] = (float(f["x"]) + 7.3) % WIDTH

    def draw(self, canvas: Canvas) -> None:
        for f in self.flakes:
            x = int(round(float(f["x"]))) % WIDTH
            y = int(round(float(f["y"])))
            if 0 <= y < HEIGHT - 2:
                col = C_SNOW_BRIGHT if f["bright"] else C_SNOW_DIM
                canvas.put(x, y, str(f["glyph"]), col)


STARS = [
    (3, 1, "·"),
    (8, 2, "✦"),
    (14, 0, "·"),
    (19, 3, "+"),
    (41, 1, "·"),
    (46, 3, "✦"),
    (52, 0, "·"),
    (56, 2, "+"),
    (6, 5, "·"),
    (54, 5, "·"),
    (11, 7, "·"),
    (49, 7, "·"),
]


def draw_sky_and_ground(canvas: Canvas, tick: int) -> None:
    """Draw twinkling stars and rolling snowdrifts."""
    for idx, (sx, sy, ch) in enumerate(STARS):
        twinkle = (tick + idx * 3) % 10
        if twinkle < 2:
            canvas.put(sx, sy, "·", C_MUTED)
        elif twinkle == 5:
            canvas.put(sx, sy, "✦" if ch == "✦" else "*", C_STAR_GOLD)
        else:
            canvas.put(sx, sy, ch, C_SKY_STAR)

    # Rolling snowdrifts on rows 15-16
    drift_top = "  ▄▄▄▄        ▄▄▄▄▄                      ▄▄▄▄▄       ▄▄▄▄  "
    for x, ch in enumerate(drift_top[:WIDTH]):
        if ch != " ":
            canvas.put(x, 15, ch, C_SNOW_GROUND)

    canvas.text(0, 16, "▄" * WIDTH, C_SNOW_GROUND)


def draw_trees_and_lamps(canvas: Canvas) -> None:
    """Draw snowy evergreens and warm street lamps flanking the tower."""
    for tx in (5, 13, 45, 53):
        canvas.put(tx, 11, "▲", C_TREE_SNOW)
        canvas.text(tx - 1, 12, "/▲\\", C_TREE)
        canvas.text(tx - 2, 13, "/▓▓▓\\", C_TREE)
        canvas.text(tx - 2, 14, "▀▀▀▀▀", C_TREE_SNOW)
        canvas.put(tx, 15, "║", C_TRUNK)

    for lx in (19, 40):
        canvas.put(lx, 12, "◉", C_LAMP_GLOW)
        canvas.put(lx, 13, "│", C_TOWER_DARK)
        canvas.put(lx, 14, "│", C_TOWER_DARK)
        canvas.put(lx, 15, "┴", C_TOWER_DARK)


def draw_clock_tower(canvas: Canvas, seconds_to_midnight: int, tick: int) -> None:
    """Draw the central clock tower (cols 22..37, rows 0..15)."""
    cx = 29  # center column

    # Spire tip & snow-capped steeple (rows 0..4)
    canvas.put(cx, 0, "✦", C_GOLD)
    canvas.put(cx, 1, "▲", C_ROOF_SNOW)
    canvas.text(cx - 1, 2, "/▓\\", C_ROOF)
    canvas.text(cx - 2, 3, "/▓▓▓\\", C_ROOF)
    canvas.text(cx - 3, 4, "▄█████▄", C_ROOF_SNOW)

    # Clock housing (rows 5..9)
    canvas.text(cx - 4, 5, "╔═══════╗", C_CLOCK_RIM)
    for row in (6, 7, 8):
        canvas.put(cx - 4, row, "║", C_TOWER_STONE)
        canvas.text(cx - 3, row, "       ", C_CLOCK_FACE)
        canvas.put(cx + 4, row, "║", C_TOWER_STONE)
    canvas.text(cx - 4, 9, "╠═══════╣", C_CLOCK_RIM)

    # Analog clock face inside cols cx-3..cx+3, rows 6..8
    # 12 o'clock marker at top center, 3/9 at sides, 6 at bottom
    canvas.put(cx, 6, "·", C_CLOCK_FACE)
    canvas.put(cx - 2, 7, "·", C_CLOCK_FACE)
    canvas.put(cx + 2, 7, "·", C_CLOCK_FACE)
    canvas.put(cx, 8, "·", C_CLOCK_FACE)
    canvas.put(cx, 7, "●", C_GOLD)

    # Hands: hour hand points near 12 (up-left before midnight, up at midnight)
    if seconds_to_midnight == 0:
        canvas.put(cx, 6, "│", C_CLOCK_HAND)
        canvas.put(cx, 7, "◆", C_GOLD)
    else:
        # Minute/second hand sweeps clockwise toward 12
        # Map seconds_to_midnight (1..10) around the upper half / full circle
        angle_idx = (12 - (seconds_to_midnight % 12)) % 12
        # 8-direction offsets around (cx, 7)
        if angle_idx in (0, 11):
            canvas.put(cx, 6, "│", C_CLOCK_HAND)
        elif angle_idx in (1, 2):
            canvas.put(cx + 1, 6, "/", C_CLOCK_HAND)
        elif angle_idx in (3, 4):
            canvas.put(cx + 1, 7, "─", C_CLOCK_HAND)
            canvas.put(cx + 2, 7, "─", C_CLOCK_MIN)
        elif angle_idx in (5, 6):
            canvas.put(cx, 8, "│", C_CLOCK_HAND)
        elif angle_idx in (7, 8):
            canvas.put(cx - 1, 7, "─", C_CLOCK_HAND)
            canvas.put(cx - 2, 7, "─", C_CLOCK_MIN)
        else:
            canvas.put(cx - 1, 6, "\\", C_CLOCK_HAND)

    # Digital countdown plaque (row 10, 11 chars wide: cx-5..cx+5)
    if seconds_to_midnight == 0:
        time_str = "MIDNIGHT!"
        time_col = C_GOLD
    else:
        time_str = f"T - 00:{seconds_to_midnight:02d}"
        time_col = C_BANNER
    canvas.put(cx - 5, 10, "║", C_TOWER_STONE)
    canvas.text(cx - 4, 10, time_str, time_col)
    canvas.put(cx + 5, 10, "║", C_TOWER_STONE)

    # Belfry & warm arched windows (rows 11..15)
    canvas.text(cx - 5, 11, "╠═════════╣", C_TOWER_STONE)
    for row in (12, 13):
        canvas.put(cx - 5, row, "║", C_TOWER_STONE)
        canvas.text(cx - 4, row, " ▓▓ ", C_WINDOW_GLOW)
        canvas.put(cx, row, "│", C_TOWER_DARK)
        canvas.text(cx + 1, row, " ▓▓ ", C_WINDOW_GLOW)
        canvas.put(cx + 5, row, "║", C_TOWER_STONE)

    canvas.text(cx - 5, 14, "║  ▄███▄  ║", C_TOWER_STONE)
    canvas.text(cx - 5, 15, "╩══█████══╩", C_TOWER_DARK)

    # Midnight chime waves & fireworks!
    if seconds_to_midnight == 0:
        if tick % 2 == 0:
            canvas.text(cx - 8, 5, "♪", C_GOLD)
            canvas.text(cx + 7, 5, "♫", C_GOLD)
            canvas.text(cx - 9, 7, "((", C_GOLD)
            canvas.text(cx + 7, 7, "))", C_GOLD)
        else:
            canvas.text(cx - 9, 4, "♫", C_GOLD)
            canvas.text(cx + 8, 4, "♪", C_GOLD)
            canvas.text(cx - 8, 7, "(", C_GOLD)
            canvas.text(cx + 7, 7, ")", C_GOLD)

        # Festive bursts in the sky
        bursts = [
            (10, 3, C_FIREWORK_1),
            (49, 4, C_FIREWORK_2),
            (15, 6, C_FIREWORK_3),
        ]
        for bx, by, bcol in bursts:
            if tick % 2 == 0:
                canvas.put(bx, by, "✦", bcol)
                canvas.put(bx - 1, by - 1, "\\", bcol)
                canvas.put(bx + 1, by - 1, "/", bcol)
                canvas.put(bx - 1, by + 1, "/", bcol)
                canvas.put(bx + 1, by + 1, "\\", bcol)
            else:
                canvas.put(bx, by, "*", bcol)
                canvas.put(bx - 2, by, "·", bcol)
                canvas.put(bx + 2, by, "·", bcol)
                canvas.put(bx, by - 1, "·", bcol)
                canvas.put(bx, by + 1, "·", bcol)


def draw_status_bar(canvas: Canvas, seconds_to_midnight: int) -> None:
    """Draw the bottom status row (row 17)."""
    if seconds_to_midnight == 0:
        msg = " ★  00:00:00  HAPPY MIDNIGHT!  ★ "
        col = C_GOLD
    else:
        sec = 60 - seconds_to_midnight
        msg = f" ❄  23:59:{sec:02d}  ·  Midnight in {seconds_to_midnight:2d}s  ·  Ctrl+C to quit  ❄ "
        col = C_SNOW_BRIGHT
    x = max(0, (WIDTH - len(msg)) // 2)
    canvas.text(x, 17, msg[:WIDTH], col)


def render_frame(seconds_to_midnight: int, tick: int, snow: SnowSystem, use_color: bool = True) -> str:
    """Build and render a single 60x18 frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_ground(canvas, tick)
    snow.draw(canvas)
    draw_trees_and_lamps(canvas)
    draw_clock_tower(canvas, seconds_to_midnight, tick)
    draw_status_bar(canvas, seconds_to_midnight)
    return canvas.render(use_color=use_color)


def run_once(use_color: bool | None = None) -> str:
    """Render one finished picture of the clock tower counting down in snow."""
    if use_color is None:
        use_color = supports_color()
    snow = SnowSystem(seed=2026, count=48)
    for t in range(12):
        snow.step(t)
    return render_frame(seconds_to_midnight=3, tick=12, snow=snow, use_color=use_color)


def run_animation(fps: float = 8.0, countdown_from: int = 10) -> None:
    """Run the live countdown animation until Ctrl+C."""
    use_color = supports_color()
    snow = SnowSystem(seed=2026, count=44)
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, handle_sigint)
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()

    tick = 0
    # Cycle: countdown_from seconds down to 0, then hold midnight for 4 seconds
    cycle_len = countdown_from + 4
    start_time = time.monotonic()

    try:
        while not stop:
            elapsed = time.monotonic() - start_time
            phase = int(elapsed) % cycle_len
            seconds_to_midnight = max(0, countdown_from - phase)

            frame = render_frame(seconds_to_midnight, tick, snow, use_color=use_color)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()

            snow.step(tick)
            tick += 1
            time.sleep(1.0 / fps)
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A clock tower counting down to midnight in the snow."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(run_once())
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
