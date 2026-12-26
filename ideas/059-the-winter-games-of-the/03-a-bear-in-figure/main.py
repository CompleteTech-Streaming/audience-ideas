"""Winter Games of the Animals: A Bear in Figure Skating."""

from __future__ import annotations

import argparse
import math
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

# ANSI color helpers
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

WHITE = "\x1b[97m"
CYAN = "\x1b[96m"
BLUE = "\x1b[94m"
DARK_BLUE = "\x1b[34m"
YELLOW = "\x1b[93m"
GOLD = "\x1b[33m"
RED = "\x1b[91m"
PINK = "\x1b[95m"
GREEN = "\x1b[92m"
BROWN = "\x1b[38;5;130m"
TAN = "\x1b[38;5;180m"
ICE_BG = "\x1b[48;5;17m"
DARK_BG = "\x1b[48;5;16m"
SILVER = "\x1b[37m"

# Total frames in one full skating routine loop
ROUTINE_LENGTH = 72
ONCE_TICK = 44  # Peak finale pose: graceful spiral/spin with 10.0 scores


@dataclass(frozen=True)
class SkateState:
    """Computed pose and stage state for a single animation tick."""

    tick: int
    phase: str
    move_label: str
    bear_x: int
    bear_y: int
    pose_key: str
    facing: int  # 1 = right, -1 = left
    score: str
    sparkle_level: int


def strip_ansi(text: str) -> str:
    """Return text with all ANSI escape sequences removed."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return the visible column width of a string (ignoring ANSI codes)."""
    return len(strip_ansi(text))


def pad_ansi(text: str, width: int = WIDTH) -> str:
    """Pad or truncate a possibly ANSI-colored line to exactly `width` visible chars."""
    vis = visible_len(text)
    if vis == width:
        return text
    if vis < width:
        return text + (" " * (width - vis))
    # Truncate carefully while preserving ANSI codes
    out: list[str] = []
    count = 0
    idx = 0
    while idx < len(text) and count < width:
        match = ANSI_RE.match(text, idx)
        if match:
            out.append(match.group(0))
            idx = match.end()
        else:
            out.append(text[idx])
            count += 1
            idx += 1
    out.append(RESET)
    return "".join(out)


def build_state(tick: int) -> SkateState:
    """Compute the bear's position, pose, and scoreboard for `tick`."""
    t = tick % ROUTINE_LENGTH

    if t < 18:
        # Phase 1: Graceful glide left-to-right across the rink
        progress = t / 17.0
        bx = 7 + int(progress * 20)
        by = 4 + int(round(math.sin(progress * math.pi) * 1))
        pose = "glide_r" if (t % 4) < 2 else "glide_r2"
        return SkateState(
            tick=t,
            phase="glide",
            move_label="Edge Glide",
            bear_x=bx,
            bear_y=by,
            pose_key=pose,
            facing=1,
            score="9.4",
            sparkle_level=1,
        )
    if t < 32:
        # Phase 2: Triple Bear-xel leap!
        progress = (t - 18) / 13.0
        bx = 27 + int(progress * 10)
        arc = math.sin(progress * math.pi)
        by = 4 - int(round(arc * 2.6))
        pose = "jump_air" if arc > 0.45 else "jump_takeoff"
        return SkateState(
            tick=t,
            phase="jump",
            move_label="Triple Bear-xel!",
            bear_x=bx,
            bear_y=by,
            pose_key=pose,
            facing=1,
            score="9.8",
            sparkle_level=3,
        )
    if t < 50:
        # Phase 3: Center-ice pirouette spin
        bx = 24
        by = 4
        spin_poses = ["spin_a", "spin_b", "spin_c", "spin_d"]
        pose = spin_poses[(t - 32) % len(spin_poses)]
        score = "10.0" if t >= 42 else "9.9"
        return SkateState(
            tick=t,
            phase="spin",
            move_label="Starlight Spin!",
            bear_x=bx,
            bear_y=by,
            pose_key=pose,
            facing=1 if (t % 2 == 0) else -1,
            score=score,
            sparkle_level=3,
        )
    # Phase 4: Graceful return & victory bow
    progress = (t - 50) / 21.0
    if t < 62:
        bx = 24 - int(((t - 50) / 11.0) * 16)
        by = 4
        pose = "glide_l"
        label = "Back Spiral"
    else:
        bx = 24
        by = 4
        pose = "bow"
        label = "Perfect 10.0!"
    return SkateState(
        tick=t,
        phase="finale",
        move_label=label,
        bear_x=bx,
        bear_y=by,
        pose_key=pose,
        facing=-1 if t < 62 else 1,
        score="10.0",
        sparkle_level=2 if t < 62 else 3,
    )


