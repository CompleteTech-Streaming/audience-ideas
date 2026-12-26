"""A hare in the slalom — Winter Games of the Animals."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
SLOPE_TOP = 3
SLOPE_BOTTOM = 16
HARE_ROW = 11

# ANSI SGR codes
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
HOME_CURSOR = "\x1b[H"
CLEAR_SCREEN = "\x1b[2J"

STYLE_HUD = "\x1b[44;97;1m"
STYLE_HUD_ACCENT = "\x1b[44;93;1m"
STYLE_MOUNTAIN = "\x1b[36m"
STYLE_PEAK = "\x1b[97;1m"
STYLE_PINE = "\x1b[32m"
STYLE_PINE_SNOW = "\x1b[92;1m"
STYLE_SNOW = "\x1b[97m"
STYLE_TRACK = "\x1b[96m"
STYLE_GATE_RED = "\x1b[91;1m"
STYLE_GATE_BLUE = "\x1b[94;1m"
STYLE_HARE = "\x1b[97;1m"
STYLE_EAR = "\x1b[95;1m"
STYLE_SCARF = "\x1b[93;1m"
STYLE_SKI = "\x1b[96;1m"
STYLE_SPRAY = "\x1b[97;1m"
STYLE_FINISH = "\x1b[93;1m"

GATE_PERIOD = 6.0
NUM_GATES = 8
COURSE_LENGTH = NUM_GATES * GATE_PERIOD + 10.0


class Canvas:
    """Fixed-size character and ANSI style grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.styles: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.styles[y][x] = style

    def draw_text(self, x: int, y: int, text: str, style: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, style)

    def fill_row(self, y: int, ch: str = " ", style: str = "") -> None:
        """Fill an entire row with a character and style."""
        if 0 <= y < self.height:
            for x in range(self.width):
                self.chars[y][x] = ch[0]
                self.styles[y][x] = style

    def render(self) -> str:
        """Render the grid to an ANSI-colored string with exact dimensions."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_style = ""
            for x in range(self.width):
                style = self.styles[y][x]
                if style != current_style:
                    if current_style:
                        parts.append(RESET)
                    if style:
                        parts.append(style)
                    current_style = style
                parts.append(self.chars[y][x])
            if current_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def hare_course_x(distance: float) -> float:
    """Compute the hare's horizontal center along the slalom course."""
    center = WIDTH / 2.0
    amplitude = 14.0
    # Smoothly weave around gates placed every GATE_PERIOD units
    phase = (distance / GATE_PERIOD) * math.pi
    return center + amplitude * math.sin(phase)


def hare_slope_dx(distance: float) -> float:
    """Compute horizontal velocity (dx/d_distance) for leaning pose."""
    amplitude = 14.0
    return amplitude * (math.pi / GATE_PERIOD) * math.cos((distance / GATE_PERIOD) * math.pi)


def gate_position(gate_index: int) -> tuple[float, int, bool]:
    """Return (course_distance, x_column, is_red) for a slalom gate."""
    dist = (gate_index + 0.5) * GATE_PERIOD
    is_red = (gate_index % 2) == 0
    # Place gate slightly inside the hare's apex so the hare carves around it
    x_pos = int(round(WIDTH / 2.0 + (9 if is_red else -9)))
    return dist, x_pos, is_red


def draw_hud(canvas: Canvas, gate_num: int, elapsed: float, run_num: int, speed_kmh: int) -> None:
    """Draw the top scoreboard and bottom status bar."""
    canvas.fill_row(0, " ", STYLE_HUD)
    title = " * WINTER GAMES: HARE SLALOM *"
    stats = f"GATE {min(gate_num, NUM_GATES):02d}/{NUM_GATES:02d}   TIME {elapsed:04.1f}s "
    canvas.draw_text(0, 0, title, STYLE_HUD_ACCENT)
    canvas.draw_text(WIDTH - len(stats), 0, stats, STYLE_HUD)

    canvas.fill_row(HEIGHT - 1, " ", STYLE_HUD)
    footer_left = " [Ctrl+C] Quit  |  Run #{:02d}".format(run_num)
    footer_right = f"Speed: {speed_kmh:2d} km/h  |  CLEAN! "
    canvas.draw_text(0, HEIGHT - 1, footer_left, STYLE_HUD)
    canvas.draw_text(WIDTH - len(footer_right), HEIGHT - 1, footer_right, STYLE_HUD)


