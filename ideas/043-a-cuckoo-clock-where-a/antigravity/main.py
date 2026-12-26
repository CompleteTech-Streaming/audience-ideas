"""A cuckoo clock where a tiny reindeer pops out every hour."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
CYAN = "\033[36m"
WHITE = "\033[37m"

BRIGHT_BLACK = "\033[90m"
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Deterministic snow pattern: (col, row_offset, char)
SNOWFLAKES = [
    (2, 0, "*"),
    (9, 1, "."),
    (5, 3, "*"),
    (12, 4, "·"),
    (1, 6, "."),
    (11, 8, "*"),
    (43, 0, "*"),
    (51, 1, "·"),
    (57, 2, "*"),
    (46, 3, "."),
    (54, 5, "*"),
    (41, 7, "·"),
    (58, 9, "."),
    (44, 11, "*"),
    (55, 13, "·"),
    (49, 15, "*"),
]


def visible_len(text: str) -> int:
    """Return the printable character length excluding ANSI escape codes."""
    return len(ANSI_RE.sub("", text))


def pad_line(text: str, width: int = WIDTH) -> str:
    """Pad or truncate a plain/colored line so visible width <= width."""
    vis = visible_len(text)
    if vis < width:
        return text + " " * (width - vis)
    return text


def color(text: str, code: str) -> str:
    """Wrap text in an ANSI color code and reset."""
    return f"{code}{text}{RESET}"


def clock_hands(minute: int, hour: int) -> tuple[str, str]:
    """Return (top_center, mid_row) characters for the 11-char clock face."""
    # Center of clock face is index 5 of 11: │9   X   3│
    # We show a simple 3-char hand indicator in the middle: │9  XYZ  3│
    if minute == 0:
        # Pointing straight up to XII (or down for 6, left for 9, right for 3)
        h12 = hour % 12
        if h12 == 3:
            return "  ●─ ", "│9   ●─  3│"
        if h12 == 6:
            return "  │  ", "│9   ▼   3│"
        if h12 == 9:
            return " ─●  ", "│9  ─●   3│"
        return "  ▲  ", "│9   ▲   3│"
    if minute < 15:
        return "  /  ", "│9   ●/  3│"
    if minute < 30:
        return "  ─  ", "│9   ●─  3│"
    if minute < 45:
        return "  │  ", "│9   ▼   3│"
    return "  \\  ", "│9  \\●   3│"


def build_sky_grid(tick: int) -> list[list[str]]:
    """Create a 60x18 blank grid populated with falling snow and a pine tree."""
    grid = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]

    # Falling snow
    for col, row_off, ch in SNOWFLAKES:
        r = (row_off + tick // 2) % (HEIGHT - 1)
        # Skip columns inside the chalet footprint (rows 1..16, cols 15..39)
        if 1 <= r <= 16 and 14 <= col <= 40:
            continue
        grid[r][col] = ch

    # Tiny snow-dusted pine tree on the left (cols 3..11, rows 11..16)
    tree = [
        (7, 11, "*"),
        (6, 12, "/"), (7, 12, "^"), (8, 12, "\\"),
        (5, 13, "/"), (6, 13, "*"), (7, 13, " "), (8, 13, "*"), (9, 13, "\\"),
        (4, 14, "/"), (5, 14, "_"), (6, 14, "_"), (7, 14, "_"), (8, 14, "_"), (9, 14, "_"), (10, 14, "\\"),
        (3, 15, "/"), (4, 15, "_"), (5, 15, "_"), (6, 15, "_"), (7, 15, "|"), (8, 15, "_"), (9, 15, "_"), (10, 15, "_"), (11, 15, "\\"),
        (7, 16, "|"),
    ]
    for c, r, ch in tree:
        grid[r][c] = ch

    return grid


def colorize_snow_and_tree(line_chars: list[str], row: int, tick: int) -> str:
    """Colorize background snow and left pine tree for a given row."""
    out: list[str] = []
    for col, ch in enumerate(line_chars):
        if ch == " ":
            out.append(" ")
        elif row == 11 and col == 7 and ch == "*":
            out.append(color("*", BOLD + BRIGHT_YELLOW))
        elif 12 <= row <= 15 and 3 <= col <= 11:
            if ch == "*":
                c = BRIGHT_RED if (tick + col) % 2 == 0 else BRIGHT_CYAN
                out.append(color("*", BOLD + c))
            elif ch == "|":
                out.append(color("|", YELLOW))
            else:
                out.append(color(ch, GREEN))
        elif row == 16 and col == 7 and ch == "|":
            out.append(color("|", YELLOW))
        else:
            c = BRIGHT_WHITE if ch == "*" else BRIGHT_CYAN
            out.append(color(ch, c))
    return "".join(out)


def render_frame(hour: int, minute: int, tick: int, pop_out: bool) -> list[str]:
    """Render a 60x18 frame of the reindeer cuckoo clock."""
    grid = build_sky_grid(tick)

    # Chalet is centered at cols 17..37 (21 chars wide)
    # Roof overhangs cols 15..39 (25 chars wide)
    # Let's build each row by composing left background, center piece, right background.
    lines: list[str] = []

    # Fairy light colors alternating on tick
    light_a = BRIGHT_RED if tick % 2 == 0 else BRIGHT_GREEN
    light_b = BRIGHT_YELLOW if tick % 2 == 0 else BRIGHT_CYAN
    nose_color = BOLD + BRIGHT_RED if (tick % 2 == 0 or not pop_out) else BOLD + RED

    # Pendulum position: -1 (left), 0 (center), +1 (right)
    swing_cycle = [0, 1, 0, -1]
    swing = swing_cycle[(tick // 2) % 4]

    # Clock hands
    _, clock_mid = clock_hands(minute, hour)
    clock_mid_colored = (
        color("│", BRIGHT_YELLOW)
        + color("9", BRIGHT_WHITE)
        + clock_mid[2:5]
        + color(clock_mid[5], BOLD + BRIGHT_CYAN)
        + clock_mid[6:9]
        + color("3", BRIGHT_WHITE)
        + color("│", BRIGHT_YELLOW)
    )

    time_str = f"{hour:02d}:{minute:02d}"

    # Speech bubble on the right when pop_out is True (rows 5..8, cols 41..58)
    bubble_rows: dict[int, str] = {}
    if pop_out:
        note1 = "♪" if tick % 2 == 0 else "♫"
        note2 = "♫" if tick % 2 == 0 else "♪"
        bubble_rows[5] = color("╭───────────────╮", BRIGHT_CYAN)
        bubble_rows[6] = (
            color("│", BRIGHT_CYAN)
            + color(f" {note1} HOOF! {time_str} ", BOLD + BRIGHT_YELLOW)
            + color("│", BRIGHT_CYAN)
        )
        bubble_rows[7] = (
            color("◄", BRIGHT_CYAN)
            + color(f"  Jingle! {note2}    ", BRIGHT_WHITE)
            + color("│", BRIGHT_CYAN)
        )
        bubble_rows[8] = color("╰───────────────╯", BRIGHT_CYAN)
    else:
        bubble_rows[6] = color(f"  Time: {time_str}   ", BRIGHT_WHITE)
        tick_word = "  Tick...        " if (tick // 2) % 2 == 0 else "  ...Tock        "
        bubble_rows[7] = color(tick_word, BRIGHT_BLACK)

    for r in range(HEIGHT):
        left_bg = colorize_snow_and_tree(grid[r][:15], r, tick)
        right_start = 40
        right_bg = colorize_snow_and_tree(grid[r][right_start:], r, tick)

        if r == 0:
            center = colorize_snow_and_tree(grid[r][15:40], r, tick)
        elif r == 1:
            center = "           " + color("/\\", BRIGHT_WHITE) + "            "
        elif r == 2:
            center = (
                "         "
                + color("/", BRIGHT_WHITE)
                + " "
                + color("**", BOLD + BRIGHT_YELLOW)
                + " "
                + color("\\", BRIGHT_WHITE)
                + "          "
            )
        elif r == 3:
            center = (
                "       "
                + color("/", BRIGHT_WHITE)
                + "   "
                + color("**", BOLD + BRIGHT_YELLOW)
                + "   "
                + color("\\", BRIGHT_WHITE)
                + "        "
            )
        elif r == 4:
            eaves = (
                color("___/", BRIGHT_WHITE)
                + color("o", BOLD + light_a)
                + color("*", BOLD + light_b)
                + color("o", BOLD + light_a)
                + color("*", BOLD + light_b)
                + color("o", BOLD + light_a)
                + color("*", BOLD + light_b)
                + color("o", BOLD + light_a)
                + color("*", BOLD + light_b)
                + color("o", BOLD + light_a)
                + color("*", BOLD + light_b)
                + color("o", BOLD + light_a)
                + color("\\___", BRIGHT_WHITE)
            )
            center = "   " + eaves + "   "
        elif r == 5:
            if pop_out:
                mid = (
                    color("║", YELLOW)
                    + "   "
                    + color("/|", YELLOW)
                    + color("╔═══════╗", BRIGHT_YELLOW)
                    + color("|\\", YELLOW)
                    + "   "
                    + color("║", YELLOW)
                )
            else:
                mid = (
                    color("║", YELLOW)
                    + "     "
                    + color("╔═══╦═══╗", BRIGHT_YELLOW)
                    + "     "
                    + color("║", YELLOW)
                )
            center = "  " + mid + "  "
        elif r == 6:
            if pop_out:
                mid = (
                    color("║", YELLOW)
                    + "   "
                    + color("\\|", YELLOW)
                    + color("║", BRIGHT_YELLOW)
                    + " "
                    + color("\\_/\\_/", BRIGHT_YELLOW)
                    + color("║", BRIGHT_YELLOW)
                    + color("|/", YELLOW)
                    + "   "
                    + color("║", YELLOW)
                )
            else:
                mid = (
                    color("║", YELLOW)
                    + "     "
                    + color("║", BRIGHT_YELLOW)
                    + color("░░░", YELLOW)
                    + color("║", BRIGHT_YELLOW)
                    + color("░░░", YELLOW)
                    + color("║", BRIGHT_YELLOW)
                    + "     "
                    + color("║", YELLOW)
                )
            center = "  " + mid + "  "
        elif r == 7:
            if pop_out:
                mid = (
                    color("║", YELLOW)
                    + "    "
                    + color("|", YELLOW)
                    + color("║", BRIGHT_YELLOW)
                    + " "
                    + color("(", YELLOW)
                    + color("•", BRIGHT_WHITE)
                    + " "
                    + color("•", BRIGHT_WHITE)
                    + color(")", YELLOW)
                    + " "
                    + color("║", BRIGHT_YELLOW)
                    + color("|", YELLOW)
                    + "    "
                    + color("║", YELLOW)
                )
            else:
                mid = (
                    color("║", YELLOW)
                    + "     "
                    + color("║", BRIGHT_YELLOW)
                    + color("░░░", YELLOW)
                    + color("║", BRIGHT_YELLOW)
                    + color("░░░", YELLOW)
                    + color("║", BRIGHT_YELLOW)
                    + "     "
                    + color("║", YELLOW)
                )
            center = "  " + mid + "  "
        elif r == 8:
            if pop_out:
                mid = (
                    color("║", YELLOW)
                    + "    "
                    + color("|", YELLOW)
                    + color("╚══", BRIGHT_YELLOW)
                    + color("(", YELLOW)
                    + color("●", nose_color)
                    + color(")", YELLOW)
                    + color("══╝", BRIGHT_YELLOW)
                    + color("|", YELLOW)
                    + "    "
                    + color("║", YELLOW)
                )
            else:
                mid = (
                    color("║", YELLOW)
                    + "     "
                    + color("╚═══╩═══╝", BRIGHT_YELLOW)
                    + "     "
                    + color("║", YELLOW)
                )
            center = "  " + mid + "  "
        elif r == 9:
            mid = (
                color("║", YELLOW)
                + "    "
                + color("╭───", BRIGHT_YELLOW)
                + color("XII", BOLD + BRIGHT_WHITE)
                + color("───╮", BRIGHT_YELLOW)
                + "    "
                + color("║", YELLOW)
            )
            center = "  " + mid + "  "
        elif r == 10:
            mid = color("║", YELLOW) + "    " + clock_mid_colored + "    " + color("║", YELLOW)
            center = "  " + mid + "  "
        elif r == 11:
            mid = (
                color("║", YELLOW)
                + "    "
                + color("╰────", BRIGHT_YELLOW)
                + color("6", BRIGHT_WHITE)
                + color("────╯", BRIGHT_YELLOW)
                + "    "
                + color("║", YELLOW)
            )
            center = "  " + mid + "  "
        elif r == 12:
            mid = color("╚═══════════════════╝", YELLOW)
            center = "  " + mid + "  "
        elif r == 13:
            rod = "/" if swing == -1 else ("\\" if swing == 1 else "│")
            mid = (
                "    "
                + color("│", BRIGHT_BLACK)
                + "     "
                + color(rod, BRIGHT_YELLOW)
                + "     "
                + color("│", BRIGHT_BLACK)
                + "    "
            )
            center = "  " + mid + "  "
        elif r == 14:
            if swing == -1:
                pend = color("●", BOLD + BRIGHT_YELLOW) + "  "
                pad_l, pad_r = "   ", "    "
            elif swing == 1:
                pend = "  " + color("●", BOLD + BRIGHT_YELLOW)
                pad_l, pad_r = "    ", "   "
            else:
                pend = " " + color("●", BOLD + BRIGHT_YELLOW) + " "
                pad_l, pad_r = "    ", "    "
            mid = (
                "   "
                + color("╱╲", YELLOW)
                + pad_l
                + pend
                + pad_r
                + color("╱╲", YELLOW)
                + "   "
            )
            center = "  " + mid + "  "
        elif r == 15:
            mid = (
                "   "
                + color("╲╱", YELLOW)
                + "           "
                + color("╲╱", YELLOW)
                + "   "
            )
            center = "  " + mid + "  "
        elif r == 16:
            snow_ground = (
                color(" ~~~~  ", BRIGHT_WHITE)
                + color("|", YELLOW)
                + color("  ~~~~~  *  ~~~  *  ~~~~~  *  ~~~~~~~  ", BRIGHT_WHITE)
            )
            lines.append(pad_line(snow_ground, WIDTH))
            continue
        else:  # r == 17
            status = (
                color(" ❄ ", BRIGHT_CYAN)
                + color("REINDEER CUCKOO CLOCK", BOLD + BRIGHT_WHITE)
                + color(" ❄ ", BRIGHT_CYAN)
                + color(f"[{time_str}]", BOLD + BRIGHT_YELLOW)
                + "  "
                + color("Ctrl+C to quit", BRIGHT_BLACK)
            )
            lines.append(pad_line(status, WIDTH))
            continue

        if r in bubble_rows:
            right_bg = " " + bubble_rows[r] + "  "

        line = left_bg + center + right_bg
        lines.append(pad_line(line, WIDTH))

    return lines


def print_once() -> None:
    """Print one finished picture at 12:00 with the reindeer popped out."""
    lines = render_frame(hour=12, minute=0, tick=0, pop_out=True)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the endless cuckoo clock animation until Ctrl+C."""
    stop = False

    def _handle_sig(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    hour = 11
    minute = 50
    tick = 0
    pop_frames_left = 0

    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while not stop:
            pop_out = pop_frames_left > 0
            lines = render_frame(hour=hour, minute=minute, tick=tick, pop_out=pop_out)
            sys.stdout.write("\033[H" + "\n".join(lines) + "\n")
            sys.stdout.flush()

            time.sleep(0.14)
            tick += 1

            if pop_frames_left > 0:
                pop_frames_left -= 1
            elif tick % 2 == 0:
                minute += 5
                if minute >= 60:
                    minute = 0
                    hour = (hour % 12) + 1
                    pop_frames_left = 24
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h" + RESET + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the reindeer cuckoo clock."""
    parser = argparse.ArgumentParser(
        description="A cuckoo clock where a tiny reindeer pops out every hour."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print_once()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
