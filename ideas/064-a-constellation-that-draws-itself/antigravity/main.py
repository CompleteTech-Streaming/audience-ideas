"""A constellation that draws itself into a reindeer."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_HOME = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

# Palette
C_DIM_BLUE = "\x1b[38;5;24m"
C_SKY_BLUE = "\x1b[38;5;67m"
C_LINE = "\x1b[38;5;75m"
C_LINE_GLOW = "\x1b[38;5;159m"
C_STAR_WHITE = "\x1b[97m"
C_STAR_GOLD = "\x1b[38;5;221m"
C_ANTLER = "\x1b[38;5;222m"
C_NOSE_BRIGHT = "\x1b[1;38;5;196m"
C_NOSE_SOFT = "\x1b[38;5;160m"
C_TITLE = "\x1b[38;5;117m"
C_MOON = "\x1b[38;5;229m"

# Named stars (x, y, glyph, role)
# Roles: "body", "head", "antler", "nose"
STARS: dict[str, tuple[int, int, str, str]] = {
    # Body & tail
    "tail": (12, 6, "✦", "body"),
    "rump": (16, 8, "★", "body"),
    "back": (25, 8, "✦", "body"),
    "shoulder": (34, 7, "★", "body"),
    "chest": (37, 9, "✦", "body"),
    "belly_f": (32, 11, "·", "body"),
    "belly_b": (20, 11, "✦", "body"),
    # Front legs (prancing)
    "fl_knee": (41, 12, "·", "body"),
    "fl_hoof": (46, 14, "✦", "body"),
    "fr_knee": (31, 13, "·", "body"),
    "fr_hoof": (29, 16, "✦", "body"),
    # Back legs (leaping)
    "bl_knee": (22, 14, "·", "body"),
    "bl_hoof": (24, 16, "✦", "body"),
    "br_knee": (12, 12, "·", "body"),
    "br_hoof": (8, 14, "✦", "body"),
    # Neck & head
    "head": (40, 5, "★", "head"),
    "jaw": (43, 7, "✦", "head"),
    "nose": (49, 6, "◉", "nose"),
    # Antlers (clean branching)
    "ant_b1": (38, 3, "✦", "antler"),
    "ant_b2": (35, 1, "✦", "antler"),
    "ant_b3": (31, 1, "✧", "antler"),
    "ant_t1": (40, 1, "✧", "antler"),
    "ant_f1": (43, 3, "✦", "antler"),
    "ant_f2": (46, 1, "✧", "antler"),
    "ant_f3": (46, 4, "✧", "antler"),
}

# Ordered segments so the constellation draws itself gracefully
SEGMENTS: list[tuple[str, str]] = [
    # Spine & tail
    ("rump", "back"),
    ("back", "shoulder"),
    ("rump", "tail"),
    # Chest & belly
    ("shoulder", "chest"),
    ("chest", "belly_f"),
    ("belly_f", "belly_b"),
    ("belly_b", "rump"),
    # Back legs
    ("rump", "br_knee"),
    ("br_knee", "br_hoof"),
    ("belly_b", "bl_knee"),
    ("bl_knee", "bl_hoof"),
    # Front legs
    ("chest", "fl_knee"),
    ("fl_knee", "fl_hoof"),
    ("belly_f", "fr_knee"),
    ("fr_knee", "fr_hoof"),
    # Neck & head
    ("shoulder", "head"),
    ("chest", "jaw"),
    ("head", "jaw"),
    ("head", "nose"),
    ("jaw", "nose"),
    # Antlers
    ("head", "ant_b1"),
    ("ant_b1", "ant_t1"),
    ("ant_b1", "ant_b2"),
    ("ant_b2", "ant_b3"),
    ("head", "ant_f1"),
    ("ant_f1", "ant_f2"),
    ("ant_f1", "ant_f3"),
]


def bresenham_points(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """Return integer grid points from (x0, y0) to (x1, y1) inclusive."""
    points: list[tuple[int, int]] = []
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    while True:
        points.append((x, y))
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy
    return points


def line_glyph(x0: int, y0: int, x1: int, y1: int) -> str:
    """Choose a directional box-drawing glyph for a segment."""
    dx = x1 - x0
    dy = y1 - y0
    if dy == 0:
        return "─"
    if dx == 0:
        return "│"
    slope = abs(dy) / abs(dx)
    if slope < 0.35:
        return "─"
    if slope > 1.8:
        return "│"
    return "╲" if (dx * dy > 0) else "╱"


def _constellation_halo() -> set[tuple[int, int]]:
    """Return all points occupied by or immediately adjacent to the constellation."""
    halo: set[tuple[int, int]] = set()
    for a_name, b_name in SEGMENTS:
        ax, ay, _, _ = STARS[a_name]
        bx, by, _, _ = STARS[b_name]
        for px, py in bresenham_points(ax, ay, bx, by):
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    halo.add((px + ox, py + oy))
    return halo


def build_background_stars(seed: int = 2026) -> list[tuple[int, int, str, int]]:
    """Generate deterministic background starfield avoiding constellation halo."""
    rng = random.Random(seed)
    occupied = _constellation_halo()
    # Reserve moon area
    for mx in range(3, 8):
        for my in range(1, 4):
            occupied.add((mx, my))
    bg: list[tuple[int, int, str, int]] = []
    glyphs = ["·", ".", "·", ".", "+", "✧"]
    for _ in range(34):
        x = rng.randint(1, WIDTH - 2)
        y = rng.randint(0, HEIGHT - 2)
        if (x, y) in occupied:
            continue
        occupied.add((x, y))
        glyph = rng.choice(glyphs)
        phase = rng.randint(0, 10)
        bg.append((x, y, glyph, phase))
    return bg


BG_STARS = build_background_stars()


def star_style(role: str, tick: int, pulse: bool = False) -> str:
    """Return ANSI color for a constellation star."""
    if role == "nose":
        if pulse and (tick // 3) % 2 == 1:
            return C_NOSE_SOFT
        return C_NOSE_BRIGHT
    if role == "antler":
        return C_ANTLER
    if role == "head":
        return C_STAR_WHITE
    return C_STAR_GOLD


def render_frame(
    revealed_stars: set[str],
    drawn_segments: list[tuple[str, str, float]],
    tick: int = 0,
    show_title: bool = True,
    pulse_nose: bool = True,
    spark_pos: tuple[int, int] | None = None,
) -> str:
    """Render a 60x18 frame with ANSI colors."""
    grid: list[list[tuple[str, str]]] = [
        [(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)
    ]

    # 1. Background stars
    for x, y, glyph, phase in BG_STARS:
        twinkle = (tick + phase) % 12
        if twinkle < 2:
            color = C_STAR_WHITE if glyph == "✧" else C_SKY_BLUE
        elif twinkle < 5:
            color = C_SKY_BLUE
        else:
            color = C_DIM_BLUE
        grid[y][x] = (glyph, color)

    # Subtle crescent moon in upper-left sky
    grid[2][5] = ("☾", C_MOON)

    # 2. Constellation lines
    for a_name, b_name, progress in drawn_segments:
        ax, ay, _, _ = STARS[a_name]
        bx, by, _, _ = STARS[b_name]
        pts = bresenham_points(ax, ay, bx, by)
        count = max(1, int(math.ceil(len(pts) * min(1.0, max(0.0, progress)))))
        default_glyph = line_glyph(ax, ay, bx, by)
        is_active = progress < 1.0
        color = C_LINE_GLOW if is_active else C_LINE
        for i, (px, py) in enumerate(pts[:count]):
            if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                glyph = default_glyph
                if i > 0 and default_glyph in ("╱", "╲"):
                    if pts[i][1] == pts[i - 1][1]:
                        glyph = "─"
                grid[py][px] = (glyph, color)

    # 3. Constellation stars (drawn over lines)
    for name in revealed_stars:
        x, y, glyph, role = STARS[name]
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            grid[y][x] = (glyph, star_style(role, tick, pulse=pulse_nose))

    # 4. Drawing spark tip
    if spark_pos is not None:
        sx, sy = spark_pos
        if 0 <= sx < WIDTH and 0 <= sy < HEIGHT:
            grid[sy][sx] = ("✸", C_STAR_WHITE)

    # 5. Title along bottom row
    if show_title:
        title = "✦ RANGIFER · THE REINDEER CONSTELLATION ✦"
        start_x = (WIDTH - len(title)) // 2
        for i, ch in enumerate(title):
            gx = start_x + i
            if 0 <= gx < WIDTH:
                color = C_STAR_GOLD if ch == "✦" else C_TITLE
                grid[HEIGHT - 1][gx] = (ch, color)

    lines: list[str] = []
    for row in grid:
        parts: list[str] = []
        last_color = ""
        for ch, color in row:
            if color != last_color:
                if last_color:
                    parts.append(RESET)
                if color:
                    parts.append(color)
                last_color = color
            parts.append(ch)
        if last_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def render_once() -> str:
    """Render the finished constellation picture."""
    all_stars = set(STARS.keys())
    all_segs = [(a, b, 1.0) for a, b in SEGMENTS]
    return render_frame(
        revealed_stars=all_stars,
        drawn_segments=all_segs,
        tick=0,
        show_title=True,
        pulse_nose=False,
        spark_pos=None,
    )


def run_animation(frame_delay: float = 0.08) -> None:
    """Run the looping constellation animation until interrupted."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, handle_sigint)

    star_order = [
        "rump", "back", "shoulder", "tail", "chest", "belly_f", "belly_b",
        "br_knee", "br_hoof", "bl_knee", "bl_hoof",
        "fl_knee", "fl_hoof", "fr_knee", "fr_hoof",
        "head", "jaw", "nose",
        "ant_b1", "ant_t1", "ant_b2", "ant_b3",
        "ant_f1", "ant_f2", "ant_f3",
    ]

    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    tick = 0
    try:
        while not stop:
            # Phase 1: Night sky twinkle
            for _ in range(10):
                if stop:
                    break
                frame = render_frame(set(), [], tick=tick, show_title=False)
                sys.stdout.write(HOME + frame)
                sys.stdout.flush()
                tick += 1
                time.sleep(frame_delay)

            # Phase 2: Stars appear one by one
            revealed: set[str] = set()
            for name in star_order:
                if stop:
                    break
                revealed.add(name)
                frame = render_frame(revealed, [], tick=tick, show_title=False)
                sys.stdout.write(HOME + frame)
                sys.stdout.flush()
                tick += 1
                time.sleep(frame_delay * 0.8)

            # Phase 3: Constellation draws itself segment by segment
            drawn: list[tuple[str, str, float]] = []
            for a_name, b_name in SEGMENTS:
                if stop:
                    break
                ax, ay, _, _ = STARS[a_name]
                bx, by, _, _ = STARS[b_name]
                pts = bresenham_points(ax, ay, bx, by)
                steps = max(2, min(5, len(pts)))
                for s in range(1, steps + 1):
                    if stop:
                        break
                    prog = s / steps
                    idx = min(len(pts) - 1, int((len(pts) - 1) * prog))
                    spark = pts[idx] if s < steps else None
                    current = drawn + [(a_name, b_name, prog)]
                    frame = render_frame(
                        revealed,
                        current,
                        tick=tick,
                        show_title=False,
                        spark_pos=spark,
                    )
                    sys.stdout.write(HOME + frame)
                    sys.stdout.flush()
                    tick += 1
                    time.sleep(frame_delay * 0.7)
                drawn.append((a_name, b_name, 1.0))

            # Phase 4: Finished reindeer shimmers
            for _ in range(36):
                if stop:
                    break
                frame = render_frame(
                    revealed,
                    drawn,
                    tick=tick,
                    show_title=True,
                    pulse_nose=True,
                )
                sys.stdout.write(HOME + frame)
                sys.stdout.flush()
                tick += 1
                time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="A constellation that draws itself into a reindeer."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        print(render_once())
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
