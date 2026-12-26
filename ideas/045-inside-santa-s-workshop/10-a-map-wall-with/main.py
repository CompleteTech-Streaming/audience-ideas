"""Santa's Workshop: A map wall with blinking lights for each stop."""

from __future__ import annotations

import argparse
import itertools
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
INNER_WIDTH = WIDTH - 2
MAP_HEIGHT = 14

RESET = "\033[0m"

# ANSI foreground colors
FG_FRAME = "\033[33m"        # warm wood / brass
FG_RIVET = "\033[93m"        # bright gold rivets
FG_TITLE = "\033[1;97m"      # bright white bold
FG_OCEAN = "\033[34m"        # deep blue
FG_LAND = "\033[32m"         # forest green
FG_SNOW = "\033[97m"         # snowy white
FG_PEAK = "\033[36m"         # icy cyan
FG_COMPASS = "\033[33m"      # brass compass rose
FG_ROUTE = "\033[33m"        # golden flight path
FG_ROUTE_LIT = "\033[93m"    # bright active path
FG_LABEL = "\033[37m"        # soft white label
FG_LABEL_ACT = "\033[1;97m"  # bright active label

FG_DONE = "\033[92m"         # steady green light
FG_ACTIVE_A = "\033[1;91m"   # bright red pulse
FG_ACTIVE_B = "\033[1;93m"   # bright gold pulse
FG_SOON_ON = "\033[96m"      # twinkling cyan
FG_SOON_OFF = "\033[2;36m"   # dim cyan
FG_SLEIGH = "\033[1;91m"     # red sleigh beacon


@dataclass(frozen=True)
class Stop:
    name: str
    x: int
    y: int
    label_dx: int
    label_dy: int


STOPS: tuple[Stop, ...] = (
    Stop("N.Pole", 5, 1, 2, 0),
    Stop("FrostBay", 18, 3, 2, 0),
    Stop("PinePeak", 9, 7, 2, 0),
    Stop("SnowPort", 21, 11, 2, 0),
    Stop("StarVale", 33, 6, 2, 0),
    Stop("MoonIsle", 46, 2, -9, 0),
    Stop("BellCity", 52, 8, -9, 0),
    Stop("CozyCove", 40, 12, 2, 0),
)

# 14 rows x 58 cols base terrain:
# '~' = ocean, '.' = land, '^' = snowy peak, '*' = pine/snow
BASE_MAP: tuple[str, ...] = (
    "~~~..*^^*..~~~~~~~...~~~~~~~~~~~...~~~~~~~~~..*^^*..~~~~~~",
    "~~..*^^^^*..~~~~~.....~~~~~~~~~.....~~~~~~~..*^^^^*..~~~~~",
    "~..*..**...~~~~~~......~~~~~~~.......~~~~~~..........~~~~~",
    "~~........~~~~~~~~....~~~~~~~~~.....~~~~~~~~........~~~~~~",
    "~~~......~~~~~~~~~~~~~~~.....~~~~~~~~~~~~~~~~~.....~~~~~~~",
    "~~~~...~~~~~~~~~~~~~~~..*^^*...~~~~~~~~~~~~~~~~~~..~~~~~~~",
    "~~....~~~~~~~..~~~~~~..*^^^^*...~~~~~~~~~~~...~~~~~~~~~~~~",
    "~..*^^*..~~~....~~~~~~.........~~~~~~~~~~~.....~~~~~~~~~~~",
    "~..****...~......~~~~~~.......~~~~~~~~~~~.......~~~~~~~~~~",
    "~~.......~~~....~~~~~~~~.....~~~~~~~~~~~...*^^*..~~~~~~~~~",
    "~~~.....~~~~~~~...~~~~~~~~~~~~~~~~~~~~~~..*^^^^*..~~~~~~~~",
    "~~~~..~~~~~~~~~......~~~~~~~~~~~~~~~~~~~~.........~~~~~~~~",
    "~~~~~~~~~~~~~~~.......~~~~~~~~~~~.....~~~~.......~~~~~~~~~",
    "~~~~~~~~~~~~~~~~.....~~~~~~~~~~~.......~~~~~~~~~~~~~~~~~~~",
)

# Route segments connecting STOPS[i] -> STOPS[i+1]
ROUTE_PATHS: tuple[tuple[tuple[int, int], ...], ...] = (
    ((5, 2), (7, 2), (10, 2), (12, 2), (14, 2), (16, 3)),
    ((17, 4), (15, 5), (13, 5), (11, 6)),
    ((10, 8), (12, 9), (14, 10), (16, 10), (18, 11)),
    ((22, 10), (24, 10), (27, 9), (29, 8), (31, 7)),
    ((35, 5), (37, 4), (39, 4), (41, 3), (43, 3), (45, 2)),
    ((47, 3), (48, 4), (49, 5), (50, 6), (51, 7)),
    ((51, 9), (49, 10), (47, 11), (44, 11), (42, 12)),
)

COMPASS: tuple[tuple[int, int, str], ...] = (
    (4, 10, "N"),
    (3, 11, "W+E"),
    (4, 12, "S"),
)