def draw_horizon(canvas: Canvas, tick: int) -> None:
    """Draw snow-capped mountains and alpine ridge on rows 1-2."""
    ridge_r1 = "   /\\      /\\        /\\    /\\        /\\      /\\         /\\  "
    ridge_r2 = "  /  \\ /\\ /  \\  /\\  /  \\  /  \\  /\\  /  \\ /\\ /  \\  /\\   /  \\ "
    for x in range(WIDTH):
        ch1 = ridge_r1[x] if x < len(ridge_r1) else " "
        ch2 = ridge_r2[x] if x < len(ridge_r2) else " "
        if ch1 != " ":
            canvas.put(x, 1, ch1, STYLE_PEAK)
        if ch2 != " ":
            canvas.put(x, 2, ch2, STYLE_MOUNTAIN)

    # Add a few twinkling snowflakes in the sky
    for i in range(7):
        sx = (i * 11 + tick // 2) % WIDTH
        sy = 1 + ((i * 3 + tick // 4) % 2)
        if canvas.chars[sy][sx] == " ":
            canvas.put(sx, sy, "*" if i % 2 == 0 else "·", STYLE_SNOW)


def draw_slope_borders(canvas: Canvas, distance: float) -> None:
    """Draw scrolling pine trees and snowbanks along the left and right edges."""
    scroll = int(distance)
    for row in range(SLOPE_TOP, SLOPE_BOTTOM + 1):
        world_row = row + scroll
        # Snowbank edge
        canvas.put(3, row, "░", STYLE_MOUNTAIN)
        canvas.put(WIDTH - 4, row, "░", STYLE_MOUNTAIN)
        # Alternating pine trees along outer borders
        if world_row % 3 == 0:
            canvas.draw_text(0, row, " ▲ ", STYLE_PINE_SNOW)
            canvas.draw_text(WIDTH - 3, row, " ▲ ", STYLE_PINE_SNOW)
        elif world_row % 3 == 1:
            canvas.draw_text(0, row, "╱│╲", STYLE_PINE)
            canvas.draw_text(WIDTH - 3, row, "╱│╲", STYLE_PINE)
        else:
            canvas.put(1, row, "·", STYLE_SNOW)
            canvas.put(WIDTH - 2, row, "*", STYLE_SNOW)


def draw_snowfall(canvas: Canvas, distance: float, tick: int) -> None:
    """Draw gentle falling snow across the open slope."""
    for i in range(14):
        sx = 5 + ((i * 17 + tick + int(distance * 0.5)) % (WIDTH - 10))
        sy = SLOPE_TOP + ((i * 5 + tick // 2) % (SLOPE_BOTTOM - SLOPE_TOP + 1))
        if canvas.chars[sy][sx] == " ":
            canvas.put(sx, sy, "·" if i % 3 else "*", STYLE_SNOW)


def draw_tracks(canvas: Canvas, distance: float) -> None:
    """Draw curving twin ski tracks behind the hare."""
    for row in range(SLOPE_TOP, HARE_ROW + 2):
        # Map screen row to past course distance
        row_dist = distance - (HARE_ROW + 2 - row) * 0.85
        if row_dist < 0:
            continue
        tx = int(round(hare_course_x(row_dist)))
        dx = hare_slope_dx(row_dist)
        if dx > 1.2:
            mark = "╲"
        elif dx < -1.2:
            mark = "╱"
        else:
            mark = "│"
        for offset in (-1, 1):
            px = tx + offset
            if 4 <= px <= WIDTH - 5:
                canvas.put(px, row, mark, STYLE_TRACK)


def draw_gates(canvas: Canvas, distance: float) -> None:
    """Draw slalom gates and finish banner visible in the current viewport."""
    for idx in range(NUM_GATES):
        g_dist, gx, is_red = gate_position(idx)
        # Screen row relative to hare's position
        screen_y = int(round(HARE_ROW + 2 + (g_dist - distance) / 0.85))
        style = STYLE_GATE_RED if is_red else STYLE_GATE_BLUE
        if SLOPE_TOP <= screen_y <= SLOPE_BOTTOM:
            canvas.put(gx, screen_y, "║", style)
            canvas.put(gx + 1, screen_y, "┴", style)
        if SLOPE_TOP <= screen_y - 1 <= SLOPE_BOTTOM:
            canvas.put(gx, screen_y - 1, "║", style)
            if is_red:
                canvas.put(gx + 1, screen_y - 1, "►", style)
            else:
                canvas.put(gx - 1, screen_y - 1, "◄", style)

    # Finish line banner
    finish_row = int(round(HARE_ROW + 2 + (COURSE_LENGTH - 4.0 - distance) / 0.85))
    if SLOPE_TOP <= finish_row <= SLOPE_BOTTOM:
        banner = "▀▄▀▄ FINISH ▄▀▄▀"
        start_x = (WIDTH - len(banner)) // 2
        canvas.draw_text(start_x, finish_row, banner, STYLE_FINISH)


def draw_hare(canvas: Canvas, distance: float) -> None:
    """Draw the skiing hare with pose determined by turn direction."""
    hx = int(round(hare_course_x(distance)))
    dx = hare_slope_dx(distance)

    if dx > 1.0:
        # Carving right
        sprite = [
            (" (\\(\\", STYLE_EAR),
            ("=(^.^)", STYLE_HARE),
            ("~( 7 )", STYLE_SCARF),
            (" \\══\\═", STYLE_SKI),
        ]
        spray_x = hx - 4
    elif dx < -1.0:
        # Carving left
        sprite = [
            (" /)/) ", STYLE_EAR),
            ("(^.^)=", STYLE_HARE),
            ("( 7 )~", STYLE_SCARF),
            ("═/══/ ", STYLE_SKI),
        ]
        spray_x = hx + 4
    else:
        # Straight tuck
        sprite = [
            (" (\\/) ", STYLE_EAR),
            ("=(^.^)", STYLE_HARE),
            ("~( 7 )", STYLE_SCARF),
            (" │══│ ", STYLE_SKI),
        ]
        spray_x = hx - 4

    left = hx - 3
    for i, (line, style) in enumerate(sprite):
        row = HARE_ROW + i
        for col_offset, ch in enumerate(line):
            if ch != " " or (i in (1, 2) and 1 <= col_offset <= len(line) - 2):
                canvas.put(left + col_offset, row, ch, style)

    # Snow spray kicked up by skis
    canvas.put(spray_x, HARE_ROW + 3, "*", STYLE_SPRAY)
    canvas.put(spray_x + (-1 if dx >= 0 else 1), HARE_ROW + 2, "·", STYLE_SPRAY)


def render_frame(distance: float, tick: int, run_num: int = 1) -> str:
    """Build a complete 60x18 frame for the given course distance and tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    gate_num = max(1, min(NUM_GATES, int(distance // GATE_PERIOD) + 1))
    elapsed = distance * 0.18
    dx = abs(hare_slope_dx(distance))
    speed_kmh = int(round(48 - dx * 1.4))

    draw_hud(canvas, gate_num, elapsed, run_num, speed_kmh)
    draw_horizon(canvas, tick)
    draw_slope_borders(canvas, distance)
    draw_snowfall(canvas, distance, tick)
    draw_tracks(canvas, distance)
    draw_gates(canvas, distance)
    draw_hare(canvas, distance)
    return canvas.render()


def run_once() -> None:
    """Print one finished frame in colour and exit."""
    # Mid-slalom moment: carving past a red gate toward a blue gate ahead
    frame = render_frame(distance=20.0, tick=7, run_num=1)
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the continuous 60x18 terminal animation until Ctrl+C."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_sigint)
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()

    distance = 0.0
    tick = 0
    run_num = 1

    try:
        while not stop:
            frame = render_frame(distance, tick, run_num)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            time.sleep(0.07)
            tick += 1
            distance += 0.45
            if distance > COURSE_LENGTH:
                distance = 0.0
                run_num += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the hare slalom terminal scene."""
    parser = argparse.ArgumentParser(description="A hare in the slalom (60x18 terminal scene).")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one coloured frame (60x18) and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