def get_bear_sprite(pose_key: str) -> list[list[tuple[str, str]]]:
    """Return colored character cells for the bear sprite.

    Each row is a list of (char, ansi_color) tuples.
    Sprite height is 6 rows, width up to 13 columns.
    """
    b = BROWN
    w = WHITE
    t = TAN
    r = RED
    y = YELLOW
    c = CYAN

    def row(spec: str, colors: dict[str, str]) -> list[tuple[str, str]]:
        return [(ch, colors.get(ch, w)) for ch in spec]

    cmap = {
        "ʕ": b, "ʔ": b, "∩": b, "▄": b, "▀": b, "(": b, ")": b,
        "█": b, "▓": b, "▒": b, "▌": b, "▐": b,
        "•": WHITE, "ᴥ": t, "o": t, "◡": t, "‿": t,
        "~": RED, "=": RED, "*": YELLOW, "✦": YELLOW,
        "─": CYAN, "/": SILVER, "\\": SILVER, "┘": SILVER, "└": SILVER,
        "_": SILVER, "L": SILVER, "J": SILVER,
    }

    if pose_key in ("glide_r", "glide_r2"):
        trail = "~~" if pose_key == "glide_r" else "=~"
        return [
            row("   ∩___∩   ", cmap),
            row("  ʕ •ᴥ• ʔ  ", cmap),
            row(f" {trail}████\\   ", cmap),
            row("   ████    ", cmap),
            row("   █  \\    ", cmap),
            row("  ─┘   └─  ", cmap),
        ]
    if pose_key == "glide_l":
        return [
            row("   ∩___∩   ", cmap),
            row("  ʕ •ᴥ• ʔ  ", cmap),
            row("  /████~~  ", cmap),
            row("   ████    ", cmap),
            row("   /  █    ", cmap),
            row(" ─┘   └─   ", cmap),
        ]
    if pose_key == "jump_takeoff":
        return [
            row("   ∩___∩   ", cmap),
            row("  ʕ •ᴥ• ʔ  ", cmap),
            row("  \\████/   ", cmap),
            row("   ████    ", cmap),
            row("   /  \\    ", cmap),
            row("  ─┘  └─   ", cmap),
        ]
    if pose_key == "jump_air":
        return [
            row(" * ∩___∩ * ", cmap),
            row("  ʕ ◠ᴥ◠ ʔ  ", cmap),
            row(" \\=████=/  ", cmap),
            row("   ████    ", cmap),
            row("  /    \\   ", cmap),
            row(" ─┘    └─  ", cmap),
        ]
    if pose_key == "spin_a":
        return [
            row(" ✦ ∩___∩ ✦ ", cmap),
            row("  ʕ •ᴥ• ʔ  ", cmap),
            row("  \\████/   ", cmap),
            row("  ~████~   ", cmap),
            row("    ██     ", cmap),
            row("   ─┴─     ", cmap),
        ]
    if pose_key == "spin_b":
        return [
            row("  ✧∩___∩✧  ", cmap),
            row("   ʕ•ᴥ•ʔ   ", cmap),
            row("   (███)   ", cmap),
            row("  =(███)=  ", cmap),
            row("    ██     ", cmap),
            row("   ─┴─     ", cmap),
        ]
    if pose_key == "spin_c":
        return [
            row(" ✦ ∩___∩ ✦ ", cmap),
            row("  ʕ ‿ᴥ‿ ʔ  ", cmap),
            row("   /██\\    ", cmap),
            row("  ~ ██ ~   ", cmap),
            row("    ██     ", cmap),
            row("   ─┴─     ", cmap),
        ]
    if pose_key == "spin_d":
        return [
            row("  ✧∩___∩✧  ", cmap),
            row("   ʕ•ᴥ•ʔ   ", cmap),
            row("  \\=██=/   ", cmap),
            row("   (██)    ", cmap),
            row("    ██     ", cmap),
            row("   ─┴─     ", cmap),
        ]
    # bow / finale
    return [
        row(" ✦ ∩___∩ ✦ ", cmap),
        row("  ʕ ◠ᴥ◠ ʔ  ", cmap),
        row(" \\=████=/  ", cmap),
        row("   ████    ", cmap),
        row("   █  █    ", cmap),
        row("  ─┘  └─   ", cmap),
    ]