def render_frame(tick: int, active_stop: int | None = None) -> str:
    """Render one 60x18 frame of the map wall."""
    if active_stop is None:
        active_stop = (tick // 4) % len(STOPS)
    if not (0 <= active_stop < len(STOPS)):
        raise ValueError(f"active_stop out of range: {active_stop}")
    blink_on = (tick % 2) == 0

    grid: list[list[tuple[str, str]]] = []
    for y in range(MAP_HEIGHT):
        row: list[tuple[str, str]] = []
        for ch in BASE_MAP[y]:
            if ch == "~":
                row.append(("~", FG_OCEAN))
            elif ch == ".":
                row.append(("░", FG_LAND))
            elif ch == "^":
                row.append(("▲", FG_PEAK))
            elif ch == "*":
                row.append(("·", FG_SNOW))
            else:
                row.append((ch, RESET))
        grid.append(row)

    # Subtle brass compass rose in bottom-left ocean
    for cx, cy, text in COMPASS:
        for i, ch in enumerate(text):
            if 0 <= cx + i < INNER_WIDTH and 0 <= cy < MAP_HEIGHT:
                grid[cy][cx + i] = (ch, FG_COMPASS)

    # Draw route segments
    for seg_idx, pts in enumerate(ROUTE_PATHS):
        lit = seg_idx < active_stop
        color = FG_ROUTE_LIT if lit else FG_ROUTE
        dot = "•" if lit else "·"
        for px, py in pts:
            if 0 <= px < INNER_WIDTH and 0 <= py < MAP_HEIGHT:
                grid[py][px] = (dot, color)

    # Draw sleigh marker on current route segment
    if active_stop < len(ROUTE_PATHS):
        pts = ROUTE_PATHS[active_stop]
        sx, sy = pts[len(pts) // 2]
        if 0 <= sx < INNER_WIDTH and 0 <= sy < MAP_HEIGHT:
            sleigh_sym = "✦" if blink_on else "✧"
            grid[sy][sx] = (sleigh_sym, FG_SLEIGH)

    # Draw stop labels
    for idx, stop in enumerate(STOPS):
        lx = stop.x + stop.label_dx
        ly = stop.y + stop.label_dy
        label_color = FG_LABEL_ACT if idx == active_stop else FG_LABEL
        if 0 <= ly < MAP_HEIGHT:
            for i, ch in enumerate(stop.name):
                cx = lx + i
                if 0 <= cx < INNER_WIDTH:
                    grid[ly][cx] = (ch, label_color)

    # Draw blinking lights for each stop
    for idx, stop in enumerate(STOPS):
        if idx < active_stop:
            sym, color = "●", FG_DONE
        elif idx == active_stop:
            if blink_on:
                sym, color = "◉", FG_ACTIVE_A
            else:
                sym, color = "★", FG_ACTIVE_B
        else:
            phase = (tick + idx) % 3
            if phase == 0:
                sym, color = "○", FG_SOON_ON
            else:
                sym, color = "•", FG_SOON_OFF
        grid[stop.y][stop.x] = (sym, color)

    lines: list[str] = []

    # Row 1: Top frame (exactly 60 visible chars: 4 + 11 + 29 + 12 + 4 = 60)
    top_border = (
        f"{FG_FRAME}╔══{FG_RIVET}◈{FG_FRAME}{'═' * 11} "
        f"{FG_TITLE}SANTA'S WORKSHOP: ROUTE MAP"
        f"{FG_FRAME} {'═' * 12}{FG_RIVET}◈{FG_FRAME}══╗{RESET}"
    )
    lines.append(top_border)

    # Rows 2..15: Map rows (1 + 58 + 1 = 60 visible chars)
    for row in grid:
        parts = [f"{FG_FRAME}║{RESET}"]
        for ch, color in row:
            parts.append(f"{color}{ch}")
        parts.append(f"{RESET}{FG_FRAME}║{RESET}")
        lines.append("".join(parts))

    # Row 16: Divider (60 visible chars)
    lines.append(f"{FG_FRAME}╠{'═' * INNER_WIDTH}╣{RESET}")

    # Row 17: Status & legend bar (exactly 58 inner chars + 2 borders = 60)
    stop_name = STOPS[active_stop].name
    progress = f"[{active_stop + 1}/{len(STOPS)}]"
    beacon = "BLINK" if blink_on else "GLOW "
    plain_status = (
        f" ● Done ◉ Now ○ Next │ Stop: {stop_name:<8} {progress} {beacon}"
    )
    pad = max(0, INNER_WIDTH - len(plain_status))
    colored_status = (
        f" {FG_DONE}●{RESET} Done "
        f"{FG_ACTIVE_A if blink_on else FG_ACTIVE_B}◉{RESET} Now "
        f"{FG_SOON_ON}○{RESET} Next "
        f"{FG_FRAME}│{RESET} Stop: {FG_TITLE}{stop_name:<8}{RESET} "
        f"{FG_ROUTE_LIT}{progress}{RESET} "
        f"{FG_ACTIVE_B if blink_on else FG_SOON_ON}{beacon}{RESET}"
        + (" " * pad)
    )
    lines.append(f"{FG_FRAME}║{RESET}{colored_status}{FG_FRAME}║{RESET}")

    # Row 18: Bottom frame (4 + 52 + 4 = 60 visible chars)
    lines.append(
        f"{FG_FRAME}╚══{FG_RIVET}◈{FG_FRAME}{'═' * 52}{FG_RIVET}◈{FG_FRAME}══╝{RESET}"
    )

    return "\n".join(lines)


def run_once() -> None:
    """Print one finished frame in colour and exit."""
    print(render_frame(tick=8, active_stop=3))


def run_animation(interval: float = 0.45) -> None:
    """Run the endless blinking map wall animation until Ctrl+C."""
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        for tick in itertools.count():
            frame = render_frame(tick)
            sys.stdout.write("\033[H" + frame + "\n")
            sys.stdout.flush()
            time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h" + RESET + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Santa's Workshop: A map wall with blinking lights for each stop."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
