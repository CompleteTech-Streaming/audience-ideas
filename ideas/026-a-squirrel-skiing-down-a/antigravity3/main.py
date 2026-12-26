"""A squirrel skiing down a snowy Christmas rooftop (60x18 terminal animation)."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI colour helpers
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

NIGHT_BLUE = "\x1b[38;5;24m"
STAR_GOLD = "\x1b[38;5;220m"
MOON_YELLOW = "\x1b[38;5;229m"
SNOW_WHITE = "\x1b[97m"
ICE_CYAN = "\x1b[96m"
ROOF_SLATE = "\x1b[38;5;240m"
WALL_BRICK = "\x1b[38;5;130m"
CHIMNEY_RED = "\x1b[38;5;124m"
SMOKE_GRAY = "\x1b[38;5;250m"
WINDOW_GLOW = "\x1b[38;5;221m"
PINE_GREEN = "\x1b[38;5;34m"
TRUNK_BROWN = "\x1b[38;5;94m"
SQUIRREL_FUR = "\x1b[38;5;208m"
SQUIRREL_TAIL = "\x1b[38;5;166m"
SCARF_RED = "\x1b[91m"
SKI_BLUE = "\x1b[38;5;39m"
LIGHT_COLORS = ("\x1b[91m", "\x1b[92m", "\x1b[93m", "\x1b[96m")


def roof_y(x: int) -> int:
    """Return the snow surface row for column x on the sloping rooftop."""
    # Slope starts at (x=0, y=5) and descends to (x=54, y=15)
    # Includes a small snow ramp around x=26..30
    base = 5.0 + (x / 54.0) * 10.0
    if 24 <= x <= 30:
        ramp = math.sin(((x - 24) / 6.0) * math.pi) * 0.9
        base -= ramp
    return min(15, max(4, round(base)))


def squirrel_pose(frame: int) -> tuple[int, int, bool, int]:
    """Compute (x, y, airborne, phase) for the skiing squirrel."""
    cycle = 44
    t = frame % cycle
    x = 5 + int((t / (cycle - 1)) * 45)
    ground_y = roof_y(x)
    # Catch air right after the snow ramp (x around 29..37)
    airborne = 29 <= x <= 38
    jump_offset = 0
    if airborne:
        arc = math.sin(((x - 29) / 9.0) * math.pi)
        jump_offset = round(arc * 2.4)
    y = ground_y - jump_offset
    return x, y, airborne, t


def build_grid() -> list[list[tuple[str, str]]]:
    """Create a blank WIDTH x HEIGHT canvas of (char, ansi_color) cells."""
    return [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]


def put(
    grid: list[list[tuple[str, str]]],
    x: int,
    y: int,
    ch: str,
    color: str = "",
) -> None:
    """Safely place a single-width character on the grid."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT and ch:
        grid[y][x] = (ch[0], color)


def put_text(
    grid: list[list[tuple[str, str]]],
    x: int,
    y: int,
    text: str,
    color: str = "",
) -> None:
    """Safely place a string horizontally on the grid."""
    for i, ch in enumerate(text):
        put(grid, x + i, y, ch, color)