def _render_cell_grid(grid: list[list[tuple[str, str]]]) -> list[str]:
    """Convert a 2D grid of (char, color) into ANSI-colored strings."""
    lines: list[str] = []
    for row in grid:
        parts: list[str] = []
        last_color = ""
        for ch, color in row:
            if color != last_color:
                parts.append(color)
                last_color = color
            parts.append(ch)
        parts.append(RESET)
        lines.append("".join(parts))
    return lines


def render_frame(tick: int) -> list[str]:
    """Render one complete 60x18 frame for the given tick."""
    state = build_state(tick)

    # Row 0: Winter Games title bar (centered in 60 cols)
    star_l = f"{YELLOW}★{RESET}" if tick % 2 == 0 else f"{CYAN}❄{RESET}"
    star_r = f"{CYAN}❄{RESET}" if tick % 2 == 0 else f"{YELLOW}★{RESET}"
    header = (
        f"     {star_l} {BOLD}{CYAN}WINTER GAMES{RESET} "
        f"{SILVER}│{RESET} {BOLD}{WHITE}FIGURE SKATING{RESET} "
        f"{SILVER}│{RESET} {GOLD}BARNABY BEAR{RESET} {star_r}"
    )

    # Row 1: Festive stadium lights & snowy peaks across full 60 cols
    lights = []
    bulb_colors = [RED, YELLOW, GREEN, CYAN]
    for i in range(21):
        col = bulb_colors[(i + tick // 3) % len(bulb_colors)]
        lights.append(f"{col}•{SILVER}─")
    bunting = "".join(lights)
    row1 = f" {SILVER}▲{WHITE}/\\{SILVER}▲ {bunting}{col}•{RESET} {SILVER}▲{WHITE}/\\{SILVER}▲"

    # Row 2: Top rink barrier
    row2 = (
        f"{BLUE}╔{'═' * 58}╗{RESET}"
    )

    # Rows 3..13 (11 rows): Ice rink interior (58 cols inside ║ ... ║)
    rink_h = 11
    rink_w = 58
    grid: list[list[tuple[str, str]]] = [
        [(" ", CYAN) for _ in range(rink_w)] for _ in range(rink_h)
    ]

    # Add subtle ice sheen & skate trails
    for r_idx in range(rink_h):
        for c_idx in range(rink_w):
            if r_idx >= 8 and (c_idx + r_idx * 7) % 13 == 0:
                grid[r_idx][c_idx] = ("·", DARK_BLUE)
            elif r_idx == 9 and 6 <= c_idx <= 48 and (c_idx + tick) % 9 == 0:
                grid[r_idx][c_idx] = ("~", BLUE)

    # Spotlight rays from top center
    center_x = state.bear_x + 5
    for r_idx in range(0, 4):
        spread = r_idx + 2
        left_ray = center_x - spread
        right_ray = center_x + spread
        if 0 <= left_ray < rink_w:
            grid[r_idx][left_ray] = ("/", DARK_BLUE)
        if 0 <= right_ray < rink_w:
            grid[r_idx][right_ray] = ("\\", DARK_BLUE)

    # Falling snowflakes & sparkles
    flakes = [(5, 1), (14, 3), (44, 2), (52, 4), (10, 6), (48, 7)]
    for idx, (fx, fy) in enumerate(flakes):
        sy = (fy + (tick // 2) + idx) % (rink_h - 1)
        sx = (fx + int(math.sin((tick + idx) * 0.4) * 1.5)) % rink_w
        ch = "❄" if idx % 2 == 0 else "·"
        grid[sy][sx] = (ch, WHITE if idx % 2 == 0 else CYAN)

    # Extra sparkles during jumps, spins, and finale
    if state.sparkle_level >= 2:
        sparkle_offsets = [(-2, 0), (12, 1), (-1, 4), (11, 3)]
        for idx, (ox, oy) in enumerate(sparkle_offsets):
            sx = state.bear_x + ox
            sy = state.bear_y + oy
            if 0 <= sx < rink_w and 0 <= sy < rink_h:
                ch = "✦" if (tick + idx) % 2 == 0 else "✧"
                grid[sy][sx] = (ch, YELLOW)

    # Music notes floating near the bear
    note_x = max(1, min(rink_w - 2, state.bear_x - 3))
    note_y = max(0, state.bear_y - 1)
    note_ch = "♪" if tick % 4 < 2 else "♫"
    grid[note_y][note_x] = (note_ch, PINK)

    # Ice spray under skates when jumping or spinning
    if state.phase in ("jump", "spin"):
        spray_y = min(rink_h - 1, state.bear_y + 6)
        for dx, ch in ((1, "."), (2, ":"), (8, ":"), (9, ".")):
            sx = state.bear_x + dx
            if 0 <= sx < rink_w:
                grid[spray_y][sx] = (ch, WHITE)

    # Draw the bear sprite onto the rink grid
    sprite = get_bear_sprite(state.pose_key)
    for dy, srow in enumerate(sprite):
        gy = state.bear_y + dy
        if not (0 <= gy < rink_h):
            continue
        for dx, (ch, col) in enumerate(srow):
            if ch == " ":
                continue
            gx = state.bear_x + dx
            if 0 <= gx < rink_w:
                grid[gy][gx] = (ch, col)

    rink_lines = _render_cell_grid(grid)
    framed_rink = [
        f"{BLUE}║{RESET}{line}{BLUE}║{RESET}" for line in rink_lines
    ]

    # Row 14: Bottom rink barrier
    row14 = f"{BLUE}╚{'═' * 58}╝{RESET}"

    # Row 15: Judges' scorecards
    j1 = f"{WHITE}[{BOLD}{YELLOW}{state.score}{RESET}{WHITE}]{RESET}"
    row15 = (
        f"  {CYAN}Judges:{RESET} {j1} {j1} {j1}   "
        f"{BOLD}{GREEN}♪ {state.move_label}{RESET}"
    )

    # Row 16: Ice progress bar
    filled = int(((state.tick + 1) / ROUTINE_LENGTH) * 24)
    bar = f"{CYAN}{'█' * filled}{DARK_BLUE}{'░' * (24 - filled)}{RESET}"
    row16 = f"  {SILVER}Routine:{RESET} [{bar}]  {GOLD}★ {state.score}/10{RESET}"

    # Row 17: Footer
    row17 = f"  {DIM}{SILVER}Winter Games of the Animals · Ctrl+C to exit{RESET}"

    all_rows = [
        header,
        row1,
        row2,
        *framed_rink,
        row14,
        row15,
        row16,
        row17,
    ]
    return [pad_ansi(line, WIDTH) for line in all_rows[:HEIGHT]]


def run_once() -> str:
    """Render and return the single finished picture for `--once`."""
    return "\n".join(render_frame(ONCE_TICK))


def run_animation(fps: float = 8.0) -> int:
    """Run the continuous terminal animation until Ctrl+C."""
    stop = False

    def _handle_sigint(signum: int, frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.signal(signal.SIGINT, _handle_sigint)
    tick = 0
    delay = 1.0 / fps
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J\x1b[H")
        sys.stdout.flush()
        while not stop:
            frame_str = "\n".join(render_frame(tick))
            sys.stdout.write("\x1b[H" + frame_str)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="The Winter Games of the Animals: A bear in figure skating."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    if args.once:
        print(run_once())
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
