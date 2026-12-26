#!/usr/bin/env python3
"""Door 13: A sled race between a fox and a hare (60x18 terminal animation)."""

from __future__ import annotations

import argparse
import random
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
INNER_WIDTH = WIDTH - 2  # 58 chars inside the left/right box borders
FINISH_COL = 49  # Inner column (0-based) for the finish line

# ANSI color helpers
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

WHITE = "\033[97m"
CYAN = "\033[96m"
BLUE = "\033[94m"
DARK_BLUE = "\033[34m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
GRAY = "\033[90m"
ORANGE = "\033[38;5;208m"  # Widely supported 256-color orange for the fox

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def make_canvas() -> list[list[tuple[str, str]]]:
    """Create a blank WIDTH x HEIGHT canvas of (char, color) cells."""
    return [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]


def put_text(
    canvas: list[list[tuple[str, str]]],
    row: int,
    col: int,
    text: str,
    color: str = "",
) -> None:
    """Draw plain text onto the canvas, clipping to bounds."""
    if not (0 <= row < HEIGHT):
        return
    for i, ch in enumerate(text):
        c = col + i
        if 0 <= c < WIDTH:
            canvas[row][c] = (ch, color)


def render_canvas(canvas: list[list[tuple[str, str]]]) -> str:
    """Convert canvas to an ANSI-colored string of HEIGHT lines."""
    lines: list[str] = []
    for row in canvas:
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


def draw_border_and_header(
    canvas: list[list[tuple[str, str]]],
    status_text: str,
) -> None:
    """Draw the 60x18 box frame, title header, and bottom status bar."""
    title = "[ Door 13: Fox vs Hare Sled Race ]"
    top_fill = WIDTH - 4 - len(title)
    top_line = "╔══" + title + ("═" * max(0, top_fill)) + "╗"
    put_text(canvas, 0, 0, top_line[:WIDTH], CYAN + BOLD)

    for r in range(1, HEIGHT - 1):
        put_text(canvas, r, 0, "║", CYAN)
        put_text(canvas, r, WIDTH - 1, "║", CYAN)

    # Color the title accents
    put_text(canvas, 0, 5, "Door 13:", YELLOW + BOLD)
    put_text(canvas, 0, 14, "Fox", ORANGE + BOLD)
    put_text(canvas, 0, 21, "Hare", WHITE + BOLD)

    footer_inner = f" {status_text} "
    if len(footer_inner) > WIDTH - 4:
        footer_inner = footer_inner[: WIDTH - 4]
    foot_fill = WIDTH - 4 - len(footer_inner)
    bottom_line = "╚══" + footer_inner + ("═" * max(0, foot_fill)) + "╝"
    put_text(canvas, HEIGHT - 1, 0, bottom_line[:WIDTH], CYAN + BOLD)
    put_text(canvas, HEIGHT - 1, 4, status_text[: WIDTH - 6], WHITE)


def draw_sky_and_trees(
    canvas: list[list[tuple[str, str]]],
    tick: int,
) -> None:
    """Draw twinkling stars, Christmas star, snowy peaks, and pine trees."""
    stars = [
        (1, 5, "*"),
        (1, 13, "."),
        (1, 28, "+"),
        (1, 36, "*"),
        (1, 45, "."),
        (1, 54, "*"),
        (2, 9, "."),
        (2, 32, "*"),
        (2, 50, "+"),
    ]
    for r, c, ch in stars:
        twinkle = (tick + r + c) % 5 == 0
        color = WHITE + BOLD if twinkle else BLUE
        put_text(canvas, r, c, ch, color)

    # Shining Christmas North Star
    put_text(canvas, 1, 20, "|", YELLOW)
    put_text(canvas, 2, 18, "--*--", YELLOW + BOLD)
    put_text(canvas, 3, 20, "|", YELLOW)

    # Distant snow peaks (placed between trees)
    peaks = [
        (2, 2, "/\\"),
        (2, 25, "/\\"),
        (2, 41, "/\\"),
    ]
    for r, c, txt in peaks:
        put_text(canvas, r, c, txt, WHITE)

    # Pine trees across rows 3-5
    tree_cols = [5, 12, 27, 36]
    for idx, tc in enumerate(tree_cols):
        tree_color = BRIGHT_GREEN if idx % 2 == 0 else GREEN
        put_text(canvas, 3, tc + 1, "/\\", WHITE)  # Snow-dusted tip
        put_text(canvas, 4, tc, "/__\\", tree_color)
        put_text(canvas, 5, tc + 1, "||", GRAY)

    # Finish banner on row 5 above the checkered pole
    put_text(canvas, 5, FINISH_COL - 2, "[FINISH]", RED + BOLD)