def draw_sky(grid: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw stars, crescent moon, and drifting snowflakes."""
    stars = [
        (3, 1), (11, 2), (19, 0), (27, 1), (34, 2),
        (42, 0), (47, 2), (56, 1), (22, 3), (38, 1),
    ]
    for idx, (sx, sy) in enumerate(stars):
        twinkle = (frame + idx * 3) % 8 < 5
        ch = "*" if twinkle else "."
        col = STAR_GOLD if twinkle else NIGHT_BLUE
        put(grid, sx, sy, ch, col)

    # Crescent moon in upper right
    put_text(grid, 52, 1, ".-.", MOON_YELLOW)
    put_text(grid, 51, 2, "( (", MOON_YELLOW)
    put_text(grid, 52, 3, "`-'", MOON_YELLOW)

    # Falling snow particles
    snow_seeds = [
        (6, 0), (14, 3), (24, 1), (31, 4), (40, 2),
        (49, 4), (58, 0), (17, 2), (44, 3), (2, 2),
    ]
    for idx, (bx, by) in enumerate(snow_seeds):
        sx = (bx + (frame // 2) + (idx % 3)) % WIDTH
        sy = (by + frame) % 15
        if grid[sy][sx][0] == " ":
            ch = "*" if idx % 2 == 0 else "."
            put(grid, sx, sy, ch, SNOW_WHITE)


def draw_house_and_roof(grid: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw the cozy house, chimney with smoke, snowy roof, lights, and pine tree."""
    # House interior & brick wall beneath the roof slope
    for x in range(0, 52):
        ry = roof_y(x)
        # Wall below eaves (overwrite any background snowflakes)
        for wy in range(ry + 2, HEIGHT - 1):
            ch = "░" if (x + wy) % 2 == 0 else " "
            put(grid, x, wy, ch, WALL_BRICK)
        # Roof eaves & shingle line
        put(grid, x, ry + 1, "▀", ROOF_SLATE)
        # Festive blinking Christmas lights under the eaves
        if x % 4 == 2 and ry + 2 < HEIGHT - 1:
            light_col = LIGHT_COLORS[(x // 4 + frame // 3) % len(LIGHT_COLORS)]
            put(grid, x, ry + 2, "o", light_col)

    # Cozy lit window on the house wall
    win_x, win_y = 14, 12
    put_text(grid, win_x, win_y, "┌──┬──┐", WINDOW_GLOW)
    put_text(grid, win_x, win_y + 1, "│▒▒│▒▒│", WINDOW_GLOW)
    put_text(grid, win_x, win_y + 2, "├──┼──┤", WINDOW_GLOW)
    put_text(grid, win_x, win_y + 3, "│▒▒│▒▒│", WINDOW_GLOW)
    put_text(grid, win_x, win_y + 4, "└─────┘", WINDOW_GLOW)

    # Thick snow layer on the roof slope
    for x in range(0, 55):
        ry = roof_y(x)
        put(grid, x, ry, "▄", SNOW_WHITE)
        if x > 0 and roof_y(x - 1) < ry:
            put(grid, x, ry, "╲", ICE_CYAN)

    # Chimney on upper-left roof (x=8..11), drawn over the back edge of the roof
    chim_top = roof_y(9) - 3
    put_text(grid, 8, chim_top, "┌──┐", SNOW_WHITE)
    put_text(grid, 8, chim_top + 1, "│▓▓│", CHIMNEY_RED)
    put_text(grid, 8, chim_top + 2, "│▓▓│", CHIMNEY_RED)

    # Rising chimney smoke
    for i in range(3):
        sy = chim_top - 1 - i
        sx = 9 + ((frame // 2 + i) % 3)
        if 0 <= sy < HEIGHT:
            smoke_ch = ("o", "O", ".")[(frame + i) % 3]
            put(grid, sx, sy, smoke_ch, SMOKE_GRAY)

    # Snowdrift landing zone & symmetric Christmas pine tree on the right
    put_text(grid, 55, 10, "*", STAR_GOLD)
    put_text(grid, 54, 11, "/ \\", PINE_GREEN)
    put_text(grid, 53, 12, "/o *\\", PINE_GREEN)
    put(grid, 54, 12, "o", SCARF_RED)
    put(grid, 56, 12, "*", STAR_GOLD)
    put_text(grid, 52, 13, "/*_o_*\\", PINE_GREEN)
    put(grid, 53, 13, "*", LIGHT_COLORS[3])
    put(grid, 55, 13, "o", SCARF_RED)
    put(grid, 57, 13, "*", STAR_GOLD)
    put_text(grid, 55, 14, "│", TRUNK_BROWN)
    put_text(grid, 52, 15, "▄▄▄▄▄▄▄▄", SNOW_WHITE)
    put_text(grid, 50, 16, "▄▄████████", SNOW_WHITE)


def draw_squirrel(grid: list[list[tuple[str, str]]], frame: int) -> None:
    """Draw the skiing squirrel, scarf, skis, and snow spray."""
    sx, sy, airborne, _ = squirrel_pose(frame)

    # Snow spray behind the skis when on the roof
    if not airborne:
        for i in range(1, 5):
            px = sx - i - 1
            py = roof_y(px) - (i % 2)
            if 0 <= px < WIDTH:
                spray_ch = ("*", "'", ".", "`")[(frame + i) % 4]
                put(grid, px, py, spray_ch, ICE_CYAN if i % 2 else SNOW_WHITE)
    else:
        #Cheerful airborne sparkle & arc
        put_text(grid, sx - 2, max(0, sy - 4), "Whee!", STAR_GOLD)

    # Squirrel sprite (anchored so skis sit at (sx, sy))
    # Row sy - 3: ears & tail tip
    put(grid, sx - 2, sy - 3, "(", SQUIRREL_TAIL)
    put(grid, sx + 1, sy - 3, "^", SQUIRREL_FUR)
    put(grid, sx + 2, sy - 3, "^", SQUIRREL_FUR)

    # Row sy - 2: bushy tail, scarf, face
    put(grid, sx - 3, sy - 2, "{", SQUIRREL_TAIL)
    put(grid, sx - 2, sy - 2, "~", SQUIRREL_TAIL)
    put(grid, sx - 1, sy - 2, "~", SCARF_RED)
    put(grid, sx, sy - 2, "(", SQUIRREL_FUR)
    put(grid, sx + 1, sy - 2, "o", SNOW_WHITE)
    put(grid, sx + 2, sy - 2, ">", SQUIRREL_FUR)

    # Row sy - 1: body & ski pole
    put(grid, sx - 2, sy - 1, "'", SQUIRREL_TAIL)
    put(grid, sx - 1, sy - 1, "/", SCARF_RED)
    put(grid, sx, sy - 1, "#", SQUIRREL_FUR)
    put(grid, sx + 1, sy - 1, ")", SQUIRREL_FUR)
    put(grid, sx + 2, sy - 1, "\\", SNOW_WHITE)

    # Row sy: skis tilted along the roof
    put(grid, sx - 1, sy, "\\", SKI_BLUE)
    put(grid, sx, sy, "=", SKI_BLUE)
    put(grid, sx + 1, sy, "=", SKI_BLUE)
    put(grid, sx + 2, sy, "\\", SKI_BLUE)


def draw_footer(grid: list[list[tuple[str, str]]]) -> None:
    """Draw the bottom status bar within row 17."""
    for x in range(WIDTH):
        put(grid, x, HEIGHT - 1, "─", NIGHT_BLUE)
    title = " Squirrel Rooftop Ski "
    hint = " Ctrl+C to quit "
    put_text(grid, 2, HEIGHT - 1, title, f"{BOLD}{SNOW_WHITE}")
    put_text(grid, WIDTH - len(hint) - 2, HEIGHT - 1, hint, f"{DIM}{SMOKE_GRAY}")


def render_frame(frame: int) -> str:
    """Render a complete 60x18 frame as an ANSI-coloured string."""
    grid = build_grid()
    draw_sky(grid, frame)
    draw_house_and_roof(grid, frame)
    draw_squirrel(grid, frame)
    draw_footer(grid)

    lines: list[str] = []
    for row in grid:
        parts: list[str] = []
        last_col = ""
        for ch, col in row:
            if col != last_col:
                parts.append(col if col else RESET)
                last_col = col
            parts.append(ch)
        if last_col:
            parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def run_once(frame: int = 24) -> None:
    """Print one finished 60x18 picture in colour and exit."""
    sys.stdout.write(render_frame(frame) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 10.0) -> None:
    """Run the terminal animation until Ctrl+C."""
    delay = 1.0 / fps
    running = True

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.signal(signal.SIGINT, handle_sigint)
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        frame = 0
        while running:
            sys.stdout.write("\x1b[H" + render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A squirrel skiing down a snowy Christmas rooftop."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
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
