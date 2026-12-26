"""A sack of toys that hops across a cozy Christmas room."""

from __future__ import annotations

import argparse
import math
import sys
import time

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

# Standard and bright ANSI foreground colors
FG_BLACK = "\x1b[30m"
FG_RED = "\x1b[31m"
FG_GREEN = "\x1b[32m"
FG_YELLOW = "\x1b[33m"
FG_BLUE = "\x1b[34m"
FG_MAGENTA = "\x1b[35m"
FG_CYAN = "\x1b[36m"
FG_WHITE = "\x1b[37m"

FG_BRIGHT_BLACK = "\x1b[90m"
FG_BRIGHT_RED = "\x1b[91m"
FG_BRIGHT_GREEN = "\x1b[92m"
FG_BRIGHT_YELLOW = "\x1b[93m"
FG_BRIGHT_BLUE = "\x1b[94m"
FG_BRIGHT_MAGENTA = "\x1b[95m"
FG_BRIGHT_CYAN = "\x1b[96m"
FG_BRIGHT_WHITE = "\x1b[97m"


class Canvas:
    """Fixed-size 60x18 character and ANSI-style grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.styles: list[list[str]] = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.styles[y][x] = style

    def draw_text(self, x: int, y: int, text: str, style: str = "") -> None:
        for i, ch in enumerate(text):
            if ch != "\n":
                self.put(x + i, y, ch, style)

    def draw_sprite(
        self,
        x: int,
        y: int,
        rows: list[str],
        color_fn,
        opaque_interior: bool = False,
    ) -> None:
        """Draw a multi-line sprite. Spaces outside bounds are transparent."""
        for dy, row in enumerate(rows):
            if opaque_interior:
                non_space = [i for i, c in enumerate(row) if c != " "]
                left = non_space[0] if non_space else len(row)
                right = non_space[-1] if non_space else -1
            else:
                left = len(row)
                right = -1
            for dx, ch in enumerate(row):
                if ch != " ":
                    self.put(x + dx, y + dy, ch, color_fn(dx, dy, ch))
                elif opaque_interior and dy >= 2 and left < dx < right:
                    self.put(x + dx, y + dy, " ", "")

    def render(self) -> str:
        """Render the grid to a string with minimal ANSI reset/style codes."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            current_style = ""
            for x in range(self.width):
                style = self.styles[y][x]
                ch = self.chars[y][x]
                if style != current_style:
                    if current_style:
                        parts.append(RESET)
                    if style:
                        parts.append(style)
                    current_style = style
                parts.append(ch)
            if current_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def draw_room(canvas: Canvas, tick: int) -> None:
    """Draw the cozy 60x18 Christmas room background."""
    # Top wall trim & fairy lights
    for x in range(WIDTH):
        canvas.put(x, 0, "─", FG_BRIGHT_BLACK)
    light_colors = [FG_BRIGHT_RED, FG_BRIGHT_YELLOW, FG_BRIGHT_GREEN, FG_BRIGHT_CYAN]
    for x in range(2, WIDTH - 2, 4):
        color = light_colors[(x // 4 + tick // 6) % len(light_colors)]
        bulb = "*" if (x // 4 + tick // 4) % 2 == 0 else "o"
        canvas.put(x, 0, bulb, BOLD + color)

    # Window on the left (x: 2..15, y: 2..8)
    canvas.draw_text(2, 2, "┌────────────┐", FG_YELLOW)
    for y in range(3, 8):
        canvas.put(2, y, "│", FG_YELLOW)
        canvas.put(15, y, "│", FG_YELLOW)
        for x in range(3, 15):
            canvas.put(x, y, " ", "")
        canvas.put(8, y, "│", FG_YELLOW)
    canvas.draw_text(2, 8, "└────────────┘", FG_YELLOW)
    canvas.draw_text(3, 5, "─────┼──────", FG_YELLOW)

    # Crescent moon & twinkling stars / falling snow inside window
    canvas.put(12, 3, ")", BOLD + FG_BRIGHT_YELLOW)
    snow_positions = [
        (4, 3), (6, 4), (10, 4), (5, 6), (13, 6), (7, 7), (11, 7), (4, 7),
    ]
    for idx, (sx, sy) in enumerate(snow_positions):
        fall_y = 3 + ((sy - 3 + (tick // 5) + idx) % 5)
        if fall_y == 5 or sx == 8:
            continue
        if (sx, fall_y) == (12, 3):
            continue
        ch = "*" if (idx + tick // 4) % 3 == 0 else "·"
        style = FG_BRIGHT_WHITE if ch == "*" else FG_CYAN
        canvas.put(sx, fall_y, ch, style)

    # Fireplace & mantelpiece in the center (x: 20..39, y: 4..12)
    canvas.draw_text(20, 4, "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄", FG_YELLOW)
    canvas.draw_text(21, 5, "│  ┌──────────┐  │", FG_RED)
    for y in range(6, 13):
        canvas.draw_text(21, y, "│  │          │  │", FG_RED)
    # Stockings hanging from mantel
    canvas.draw_text(22, 5, "┐", BOLD + FG_WHITE)
    canvas.draw_text(22, 6, "╰", BOLD + FG_BRIGHT_RED)
    canvas.draw_text(36, 5, "┐", BOLD + FG_WHITE)
    canvas.draw_text(36, 6, "╰", BOLD + FG_BRIGHT_GREEN)

    # Garland on mantel
    for x in range(21, 39, 2):
        canvas.put(x, 4, "~", BOLD + FG_GREEN)
        if x + 1 < 39:
            canvas.put(x + 1, 4, "•", BOLD + FG_BRIGHT_RED)

    # Crackling fire inside hearth (x: 25..33, y: 9..12)
    for y in range(6, 13):
        for x in range(25, 34):
            canvas.put(x, y, " ", "")
    flame_phase = (tick // 2) % 3
    flame_rows = [
        ("  ^   ^  ", FG_BRIGHT_YELLOW),
        (" /^\\ /^\\ ", FG_BRIGHT_RED),
        ("/~*~*~*~\\", FG_YELLOW),
        ("▀▀▀▀▀▀▀▀▀", FG_BRIGHT_BLACK),
    ]
    if flame_phase == 1:
        flame_rows[0] = (" ^   ^   ", FG_BRIGHT_YELLOW)
        flame_rows[1] = ("/^\\ /^\\  ", FG_BRIGHT_RED)
    elif flame_phase == 2:
        flame_rows[0] = ("   ^   ^ ", FG_BRIGHT_YELLOW)
        flame_rows[1] = ("  /^\\ /^\\", FG_BRIGHT_RED)
    for dy, (row, color) in enumerate(flame_rows):
        canvas.draw_text(25, 9 + dy, row, BOLD + color)

    # Christmas tree on the right (x: 43..56, y: 2..13)
    star_style = BOLD + (FG_BRIGHT_YELLOW if (tick // 3) % 2 == 0 else FG_YELLOW)
    canvas.put(49, 2, "★", star_style)
    tree_rows = [
        (48, 3, "/^\\"),
        (47, 4, "/o^o\\"),
        (46, 5, "/^*^*^\\"),
        (45, 6, "/o^*^o^\\"),
        (44, 7, "/^*^o^*^*\\"),
        (43, 8, "/o^*^*^o^*o\\"),
        (42, 9, "/^*^o^*^*^o^*\\"),
        (42, 10, "▀▀▀▀▀▀██▀▀▀▀▀▀"),
        (48, 11, "██"),
        (48, 12, "██"),
    ]
    ornament_colors = [FG_BRIGHT_RED, FG_BRIGHT_CYAN, FG_BRIGHT_YELLOW, FG_BRIGHT_MAGENTA]
    for tx, ty, row in tree_rows:
        for i, ch in enumerate(row):
            if ch in ("o", "*"):
                color = ornament_colors[(tx + ty + i + tick // 5) % len(ornament_colors)]
                canvas.put(tx + i, ty, ch, BOLD + color)
            elif ch == "█":
                canvas.put(tx + i, ty, ch, FG_YELLOW)
            elif ch == "▀":
                canvas.put(tx + i, ty, ch, FG_GREEN)
            else:
                canvas.put(tx + i, ty, ch, BOLD + FG_GREEN)

    # Small wrapped gifts under the tree
    canvas.draw_text(42, 12, "┌──┐", BOLD + FG_BRIGHT_CYAN)
    canvas.draw_text(42, 13, "└──┘", BOLD + FG_BRIGHT_CYAN)
    canvas.draw_text(52, 12, "┌───┐", BOLD + FG_BRIGHT_MAGENTA)
    canvas.draw_text(52, 13, "└───┘", BOLD + FG_BRIGHT_MAGENTA)

    # Wooden floor & cozy rug (rows 13..17)
    for x in range(WIDTH):
        canvas.put(x, 13, "─", FG_YELLOW)
    for y in range(14, HEIGHT):
        for x in range(WIDTH):
            canvas.put(x, y, " ", "")
    for x in range(0, WIDTH, 15):
        canvas.put(x, 14, "┬", DIM + FG_YELLOW)
        canvas.put(x, 17, "┴", DIM + FG_YELLOW)
    for x in range(WIDTH):
        canvas.put(x, 17, "─", DIM + FG_YELLOW)

    # Cozy rug in the middle (x: 16..42, y: 14..16)
    canvas.draw_text(16, 14, "╔═════════════════════════╗", FG_RED)
    canvas.draw_text(16, 15, "║ ░░░░░░░░░░░░░░░░░░░░░░░ ║", FG_BRIGHT_RED)
    canvas.draw_text(16, 16, "╚═════════════════════════╝", FG_RED)


def sack_sprite(phase: str, facing_right: bool) -> list[str]:
    """Return ASCII/Unicode rows for the toy sack in a given hop phase."""
    if phase == "squash":
        # Landed / crouching to spring
        if facing_right:
            return [
                "  /\\ * ┌─┐  ",
                "  ||\\o/│█│  ",
                " ╭──═════──╮",
                "╭╯  TOYS!  ╰╮",
                "│  ★  ♦  ●  │",
                "╰───────────╯",
            ]
        return [
            "  ┌─┐ * /\\  ",
            "  │█│\\o/||  ",
            " ╭──═════──╮",
            "╭╯  TOYS!  ╰╮",
            "│  ●  ♦  ★  │",
            "╰───────────╯",
        ]
    if phase == "stretch":
        # Mid-air / peak of hop
        if facing_right:
            return [
                "   /\\ ★ ┌┐  ",
                "   ||\\o/││  ",
                "  ╭─═════─╮ ",
                "  │ TOYS! │ ",
                "  │ ★ ♦ ● │ ",
                "  │       │ ",
                "  ╰───────╯ ",
            ]
        return [
            "  ┌┐ ★ /\\   ",
            "  ││\\o/||   ",
            " ╭─═════─╮  ",
            " │ TOYS! │  ",
            " │ ● ♦ ★ │  ",
            " │       │  ",
            " ╰───────╯  ",
        ]
    # Normal airborne / rising-falling
    if facing_right:
        return [
            "  /\\ ★ ┌─┐  ",
            "  ||\\o/│█│  ",
            "  ╭─═════─╮ ",
            " ╭╯ TOYS! ╰╮",
            " │ ★  ♦  ● │",
            " ╰─────────╯",
        ]
    return [
        "  ┌─┐ ★ /\\  ",
        "  │█│\\o/||  ",
        " ╭─═════─╮  ",
        "╭╯ TOYS! ╰╮ ",
        "│ ●  ♦  ★ │ ",
        "╰─────────╯ ",
    ]


def sack_color(dx: int, dy: int, ch: str) -> str:
    """Colorize each character of the hopping toy sack."""
    if dy <= 1:
        if ch in ("/", "\\", "|") and dx < 5:
            return BOLD + FG_BRIGHT_RED  # Candy cane / ribbon
        if ch in ("/", "\\", "|"):
            return BOLD + FG_BRIGHT_CYAN  # Toy block / robot
        if ch == "█":
            return BOLD + FG_BRIGHT_GREEN
        if ch == "o":
            return BOLD + FG_BRIGHT_YELLOW  # Teddy bear head
        return BOLD + FG_BRIGHT_YELLOW
    if ch == "═":
        return BOLD + FG_BRIGHT_YELLOW  # Golden tie rope
    if ch in "TOYS!":
        return BOLD + FG_BRIGHT_WHITE
    if ch == "★":
        return BOLD + FG_BRIGHT_YELLOW
    if ch == "♦":
        return BOLD + FG_BRIGHT_GREEN
    if ch == "●":
        return BOLD + FG_BRIGHT_CYAN
    return BOLD + FG_BRIGHT_RED  # Plush red sack body


def compute_sack_pose(tick: int) -> tuple[int, int, str, bool, int]:
    """Compute (x, y, phase, facing_right, hop_height) for the given tick.

    The sack hops in 3 parabolic arcs across the room (x=3..43),
    then hops back (x=43..3) in a 120-tick cycle.
    """
    cycle = 120
    t = tick % cycle
    half = cycle // 2  # 60 ticks per crossing
    hops_per_crossing = 3
    ticks_per_hop = half // hops_per_crossing  # 20 ticks per hop

    if t < half:
        facing_right = True
        progress = t / half
    else:
        facing_right = False
        progress = 1.0 - (t - half) / half

    min_x = 3
    max_x = 43
    x = round(min_x + progress * (max_x - min_x))

    hop_t = (t % ticks_per_hop) / ticks_per_hop  # 0.0 .. <1.0
    # Brief squash at start/end of each hop
    if hop_t < 0.15 or hop_t > 0.88:
        hop_height = 0
        phase = "squash"
    else:
        # Normalized arc over [0.15, 0.88]
        arc_u = (hop_t - 0.15) / (0.88 - 0.15)
        hop_height = round(4.5 * math.sin(math.pi * arc_u))
        phase = "stretch" if hop_height >= 3 else "normal"

    sprite = sack_sprite(phase, facing_right)
    ground_bottom_y = 15
    y = ground_bottom_y - len(sprite) + 1 - hop_height
    return x, y, phase, facing_right, hop_height


def draw_sack_and_effects(canvas: Canvas, tick: int) -> None:
    """Draw the shadow, motion/landing sparkles, and hopping sack."""
    x, y, phase, facing_right, hop_height = compute_sack_pose(tick)
    sprite = sack_sprite(phase, facing_right)

    # Dynamic shadow on the floor/rug at row 15
    center_x = x + 6
    if hop_height == 0:
        canvas.draw_text(center_x - 4, 15, "▄▄▄▄▄▄▄▄▄", DIM + FG_BLACK)
        # Little landing puff
        canvas.put(x, 14, "*", BOLD + FG_BRIGHT_YELLOW)
        canvas.put(x + 12, 14, "*", BOLD + FG_BRIGHT_YELLOW)
    elif hop_height <= 2:
        canvas.draw_text(center_x - 3, 15, "───────", FG_BRIGHT_BLACK)
    else:
        canvas.draw_text(center_x - 1, 15, "───", DIM + FG_BRIGHT_BLACK)
        # Sparkle trail behind the soaring sack
        trail_x = x - 1 if facing_right else x + 12
        canvas.put(trail_x, y + 3, "✦", BOLD + FG_BRIGHT_YELLOW)
        canvas.put(trail_x + (-2 if facing_right else 2), y + 4, "·", FG_BRIGHT_CYAN)

    canvas.draw_sprite(x, y, sprite, sack_color, opaque_interior=True)


def render_frame(tick: int) -> str:
    """Render a complete 60x18 frame for the given animation tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_room(canvas, tick)
    draw_sack_and_effects(canvas, tick)
    return canvas.render()


def run_once() -> None:
    """Print one finished hero frame and exit."""
    # Tick 13 is near the peak of hop 1, with the shadow cleanly on the rug
    print(render_frame(13))


def run_animation(fps: float = 12.0) -> None:
    """Run the endless hopping animation until Ctrl+C."""
    delay = 1.0 / fps
    tick = 0
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(tick)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A sack of toys that hops across a cozy Christmas room."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
