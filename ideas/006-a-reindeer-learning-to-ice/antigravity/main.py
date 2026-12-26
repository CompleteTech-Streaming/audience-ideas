#!/usr/bin/env python3
"""A reindeer learning to ice skate on a pond — terminal animation (60x18)."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from typing import List, Tuple

WIDTH = 60
HEIGHT = 18

# ANSI color codes (standard 16-color + bright variants for wide compatibility)
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_WHITE = "\x1b[97m"
FG_SILVER = "\x1b[37m"
FG_GRAY = "\x1b[90m"
FG_CYAN = "\x1b[96m"
FG_BLUE = "\x1b[94m"
FG_DARK_BLUE = "\x1b[34m"
FG_GREEN = "\x1b[32m"
FG_BRIGHT_GREEN = "\x1b[92m"
FG_YELLOW = "\x1b[93m"
FG_GOLD = "\x1b[33m"
FG_RED = "\x1b[91m"
FG_DARK_RED = "\x1b[31m"
FG_BROWN = "\x1b[33m"
FG_MAGENTA = "\x1b[95m"

BG_NIGHT = "\x1b[48;5;17m"
BG_ICE = "\x1b[48;5;24m"
BG_ICE_LIGHT = "\x1b[48;5;31m"
BG_SNOW = "\x1b[48;5;254m"


class Canvas:
    """Fixed 60x18 character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: List[List[str]] = [[" "] * width for _ in range(height)]
        self.colors: List[List[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color if inside bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        """Draw a string horizontally, clipping at canvas boundaries."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the buffer into ANSI-colored lines (at most WIDTH visible chars)."""
        lines: List[str] = []
        for y in range(self.height):
            parts: List[str] = []
            last_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != last_color:
                    if last_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    last_color = col
                parts.append(ch)
            if last_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


# Static star positions (x, y, char, phase_offset)
STARS: List[Tuple[int, int, str, int]] = [
    (4, 1, "*", 0),
    (11, 0, ".", 2),
    (19, 2, "+", 4),
    (27, 0, ".", 1),
    (34, 1, "*", 3),
    (41, 0, ".", 5),
    (47, 2, "+", 2),
    (56, 1, "*", 4),
    (23, 1, ".", 6),
]

# Snowflakes: (base_x, speed_y, phase, char)
SNOWFLAKES: List[Tuple[int, float, int, str]] = [
    (3, 0.35, 0, "*"),
    (9, 0.28, 4, "."),
    (16, 0.40, 2, "*"),
    (24, 0.30, 7, "."),
    (31, 0.36, 1, "*"),
    (38, 0.25, 5, "."),
    (45, 0.38, 3, "*"),
    (52, 0.32, 6, "."),
    (57, 0.29, 8, "*"),
]


def draw_pine_tree(canvas: Canvas, cx: int, base_y: int, height: int = 4) -> None:
    """Draw a snow-dusted evergreen tree."""
    for row in range(height):
        y = base_y - height + 1 + row
        half = row
        for dx in range(-half, half + 1):
            if row == 0:
                ch = "^"
                col = FG_WHITE
            elif dx == -half:
                ch = "/"
                col = FG_WHITE if row < 2 else FG_BRIGHT_GREEN
            elif dx == half:
                ch = "\\"
                col = FG_WHITE if row < 2 else FG_BRIGHT_GREEN
            elif (dx + row) % 3 == 0:
                ch = "*"
                col = FG_WHITE
            else:
                ch = "^"
                col = FG_GREEN
            canvas.put(cx + dx, y, ch, col)
    canvas.put(cx, base_y + 1, "|", FG_BROWN)


def draw_lantern(canvas: Canvas, x: int, y: int, tick: int) -> None:
    """Draw a warm glowing lantern post on the pond bank."""
    glow = FG_YELLOW + BOLD if (tick // 3) % 2 == 0 else FG_GOLD
    canvas.put(x, y - 2, "_", FG_GRAY)
    canvas.put(x, y - 1, "#", glow)
    canvas.put(x - 1, y - 1, "(", FG_YELLOW)
    canvas.put(x + 1, y - 1, ")", FG_YELLOW)
    canvas.put(x, y, "|", FG_GRAY)
    canvas.put(x, y + 1, "|", FG_GRAY)


def draw_background(canvas: Canvas, tick: int) -> None:
    """Draw night sky, moon, stars, pine trees, snowy bank, and frozen pond."""
    # Twinkling stars in sky (rows 0-4)
    for sx, sy, sch, phase in STARS:
        bright = ((tick + phase) % 10) < 7
        col = FG_YELLOW + BOLD if bright else FG_GRAY
        canvas.put(sx, sy, sch, col)

    # Crescent moon in upper right
    canvas.text(50, 1, "_.._", FG_YELLOW)
    canvas.text(49, 2, "(    ", FG_YELLOW + BOLD)
    canvas.text(49, 3, " `._)", FG_YELLOW)

    # Distant snow hills (row 5)
    hill_line = "  _.-'``'-._      _.-'``'-._          _.-'``'-._          "
    canvas.text(0, 5, hill_line[:WIDTH], FG_WHITE)

    # Pine trees on left and right banks (base_y=5 so trunks sit on row 6)
    draw_pine_tree(canvas, 5, 5, height=4)
    draw_pine_tree(canvas, 11, 5, height=3)
    draw_pine_tree(canvas, 54, 5, height=3)

    # Warm lantern by the pond edge
    draw_lantern(canvas, 16, 5, tick)

    # Pond shoreline (row 7)
    shore = "≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈" + "─" * 24 + "≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈"
    canvas.text(0, 7, shore[:WIDTH], FG_SILVER)

    # Small wooden sign on right bank (drawn after shoreline so post sits cleanly)
    canvas.text(44, 4, "┌─────┐", FG_BROWN)
    canvas.text(44, 5, "│ ICE │", FG_CYAN + BOLD)
    canvas.text(44, 6, "└──┬──┘", FG_BROWN)
    canvas.put(47, 7, "│", FG_BROWN)

    # Frozen pond surface (rows 8-15)
    for y in range(8, 16):
        for x in range(WIDTH):
            # Curved pond edges
            margin = max(0, abs(y - 11) - 1) * 2
            if x < margin or x >= WIDTH - margin:
                canvas.put(x, y, "·" if (x + y) % 3 == 0 else " ", FG_WHITE)
            elif x == margin:
                canvas.put(x, y, "╲" if y < 11 else "╱", FG_SILVER)
            elif x == WIDTH - margin - 1:
                canvas.put(x, y, "╱" if y < 11 else "╲", FG_SILVER)
            else:
                # Shimmering ice pattern
                if (x + y * 3 + tick // 4) % 19 == 0:
                    canvas.put(x, y, "✦", FG_WHITE)
                elif (x * 2 + y) % 11 == 0:
                    canvas.put(x, y, "~", FG_CYAN)
                elif (x + y) % 7 == 0:
                    canvas.put(x, y, "·", FG_BLUE)
                else:
                    canvas.put(x, y, " ", FG_DARK_BLUE)

    # Foreground snow bank (row 16)
    canvas.text(0, 16, "▄" * WIDTH, FG_WHITE)


def draw_skate_trails(
    canvas: Canvas, trail: List[Tuple[int, int]], max_len: int = 18
) -> None:
    """Draw carved skate marks on the ice behind the reindeer."""
    recent = trail[-max_len:]
    for idx, (tx, ty) in enumerate(recent):
        if 8 <= ty <= 15 and 2 <= tx < WIDTH - 2:
            col = FG_WHITE + BOLD if idx > len(recent) - 6 else FG_CYAN
            ch = "─" if idx % 2 == 0 else "~"
            canvas.put(tx, ty, ch, col)


def draw_reindeer(
    canvas: Canvas,
    cx: int,
    cy: int,
    pose: str,
    facing: int,
    tick: int,
) -> None:
    """Draw Pip the reindeer in one of several skating poses.

    Poses: 'step', 'wobble', 'slip', 'tumble', 'glide', 'twirl'
    """
    scarf_wave = "~" if (tick % 4) < 2 else "-"
    blade_col = FG_WHITE + BOLD
    coat_col = FG_BROWN + BOLD
    antler_col = FG_GOLD
    nose_col = FG_RED + BOLD
    scarf_col = FG_RED + BOLD

    if pose == "tumble":
        # Sitting on the ice with a puff of snow and dizzy star
        star_x = cx + (1 if tick % 2 == 0 else -1)
        canvas.put(star_x, cy - 3, "★", FG_YELLOW + BOLD)
        canvas.text(cx - 2, cy - 2, "╲│╱", antler_col)
        canvas.text(cx - 2, cy - 1, "(o )", coat_col)
        canvas.put(cx + 2, cy - 1, "●", nose_col)
        canvas.text(cx - 3, cy, f"{scarf_wave}(___)", coat_col)
        canvas.text(cx - 3, cy, scarf_wave, scarf_col)
        canvas.text(cx - 4, cy + 1, "* ╚═╝  ╚═╝ *", blade_col)
        return

    if pose == "slip":
        # Legs splayed apart, hooves waving, exclamation mark!
        canvas.put(cx + 4, cy - 4, "!", FG_YELLOW + BOLD)
        canvas.text(cx - 2, cy - 3, "╲│╱", antler_col)
        canvas.text(cx - 2, cy - 2, "(O )", coat_col)
        canvas.put(cx + 2, cy - 2, "●", nose_col)
        canvas.text(cx - 4, cy - 1, f"{scarf_wave}==/", coat_col)
        canvas.text(cx - 4, cy - 1, f"{scarf_wave}==", scarf_col)
        canvas.text(cx - 3, cy, "╱   ╲", coat_col)
        canvas.text(cx - 4, cy + 1, "╝     ╚", blade_col)
        return

    if pose == "twirl":
        # Happy spin on one skate!
        canvas.put(cx - 4, cy - 3, "♪", FG_MAGENTA + BOLD)
        canvas.put(cx + 4, cy - 3, "★", FG_YELLOW + BOLD)
        canvas.text(cx - 2, cy - 3, "╲│╱", antler_col)
        canvas.text(cx - 2, cy - 2, "(^ )", coat_col)
        canvas.put(cx + 2, cy - 2, "●", nose_col)
        canvas.text(cx - 3, cy - 1, f"{scarf_wave}=██=", coat_col)
        canvas.text(cx - 3, cy - 1, f"{scarf_wave}=", scarf_col)
        canvas.text(cx - 1, cy, "│╱", coat_col)
        canvas.text(cx - 1, cy + 1, "╚═╝", blade_col)
        return

    # Standard / wobble / glide / step
    lean = 0
    if pose == "wobble":
        lean = -1 if (tick % 4) < 2 else 1
        canvas.put(cx + 4, cy - 3, "?", FG_YELLOW + BOLD)
    elif pose == "glide":
        canvas.put(cx - 5, cy - 1, "·", FG_WHITE)

    if facing >= 0:
        # Facing right
        canvas.text(cx - 1 + lean, cy - 3, "╲│╱", antler_col)
        canvas.text(cx - 1 + lean, cy - 2, "(^ )", coat_col)
        canvas.put(cx + 3 + lean, cy - 2, "●", nose_col)
        canvas.text(cx - 4, cy - 1, f"{scarf_wave}=███", coat_col)
        canvas.text(cx - 4, cy - 1, f"{scarf_wave}=", scarf_col)
        if pose == "glide":
            canvas.text(cx - 2, cy, "/   \\", coat_col)
            canvas.text(cx - 3, cy + 1, "╚═╝ ╚═╝", blade_col)
        else:
            canvas.text(cx - 2, cy, "│   │", coat_col)
            canvas.text(cx - 2, cy + 1, "╚═╝╚═╝", blade_col)
    else:
        # Facing left
        canvas.text(cx - 2 + lean, cy - 3, "╲│╱", antler_col)
        canvas.text(cx - 2 + lean, cy - 2, "( ^)", coat_col)
        canvas.put(cx - 3 + lean, cy - 2, "●", nose_col)
        canvas.text(cx - 2, cy - 1, f"███={scarf_wave}", coat_col)
        canvas.text(cx + 2, cy - 1, f"={scarf_wave}", scarf_col)
        if pose == "glide":
            canvas.text(cx - 2, cy, "/   \\", coat_col)
            canvas.text(cx - 3, cy + 1, "╚═╝ ╚═╝", blade_col)
        else:
            canvas.text(cx - 2, cy, "│   │", coat_col)
            canvas.text(cx - 2, cy + 1, "╚═╝╚═╝", blade_col)


def draw_snow(canvas: Canvas, tick: int) -> None:
    """Overlay gently falling snowflakes in the sky and upper pond."""
    for base_x, speed_y, phase, ch in SNOWFLAKES:
        y = int((tick * speed_y + phase) % 14)
        x = (base_x + int(math.sin((tick + phase) * 0.35) * 2)) % WIDTH
        if canvas.chars[y][x] in (" ", "·", "~"):
            canvas.put(x, y, ch, FG_WHITE)


def scene_state(tick: int) -> Tuple[int, int, str, int, str, int]:
    """Compute (x, y, pose, facing, caption, balance_level) for a 96-tick story loop."""
    t = tick % 96
    if t < 14:
        # Phase 1: Stepping onto the pond
        x = 12 + t // 2
        y = 12
        return x, y, "step", 1, 'Pip: "Okay... one hoof at a time!"', 2
    if t < 28:
        # Phase 2: Wobbling in the middle
        x = 19 + (t - 14) // 2
        y = 12 + (1 if (t % 6) < 3 else 0)
        return x, y, "wobble", 1, 'Pip: "Whoa—the ice is so slippery!"', 1
    if t < 40:
        # Phase 3: Slipping!
        x = 26 + (t - 28) // 2
        y = 13
        return x, y, "slip", 1, 'Pip: "WAAAH! Balance! Balance!"', 1
    if t < 54:
        # Phase 4: Soft tumble on the pond
        return 32, 13, "tumble", 1, 'Pip: "*poof!* ...haha, soft landing!"', 2
    if t < 74:
        # Phase 5: Confident glide!
        progress = t - 54
        x = 32 + int(math.sin(progress * 0.16) * 12)
        y = 12 + int(math.cos(progress * 0.25) * 1.2)
        facing = 1 if math.cos(progress * 0.16) >= 0 else -1
        return x, y, "glide", facing, 'Pip: "Wheee! I\'m skating!!"', 4
    if t < 86:
        # Phase 6: Graceful twirl!
        x = 30
        y = 12
        return x, y, "twirl", 1, 'Pip: "Ta-da! Look at that spin!"', 5
    # Phase 7: Glide back toward start for seamless loop
    progress = t - 86
    x = 30 - progress * 2
    y = 12
    return x, y, "glide", -1, 'Pip: "One more lap around the pond!"', 5


def draw_status_bar(canvas: Canvas, caption: str, balance: int) -> None:
    """Draw the bottom status line (row 17) within 60 columns."""
    meter = "■" * balance + "□" * (5 - balance)
    right = f"Balance [{meter}]"
    left_max = WIDTH - len(right) - 1
    left = caption[:left_max].ljust(left_max)
    canvas.text(0, HEIGHT - 1, left, FG_WHITE + BOLD)
    canvas.text(left_max + 1, HEIGHT - 1, right, FG_CYAN + BOLD)


def render_frame(tick: int, trail: List[Tuple[int, int]]) -> str:
    """Build and render a single 60x18 frame for the given tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_background(canvas, tick)

    x, y, pose, facing, caption, balance = scene_state(tick)
    if pose in ("glide", "slip", "twirl"):
        trail.append((x, y + 1))

    draw_skate_trails(canvas, trail)
    draw_reindeer(canvas, x, y, pose, facing, tick)
    draw_snow(canvas, tick)
    draw_status_bar(canvas, caption, balance)
    return canvas.render()


def run_once() -> None:
    """Print one finished color frame (at most 60x18) and exit."""
    trail: List[Tuple[int, int]] = []
    # Warm up trail up to tick 64 (confident glide with carved ice tracks)
    for t in range(54, 65):
        x, y, pose, _, _, _ = scene_state(t)
        if pose == "glide":
            trail.append((x, y + 1))
    frame = render_frame(64, trail)
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()


def run_animation(frame_delay: float = 0.14) -> None:
    """Run the continuous terminal animation until interrupted (Ctrl+C)."""
    running = True

    def handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, handle_sigterm)

    trail: List[Tuple[int, int]] = []
    tick = 0
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while running:
            frame = render_frame(tick, trail)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            tick += 1
            if tick % 96 == 0:
                trail.clear()
            time.sleep(frame_delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(
        description="A reindeer learning to ice skate on a pond."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