def draw_track(
    canvas: list[list[tuple[str, str]]],
    tick: int,
) -> None:
    """Draw snowy banks, lane divider, and checkered finish line."""
    ridge = "~" * INNER_WIDTH
    put_text(canvas, 6, 1, ridge, WHITE)
    put_text(canvas, 16, 1, ridge, WHITE)

    # Dashed lane divider on row 11
    offset = tick % 2
    divider = "".join("-" if (i + offset) % 2 == 0 else " " for i in range(INNER_WIDTH))
    put_text(canvas, 11, 1, divider, GRAY)

    # Checkered finish line from row 6 to 16
    for r in range(6, 17):
        check = "▓░" if r % 2 == 0 else "░▓"
        col = FINISH_COL + 1
        put_text(canvas, r, col, "|", RED + BOLD)
        put_text(canvas, r, col + 1, check[0], WHITE + BOLD)
        put_text(canvas, r, col + 2, check[1], RED)


def draw_fox(
    canvas: list[list[tuple[str, str]]],
    x: int,
    tick: int,
    moving: bool = True,
) -> None:
    """Draw the fox on its sled at inner column x (rows 8-10)."""
    base_row = 8
    col = 1 + x

    # Snow spray behind sled when moving
    if moving and x >= 3:
        spray = "*~" if tick % 2 == 0 else "~*"
        put_text(canvas, base_row + 2, col - 2, spray, WHITE)

    # Row 0: bushy tail tip + pointy ears
    put_text(canvas, base_row, col + 1, "~", WHITE + BOLD)
    put_text(canvas, base_row, col + 4, "/\\_/\\", ORANGE + BOLD)

    # Row 1: tail, body, face
    put_text(canvas, base_row + 1, col, "~=", ORANGE)
    put_text(canvas, base_row + 1, col + 2, "(", ORANGE + BOLD)
    put_text(canvas, base_row + 1, col + 3, " ^w^", WHITE)
    put_text(canvas, base_row + 1, col + 7, ")>", ORANGE + BOLD)

    # Row 2: red/wood sled
    put_text(canvas, base_row + 2, col + 2, "\\_____\\_/", RED + BOLD)


def draw_hare(
    canvas: list[list[tuple[str, str]]],
    x: int,
    tick: int,
    moving: bool = True,
) -> None:
    """Draw the hare on its sled at inner column x (rows 13-15)."""
    base_row = 13
    col = 1 + x

    # Snow spray behind sled when moving
    if moving and x >= 3:
        spray = "~*" if tick % 2 == 0 else "*~"
        put_text(canvas, base_row + 2, col - 2, spray, CYAN)

    # Row 0: tall hare ears
    put_text(canvas, base_row, col + 4, "(\\_/)", WHITE + BOLD)

    # Row 1: cotton tail, body, face
    put_text(canvas, base_row + 1, col + 2, "o", WHITE + BOLD)
    put_text(canvas, base_row + 1, col + 3, "( ^.^)>", WHITE)

    # Row 2: blue/silver sled
    put_text(canvas, base_row + 2, col + 3, "\\_____\\_/", CYAN + BOLD)


def draw_snowfall(
    canvas: list[list[tuple[str, str]]],
    flakes: list[tuple[int, int, str]],
) -> None:
    """Overlay falling snowflakes onto empty sky/track cells."""
    for r, c, ch in flakes:
        if 1 <= r < HEIGHT - 1 and 1 <= c < WIDTH - 1:
            existing_ch, _ = canvas[r][c]
            if existing_ch == " ":
                put_text(canvas, r, c, ch, WHITE)


def draw_winner_banner(
    canvas: list[list[tuple[str, str]]],
    winner: str,
    tick: int,
) -> None:
    """Draw a festive winner banner and confetti sparkles."""
    if winner == "Fox":
        msg = " * FOX WINS THE SLED RACE! * "
        color = ORANGE + BOLD
    elif winner == "Hare":
        msg = " * HARE WINS THE SLED RACE! * "
        color = WHITE + BOLD
    else:
        msg = " * PHOTO FINISH TIE! * "
        color = YELLOW + BOLD

    col = (WIDTH - len(msg)) // 2
    put_text(canvas, 7, col, msg, color)

    confetti = [(6, 15), (7, 10), (7, 48), (12, 18), (12, 42)]
    for idx, (r, c) in enumerate(confetti):
        ch = "*" if (tick + idx) % 2 == 0 else "+"
        ccol = YELLOW + BOLD if idx % 2 == 0 else RED + BOLD
        if 1 <= r < HEIGHT - 1 and 1 <= c < WIDTH - 1:
            if canvas[r][c][0] == " ":
                put_text(canvas, r, c, ch, ccol)


