"""A goldfish bowl with a miniature Christmas tree inside."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
DEFAULT_ONCE_FRAME = 39

# ANSI escape sequences
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Standard + 256-color ANSI codes for rich terminal colors
GLASS = "\033[96m"          # Bright cyan for glass bowl
WATER = "\033[36m"          # Cyan for water surface & ripples
WATER_DIM = "\033[2;36m"    # Dim cyan for bubbles / caustics
TREE_GREEN = "\033[32m"     # Green for Christmas tree
TREE_BRIGHT = "\033[92m"    # Bright green highlights
TRUNK = "\033[33m"          # Brown/yellow for trunk
STAR_GOLD = "\033[1;93m"    # Bright bold yellow for tree star
ORN_RED = "\033[1;91m"      # Bright red ornament
ORN_GOLD = "\033[1;93m"     # Bright gold ornament
ORN_BLUE = "\033[1;94m"     # Bright blue ornament
ORN_MAG = "\033[1;95m"      # Bright magenta ornament
FISH_ORANGE = "\033[1;38;5;208m"  # Bright orange goldfish
FISH_GOLD = "\033[1;93m"    # Gold fin accent
PEBBLE_1 = "\033[33m"       # Sand/amber pebble
PEBBLE_2 = "\033[37m"       # Light gray pebble
PEBBLE_3 = "\033[31m"       # Terracotta pebble
TABLE_WOOD = "\033[38;5;94m"  # Warm brown tabletop
TABLE_TOP = "\033[33m"      # Table highlight
SNOW_COLOR = "\033[37m"     # Soft white snow/sparkles
TEXT_DIM = "\033[2;37m"     # Subtle caption

# Bowl geometry: (row, left_x, right_x, left_char, right_char)
BOWL_ROWS: list[tuple[int, int, int, str, str]] = [
    (1, 15, 44, "╭", "╮"),
    (2, 13, 46, "╱", "╲"),
    (3, 11, 48, "╱", "╲"),
    (4, 10, 49, "│", "│"),
    (5, 9, 50, "│", "│"),
    (6, 9, 50, "│", "│"),
    (7, 9, 50, "│", "│"),
    (8, 9, 50, "│", "│"),
    (9, 9, 50, "│", "│"),
    (10, 9, 50, "│", "│"),
    (11, 10, 49, "│", "│"),
    (12, 11, 48, "╲", "╱"),
    (13, 13, 46, "╲", "╱"),
    (14, 15, 44, "╰", "╯"),
]

BOWL_BOUNDS: dict[int, tuple[int, int]] = {
    row: (lx, rx) for row, lx, rx, _, _ in BOWL_ROWS
}

TREE_CENTER_X = 29

# Ambient snowflakes outside the bowl: (x, base_y, speed, phase)
SNOWFLAKES: list[tuple[int, int, float, int]] = [
    (3, 0, 0.25, 0),
    (7, 4, 0.20, 3),
    (5, 9, 0.30, 7),
    (53, 1, 0.25, 2),
    (56, 6, 0.20, 5),
    (52, 11, 0.30, 9),
    (11, 0, 0.18, 4),
    (48, 0, 0.22, 6),
]

# Bubbles rising inside the bowl: (x, start_y, stop_y, speed, phase)
BUBBLES: list[tuple[int, int, int, float, int]] = [
    (22, 12, 3, 0.45, 0),
    (25, 11, 3, 0.35, 5),
    (34, 12, 3, 0.40, 2),
    (37, 10, 3, 0.50, 8),
    (18, 12, 3, 0.30, 4),
    (41, 12, 3, 0.38, 11),
]


class Canvas:
    """Fixed-size 2D character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def put_text(self, x: int, y: int, text: str, color: str = "") -> None:
        """Place a string horizontally starting at (x, y)."""
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def render(self) -> list[str]:
        """Render the canvas into ANSI-colored lines (at most WIDTH visible cols)."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            # Trim trailing spaces for cleaner output
            last_non_space = -1
            for x in range(self.width - 1, -1, -1):
                if row_chars[x] != " ":
                    last_non_space = x
                    break
            if last_non_space == -1:
                lines.append("")
                continue

            parts: list[str] = []
            current_color = ""
            for x in range(last_non_space + 1):
                c = row_colors[x]
                if c != current_color:
                    if current_color:
                        parts.append(RESET)
                    if c:
                        parts.append(c)
                    current_color = c
                parts.append(row_chars[x])
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def draw_snow(canvas: Canvas, frame: int) -> None:
    """Draw gentle twinkling snow outside the bowl."""
    for x, base_y, speed, phase in SNOWFLAKES:
        y = (base_y + int((frame + phase) * speed)) % 14
        # Only draw outside the bowl
        bounds = BOWL_BOUNDS.get(y)
        if bounds is not None:
            lx, rx = bounds
            if lx - 1 <= x <= rx + 1:
                continue
        glyph = "*" if (frame + phase) % 6 < 3 else "."
        canvas.put(x, y, glyph, SNOW_COLOR)


def draw_bowl_back(canvas: Canvas, frame: int) -> None:
    """Draw the bowl glass outline, water surface, pebbles, and tabletop."""
    # Top rim & bottom base
    for x in range(16, 44):
        canvas.put(x, 1, "─", GLASS)
        canvas.put(x, 14, "─", GLASS)

    for row, lx, rx, lc, rc in BOWL_ROWS:
        canvas.put(lx, row, lc, GLASS)
        canvas.put(rx, row, rc, GLASS)

    # Glass highlight reflection on upper-left curve
    canvas.put(13, 4, "(", WATER_DIM)
    canvas.put(12, 5, "(", WATER_DIM)
    canvas.put(12, 6, ":", WATER_DIM)

    # Animated water surface at row 2
    for x in range(14, 46):
        wave = (x + frame // 2) % 4
        ch = "~" if wave in (0, 1) else ("≈" if wave == 2 else "-")
        canvas.put(x, 2, ch, WATER)

    # Gravel / pebbles at row 13
    pebble_pattern = "o.O°o.oO.°o.O°o.oO.°o.O°o.oO.°"
    pebble_colors = [PEBBLE_1, PEBBLE_2, PEBBLE_3, PEBBLE_1, PEBBLE_2]
    for i, x in enumerate(range(15, 45)):
        ch = pebble_pattern[i % len(pebble_pattern)]
        col = pebble_colors[i % len(pebble_colors)]
        canvas.put(x, 13, ch, col)

    # Small swaying water plants on left & right of the tree
    sway = "(" if (frame // 4) % 2 == 0 else ")"
    inv_sway = ")" if sway == "(" else "("
    canvas.put(17, 12, sway, TREE_GREEN)
    canvas.put(17, 11, inv_sway, TREE_BRIGHT)
    canvas.put(18, 12, inv_sway, TREE_GREEN)

    canvas.put(41, 12, inv_sway, TREE_GREEN)
    canvas.put(41, 11, sway, TREE_BRIGHT)
    canvas.put(42, 12, sway, TREE_GREEN)

    # Cozy wooden table at rows 15-16
    for x in range(6, 54):
        canvas.put(x, 15, "═", TABLE_TOP)
    canvas.put(5, 15, "╔", TABLE_TOP)
    canvas.put(54, 15, "╗", TABLE_TOP)
    canvas.put(8, 16, "║", TABLE_WOOD)
    canvas.put(51, 16, "║", TABLE_WOOD)

    # Small festive gift box on the right side of the table
    canvas.put(49, 12, "v", ORN_GOLD)
    canvas.put_text(48, 13, "╭─╮", ORN_RED)
    canvas.put_text(48, 14, "│+│", ORN_GOLD)

    # Subtle caption on row 17
    caption = "Miniature Christmas Tree in a Goldfish Bowl"
    start_x = (WIDTH - len(caption)) // 2
    canvas.put_text(start_x, 17, caption, TEXT_DIM)


def draw_bubbles(canvas: Canvas, frame: int) -> None:
    """Draw rising underwater bubbles."""
    for x, start_y, stop_y, speed, phase in BUBBLES:
        span = start_y - stop_y + 1
        progress = int((frame + phase) * speed) % span
        y = start_y - progress
        wobble = 1 if ((frame + phase) // 3) % 2 == 0 else 0
        bx = x + wobble
        # Keep inside bowl
        bounds = BOWL_BOUNDS.get(y)
        if bounds is None:
            continue
        lx, rx = bounds
        if not (lx + 1 < bx < rx - 1):
            continue
        glyph = "°" if y < 6 else ("o" if progress % 2 == 0 else "·")
        canvas.put(bx, y, glyph, WATER_DIM)


def draw_tree(canvas: Canvas, frame: int) -> None:
    """Draw the miniature Christmas tree inside the bowl."""
    # Twinkling star at top (row 4)
    star_ch = "*" if (frame // 3) % 2 == 0 else "+"
    canvas.put(TREE_CENTER_X, 4, star_ch, STAR_GOLD)
    if (frame // 3) % 2 == 0:
        canvas.put(TREE_CENTER_X - 1, 4, "·", STAR_GOLD)
        canvas.put(TREE_CENTER_X + 1, 4, "·", STAR_GOLD)

    # Tree tiers (rows 5..11)
    # Row 5: width 3
    # Row 6: width 5
    # Row 7: width 7
    # Row 8: width 9
    # Row 9: width 11
    # Row 10: width 13
    # Row 11: width 15 (base boughs)
    ornament_colors = [ORN_RED, ORN_GOLD, ORN_BLUE, ORN_MAG]
    for idx, row in enumerate(range(5, 12)):
        half = idx + 1
        left = TREE_CENTER_X - half
        right = TREE_CENTER_X + half
        canvas.put(left, row, "/", TREE_GREEN)
        canvas.put(right, row, "\\", TREE_GREEN)
        for x in range(left + 1, right):
            offset = x - left
            # Place twinkling ornaments at regular intervals
            if (row + offset) % 4 == 0:
                color_idx = (row + offset + frame // 4) % len(ornament_colors)
                ch = "o" if (frame // 3 + offset) % 2 == 0 else "*"
                canvas.put(x, row, ch, ornament_colors[color_idx])
            elif row == 11:
                canvas.put(x, row, "_", TREE_GREEN)
            else:
                ch = "^" if (x + row) % 2 == 0 else "·"
                col = TREE_BRIGHT if ch == "^" else TREE_GREEN
                canvas.put(x, row, ch, col)

    # Trunk at row 12
    canvas.put_text(TREE_CENTER_X - 1, 12, "|_|", TRUNK)


def fish_pose(frame: int) -> tuple[int, int, bool, bool]:
    """Compute goldfish (x, y, facing_right, in_front_of_tree) for a given frame."""
    # Smooth elliptical loop around the tree
    angle = (frame % 48) * (2.0 * math.pi / 48.0)
    cx = TREE_CENTER_X - 3
    cy = 8.0
    x = round(cx + 12.0 * math.cos(angle))
    y = round(cy + 2.2 * math.sin(2.0 * angle))
    # Derivative of cos(angle) is -sin(angle): moving left when sin > 0, right when sin < 0
    facing_right = math.sin(angle) < 0
    # In front of tree on the lower half of the loop or when moving right
    in_front = facing_right
    return x, y, facing_right, in_front


def draw_fish(canvas: Canvas, x: int, y: int, facing_right: bool, frame: int) -> None:
    """Draw the animated goldfish at (x, y)."""
    tail_flap = (frame // 2) % 2 == 0
    if facing_right:
        sprite = "><((°>" if tail_flap else ">~((°>"
        eye_idx = 4
    else:
        sprite = "<°))><" if tail_flap else "<°))~<"
        eye_idx = 1

    bounds = BOWL_BOUNDS.get(y)
    if bounds is None:
        return
    lx, rx = bounds

    for i, ch in enumerate(sprite):
        px = x + i
        if lx + 1 <= px <= rx - 1:
            color = FISH_GOLD if i == eye_idx else FISH_ORANGE
            canvas.put(px, y, ch, color)


def render_frame(frame: int) -> str:
    """Build and render a single animation frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_snow(canvas, frame)
    draw_bowl_back(canvas, frame)
    draw_bubbles(canvas, frame)

    fx, fy, facing_right, in_front = fish_pose(frame)
    if not in_front:
        draw_fish(canvas, fx, fy, facing_right, frame)
    draw_tree(canvas, frame)
    if in_front:
        draw_fish(canvas, fx, fy, facing_right, frame)

    return "\n".join(canvas.render())


def run_once(frame: int = DEFAULT_ONCE_FRAME) -> None:
    """Print one finished frame in color and exit."""
    sys.stdout.write(render_frame(frame) + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the continuous terminal animation until Ctrl+C."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_sigint)

    # Clear screen and hide cursor
    sys.stdout.write("\033[2J\033[?25l")
    sys.stdout.flush()
    frame = 0
    try:
        while not stop:
            output = render_frame(frame)
            # Move cursor home and overwrite; avoid trailing newline on last line
            sys.stdout.write("\033[H\033[J" + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(0.15)
    except KeyboardInterrupt:
        pass
    finally:
        # Show cursor and reset colors cleanly
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A goldfish bowl with a miniature Christmas tree inside."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
