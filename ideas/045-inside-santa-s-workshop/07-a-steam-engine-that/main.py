#!/usr/bin/env python3
"""Santa's Workshop Steam Engine — 60x18 ANSI terminal animation."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes (standard 16-color + bright variants for wide compatibility)
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"
GRAY = "\033[90m"

B_RED = "\033[91m"
B_GREEN = "\033[92m"
B_YELLOW = "\033[93m"
B_BLUE = "\033[94m"
B_MAGENTA = "\033[95m"
B_CYAN = "\033[96m"
B_WHITE = "\033[97m"


class Canvas:
    """Fixed-size 2D character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        if not (0 <= y < self.height):
            return
        for i, ch in enumerate(s):
            px = x + i
            if 0 <= px < self.width:
                self.chars[y][px] = ch
                self.colors[y][px] = color

    def render_lines(self) -> list[str]:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                c = self.colors[y][x]
                if c != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if c:
                        parts.append(c)
                    cur_color = c
                parts.append(self.chars[y][x])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def _draw_frame_border(c: Canvas, tick: int) -> None:
    # Top border
    c.text(0, 0, "╔" + "═" * (WIDTH - 2) + "╗", B_YELLOW)
    title = " SANTA'S WORKSHOP: NORTH POLE STEAM ENGINE "
    tx = (WIDTH - len(title)) // 2
    c.text(tx - 1, 0, "╣", B_YELLOW)
    c.text(tx, 0, title, BOLD + B_RED)
    c.text(tx + len(title), 0, "╠", B_YELLOW)

    # Side walls
    for y in range(1, HEIGHT - 1):
        c.put(0, y, "║", B_YELLOW)
        c.put(WIDTH - 1, y, "║", B_YELLOW)

    # Bottom border
    c.text(0, HEIGHT - 1, "╚" + "═" * (WIDTH - 2) + "╝", B_YELLOW)

    # Festive corner holly / lights
    light_colors = [B_RED, B_GREEN, B_YELLOW, B_CYAN]
    for i, lx in enumerate((2, 57)):
        col = light_colors[(tick // 2 + i) % len(light_colors)]
        c.put(lx, 0, "*", BOLD + col)


def _draw_overhead_shaft_and_lights(c: Canvas, tick: int) -> None:
    # Overhead line shaft connecting flywheel pulley (x=35) to workshop dynamo (x=49)
    shaft_chars = "═─═─"
    offset = tick % 4
    for x in range(22, 51):
        ch = shaft_chars[(x + offset) % len(shaft_chars)]
        c.put(x, 2, ch, GRAY)

    # Pulleys on the overhead shaft
    pulley_ch = ("|", "/", "-", "\\")[tick % 4]
    c.text(34, 2, f"({pulley_ch})", B_CYAN)
    c.text(48, 2, f"({pulley_ch})", B_CYAN)

    # Rafters & hanging Christmas lights
    c.text(1, 1, "─" * 58, GRAY)
    bulb_positions = [4, 12, 20, 28, 36, 44, 52, 56]
    bulb_colors = [B_RED, B_GREEN, B_YELLOW, B_CYAN]
    for i, bx in enumerate(bulb_positions):
        col = bulb_colors[(i + tick // 3) % len(bulb_colors)]
        ch = "*" if (i + tick) % 2 == 0 else "o"
        c.put(bx, 1, ch, BOLD + col)


def _draw_steam_and_stack(c: Canvas, tick: int) -> None:
    # Smokestack at x=6..9, y=4..5
    c.text(6, 4, "╔══╗", GRAY)
    c.text(6, 5, "║░░║", GRAY)

    # Animated steam puffs rising from x=7..8, y=3 up to y=1 and drifting right
    puff_shapes = [
        (7, 3, "o", B_WHITE),
        (8, 3, "O", WHITE),
        (9, 2, "O", B_WHITE),
        (11, 2, "o", WHITE),
        (13, 1, "~", GRAY),
        (16, 1, ".", GRAY),
    ]
    # Shift puffs based on tick
    phase = tick % 6
    for idx, (bx, by, ch, col) in enumerate(puff_shapes):
        dx = (phase + idx) % 3
        dy = 0 if by <= 1 else -((phase + idx) // 4)
        px = bx + dx
        py = max(1, by + dy)
        if px < 22:
            c.put(px, py, ch, col)


def _draw_boiler_and_firebox(c: Canvas, tick: int) -> None:
    # Brass pressure dome & gauge on top of boiler
    needle = ("\\", "|", "/", "-")[tick % 4]
    c.text(11, 4, "╭───╮", B_YELLOW)
    c.text(11, 5, f"│ {needle} │", B_YELLOW)
    c.put(13, 5, needle, BOLD + B_RED)

    # Main riveted boiler body: x=3..18, y=6..12
    c.text(3, 6, "╔══╩══╩═╩═══╩══╗", B_YELLOW)
    c.text(3, 7, "║ ·  STEAM   · ║", YELLOW)
    c.text(3, 8, "║ ════════════ ║", B_YELLOW)
    c.text(3, 9, "║ ·  WORKS   · ║", YELLOW)
    c.text(3, 10, "╠══════════════╣", B_YELLOW)

    # Glowing firebox (y=11..12)
    flames_a = ["^", "*", "~", "^", "*", "^", "~", "*", "^", "*"]
    flames_b = ["*", "~", "^", "*", "^", "~", "*", "^", "*", "~"]
    c.put(3, 11, "║", B_YELLOW)
    c.put(18, 11, "║", B_YELLOW)
    c.text(4, 11, " ", "")
    c.text(17, 11, " ", "")
    for i in range(12):
        ch = flames_a[(i + tick) % len(flames_a)] if tick % 2 == 0 else flames_b[(i + tick) % len(flames_b)]
        col = B_RED if (i + tick) % 3 == 0 else (B_YELLOW if (i + tick) % 2 == 0 else RED)
        c.put(5 + i, 11, ch, BOLD + col)

    c.text(3, 12, "╚══╦════════╦══╝", B_YELLOW)
    c.text(6, 13, "╩", GRAY)
    c.text(15, 13, "╩", GRAY)


def _draw_piston_and_flywheel(c: Canvas, tick: int) -> None:
    # Angle for 8-step cycle
    step = tick % 8
    angle = (step / 8.0) * 2.0 * math.pi

    # Piston horizontal travel: -1, 0, +1, +2
    piston_offset = round(1.5 + 1.5 * math.cos(angle))  # 0..3

    # Steam pipe from boiler (x=19) into top of cylinder (x=22, y=8)
    c.text(19, 7, "═══╗", B_CYAN)

    # Cylinder box at x=20..26, y=8..10
    c.text(20, 8, "╔═╩═══╗", WHITE)
    c.text(22, 8, "╩", B_CYAN)
    c.text(20, 9, "║     ╪", WHITE)
    c.text(20, 10, "╚═════╝", WHITE)

    # Piston head inside cylinder
    head_x = 21 + min(2, piston_offset)
    c.text(head_x, 9, "██", B_YELLOW)

    # Connecting rod from piston head to flywheel crank
    # Flywheel center at (35, 9)
    cx, cy = 35, 9
    crank_x = cx + round(2 * math.cos(angle))
    crank_y = cy + round(1 * math.sin(angle))

    rod_start = head_x + 2
    for rx in range(rod_start, 26):
        c.put(rx, 9, "─", B_WHITE)
    c.put(26, 9, "╪", WHITE)
    rod_end = crank_x - (1 if crank_y != 9 else 0)
    for rx in range(27, rod_end):
        c.put(rx, 9, "═", B_WHITE)
    if crank_y < 9:
        c.put(max(27, crank_x - 1), 8, "╱", B_WHITE)
    elif crank_y > 9:
        c.put(max(27, crank_x - 1), 10, "╲", B_WHITE)

    # Flywheel 9x7 centered at (35, 9): x=31..39, y=6..12
    c.text(31, 6, "  ╭───╮  ", B_CYAN)
    c.text(31, 7, " ╱     ╲ ", B_CYAN)
    c.text(31, 8, "│       │", B_CYAN)
    c.text(31, 9, "│       │", B_CYAN)
    c.text(31, 10, "│       │", B_CYAN)
    c.text(31, 11, " ╲     ╱ ", B_CYAN)
    c.text(31, 12, "  ╰───╯  ", B_CYAN)

    # Rotating spokes
    if step % 2 == 0:
        # Cross spokes (+ orientation)
        c.put(cx, cy - 2, "│", CYAN)
        c.put(cx, cy - 1, "│", CYAN)
        c.put(cx, cy + 1, "│", CYAN)
        c.put(cx, cy + 2, "│", CYAN)
        c.text(cx - 3, cy, "───", CYAN)
        c.text(cx + 1, cy, "───", CYAN)
    else:
        # Diagonal spokes (x orientation)
        c.put(cx - 2, cy - 1, "╲", CYAN)
        c.put(cx + 2, cy - 1, "╱", CYAN)
        c.put(cx - 2, cy + 1, "╱", CYAN)
        c.put(cx + 2, cy + 1, "╲", CYAN)

    # Hub and crank pin
    c.put(cx, cy, "◎", BOLD + B_YELLOW)
    c.put(crank_x, crank_y, "●", BOLD + B_RED)

    # Drive belt from flywheel up to overhead pulley at x=35, y=2..6
    belt_chars = ("│", ":", "│", ":")
    b_ch_l = belt_chars[tick % 4]
    b_ch_r = belt_chars[(tick + 2) % 4]
    for by in range(3, 6):
        c.put(34, by, b_ch_l, YELLOW)
        c.put(36, by, b_ch_r, YELLOW)

    # Flywheel pedestal
    c.text(33, 13, "╔═╩═╗", GRAY)


def _draw_workshop_station(c: Canvas, tick: int) -> None:
    # Drive belt down from overhead pulley at x=49, y=2 to dynamo/gears at y=5
    belt_ch = ("│", ":", "│", ":")[tick % 4]
    for by in range(3, 5):
        c.put(48, by, belt_ch, YELLOW)
        c.put(50, by, belt_ch, YELLOW)

    # Workshop Dynamo & Power Meter (x=43..57, y=5..8)
    c.text(43, 5, "╔═[ DYNAMO ]══╗", B_GREEN)
    spark = ("⚡", "*", "+", "*")[tick % 4]
    # Use pure ASCII/box safe power indicator
    pulse = ("*", "+", "x", "+")[tick % 4]
    bar_len = 7 + (tick % 2)
    bar = "█" * bar_len + "░" * (8 - bar_len)
    c.text(43, 6, f"║ {pulse} ", B_GREEN)
    c.text(47, 6, bar, BOLD + B_YELLOW)
    c.text(55, 6, f" {pulse}║", B_GREEN)
    c.text(43, 7, "╚══════╦══════╝", B_GREEN)

    # Spinning gear driving the gift conveyor (centered at x=50, y=8..9)
    gear = ("☼", "✴", "+", "×")[tick % 4]
    c.text(49, 8, f"({gear})", BOLD + B_YELLOW)
    c.put(50, 9, "│", B_GREEN)

    # Gift Conveyor Belt (x=42..57, y=10..13)
    # Gifts move right along y=11, belt rollers at y=12
    c.text(42, 10, "  TOY CONVEYOR  ", BOLD + B_WHITE)

    gifts = [
        ("[■]", B_RED),
        ("[+]", B_GREEN),
        ("[♦]", B_CYAN),
        ("[★]", B_YELLOW),
    ]
    # Draw conveyor track at y=12
    belt_track = "═─" * 8
    shift = tick % 2
    c.text(42, 12, "(o)" + belt_track[shift : shift + 10] + "(o)", GRAY)
    c.text(43, 13, "╩", GRAY)
    c.text(55, 13, "╩", GRAY)

    # Place 3 moving gifts on the belt (x=43..55, y=11)
    for idx in range(3):
        gx = 42 + ((idx * 5 + tick) % 13)
        g_txt, g_col = gifts[(idx + tick // 13) % len(gifts)]
        if 42 <= gx <= 55:
            c.text(gx, 11, g_txt, BOLD + g_col)


def _draw_floor_and_status(c: Canvas, tick: int) -> None:
    # Workshop floor at y=14
    c.text(1, 14, "▓" * (WIDTH - 2), GRAY)

    # Subtle snow/holly or coal tender detail at y=15
    psi = 90 + round(4 * math.sin(tick * 0.5))
    rpm = 120 + round(6 * math.cos(tick * 0.5))
    toys = 40 + (tick % 10)
    status = f" STEAM:{psi:3d} PSI │ RPM:{rpm:3d} │ TOYS:{toys:2d}/m │ PWR:100% │ Ctrl+C "
    # Center or pad to 58 chars
    status = status[: WIDTH - 2].ljust(WIDTH - 2)
    c.text(1, 15, status, B_WHITE)

    # Festive footer ribbon at y=16
    ribbon = "  * North Pole Power Grid: ALL WORKBENCHES ONLINE *  "
    rx = (WIDTH - len(ribbon)) // 2
    c.text(rx, 16, ribbon, B_GREEN)
    c.put(rx + 2, 16, "*", BOLD + B_RED)
    c.put(rx + len(ribbon) - 3, 16, "*", BOLD + B_RED)


def render_frame(tick: int) -> list[str]:
    """Render one 60x18 frame for the given animation tick."""
    c = Canvas(WIDTH, HEIGHT)
    _draw_frame_border(c, tick)
    _draw_overhead_shaft_and_lights(c, tick)
    _draw_steam_and_stack(c, tick)
    _draw_boiler_and_firebox(c, tick)
    _draw_piston_and_flywheel(c, tick)
    _draw_workshop_station(c, tick)
    _draw_floor_and_status(c, tick)
    return c.render_lines()


def run_once(tick: int = 2) -> None:
    """Print a single 60x18 colored frame and exit."""
    lines = render_frame(tick)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 8.0) -> None:
    """Run the endless steam engine animation until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / max(1.0, fps)
    tick = 0

    try:
        # Hide cursor and clear screen
        sys.stdout.write("\033[?25l\033[2J")
        sys.stdout.flush()
        while not stop:
            lines = render_frame(tick)
            sys.stdout.write("\033[H" + "\n".join(lines))
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        # Restore cursor and reset colors cleanly
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()
        signal.signal(signal.SIGINT, old_handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A steam engine that powers Santa's workshop."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        run_once()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