def build_frame(
    fox_x: int,
    hare_x: int,
    tick: int,
    flakes: list[tuple[int, int, str]],
    winner: str | None = None,
    race_num: int = 1,
) -> str:
    """Assemble and render a complete 60x18 frame."""
    canvas = make_canvas()

    fox_pct = min(100, int((fox_x / max(1, FINISH_COL - 9)) * 100))
    hare_pct = min(100, int((hare_x / max(1, FINISH_COL - 9)) * 100))

    if winner:
        status = f"Race #{race_num} | {winner} wins! | Ctrl+C to quit"
    else:
        status = f"Race #{race_num} | Fox {fox_pct:3d}% | Hare {hare_pct:3d}% | Ctrl+C"

    draw_border_and_header(canvas, status)
    draw_sky_and_trees(canvas, tick)
    draw_track(canvas, tick)
    draw_fox(canvas, fox_x, tick, moving=True)
    draw_hare(canvas, hare_x, tick, moving=True)
    draw_snowfall(canvas, flakes)

    if winner:
        draw_winner_banner(canvas, winner, tick)

    return render_canvas(canvas)


def render_once() -> str:
    """Return one finished 60x18 picture in colour for --once."""
    flakes = [
        (2, 4, "*"),
        (3, 22, "."),
        (4, 42, "*"),
        (7, 8, "*"),
        (8, 30, "."),
        (9, 55, "*"),
        (12, 12, "*"),
        (13, 33, "."),
        (14, 56, "*"),
        (15, 22, "."),
    ]
    # Photo-finish climax: Fox just reaches the finish line ahead of Hare
    return build_frame(
        fox_x=FINISH_COL - 10,
        hare_x=FINISH_COL - 14,
        tick=4,
        flakes=flakes,
        winner="Fox",
        race_num=1,
    )


def run_animation(fps: float = 12.0) -> None:
    """Run the continuous sled race animation until Ctrl+C."""
    rng = random.Random()
    flakes: list[tuple[int, int, str]] = [
        (rng.randint(1, HEIGHT - 2), rng.randint(1, WIDTH - 2), rng.choice(["*", "."]))
        for _ in range(18)
    ]

    fox_pos = 1.0
    hare_pos = 1.0
    finish_x = float(FINISH_COL - 9)
    race_num = 1
    tick = 0
    winner: str | None = None
    celebrate_ticks = 0
    frame_delay = 1.0 / fps

    # Hide cursor and clear screen
    sys.stdout.write("\033[?25l\033[2J\033[H")
    sys.stdout.flush()

    try:
        while True:
            frame = build_frame(
                fox_x=int(fox_pos),
                hare_x=int(hare_pos),
                tick=tick,
                flakes=flakes,
                winner=winner,
                race_num=race_num,
            )
            sys.stdout.write("\033[H" + frame)
            sys.stdout.flush()

            # Drift snowflakes down and slightly left
            new_flakes: list[tuple[int, int, str]] = []
            for r, c, ch in flakes:
                nr = r + 1
                nc = c - (1 if tick % 2 == 0 else 0)
                if nr >= HEIGHT - 1:
                    nr = 1
                    nc = rng.randint(1, WIDTH - 2)
                elif nc <= 1:
                    nc = WIDTH - 2
                new_flakes.append((nr, nc, ch))
            flakes = new_flakes

            if winner is None:
                fox_pos += rng.uniform(0.35, 1.15)
                hare_pos += rng.uniform(0.35, 1.15)
                if fox_pos >= finish_x and hare_pos >= finish_x:
                    winner = "Fox" if fox_pos >= hare_pos else "Hare"
                    celebrate_ticks = int(fps * 2.5)
                elif fox_pos >= finish_x:
                    fox_pos = finish_x
                    winner = "Fox"
                    celebrate_ticks = int(fps * 2.5)
                elif hare_pos >= finish_x:
                    hare_pos = finish_x
                    winner = "Hare"
                    celebrate_ticks = int(fps * 2.5)
            else:
                celebrate_ticks -= 1
                if celebrate_ticks <= 0:
                    fox_pos = 1.0
                    hare_pos = 1.0
                    winner = None
                    race_num += 1

            tick += 1
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Door 13: A sled race between a fox and a hare."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the sled race program."""
    signal.signal(signal.SIGINT, signal.default_int_handler)
    args = parse_args(argv)
    if args.once:
        print(render_once())
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
