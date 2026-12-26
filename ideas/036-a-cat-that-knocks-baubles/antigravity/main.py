"""A cat that knocks baubles off the Christmas tree one by one."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
FLOOR_Y = 16
TREE_CENTER_X = 39

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
RED = "\x1b[31m"
BRIGHT_RED = "\x1b[91m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
MAGENTA = "\x1b[35m"
BRIGHT_MAGENTA = "\x1b[95m"
BLUE = "\x1b[34m"
BRIGHT_BLUE = "\x1b[94m"
WHITE = "\x1b[37m"
BRIGHT_WHITE = "\x1b[97m"


@dataclass
class Bauble:
    """A single ornament on the tree that can be knocked off."""

    id: int
    tree_x: int
    tree_y: int
    color: str
    symbol: str
    floor_x: int
    state: str = "on_tree"  # "on_tree", "falling", "fallen"
    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    bounce_count: int = 0

    def __post_init__(self) -> None:
        self.x = float(self.tree_x)
        self.y = float(self.tree_y)


class Canvas:
    """Fixed-size 60x18 character + ANSI style buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.styles: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        """Draw a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.styles[y][x] = style

    def text(self, x: int, y: int, s: str, style: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, style)

    def render(self) -> str:
        """Render the canvas to an ANSI-colored string of exactly `height` lines."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_styles = self.styles[y]
            parts: list[str] = []
            cur_style = ""
            for x in range(self.width):
                st = row_styles[x]
                if st != cur_style:
                    if cur_style:
                        parts.append(RESET)
                    if st:
                        parts.append(st)
                    cur_style = st
                parts.append(row_chars[x])
            if cur_style:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def create_baubles() -> list[Bauble]:
    """Create the initial set of baubles hanging on the tree."""
    # Ordered for dramatic progression across the tree tiers
    specs = [
        (0, TREE_CENTER_X - 6, 11, BRIGHT_RED, "●", 10),
        (1, TREE_CENTER_X - 4, 8, BRIGHT_CYAN, "●", 15),
        (2, TREE_CENTER_X - 5, 10, BRIGHT_MAGENTA, "●", 51),
        (3, TREE_CENTER_X - 2, 5, BRIGHT_YELLOW, "●", 7),
        (4, TREE_CENTER_X + 3, 8, BRIGHT_BLUE, "●", 55),
        (5, TREE_CENTER_X + 5, 11, BRIGHT_WHITE, "●", 20),
    ]
    return [Bauble(*spec) for spec in specs]


class Scene:
    """Simulation state for the cat knocking baubles off the tree."""

    def __init__(self) -> None:
        self.tick: int = 0
        self.baubles: list[Bauble] = create_baubles()
        self.cat_x: float = 6.0
        self.cat_y: float = float(FLOOR_Y - 3)  # top row of 3-row cat (13)
        self.cat_facing: int = 1  # 1 = right, -1 = left
        self.phase: str = "stalk"  # stalk, crouch, leap, swipe, watch, celebrate, reset_pause
        self.phase_tick: int = 0
        self.target_idx: int = 0
        self.status_msg: str = "The cat spots a shiny bauble..."

    def remaining_count(self) -> int:
        return sum(1 for b in self.baubles if b.state == "on_tree")

    def step(self) -> None:
        """Advance the animation by one frame."""
        self.tick += 1
        self.phase_tick += 1

        # Update any falling baubles
        for b in self.baubles:
            if b.state == "falling":
                b.vy += 0.35
                b.x += b.vx
                b.y += b.vy
                if b.y >= FLOOR_Y - 1:
                    b.y = float(FLOOR_Y - 1)
                    if b.bounce_count < 2 and abs(b.vy) > 0.6:
                        b.vy = -b.vy * 0.45
                        b.vx *= 0.7
                        b.bounce_count += 1
                    else:
                        b.vy = 0.0
                        b.vx = 0.0
                        b.x = float(b.floor_x)
                        b.state = "fallen"

        if self.target_idx >= len(self.baubles):
            if self.phase == "celebrate" and self.phase_tick >= 28:
                self._reset()
            elif self.phase != "celebrate":
                self.phase = "celebrate"
                self.phase_tick = 0
                self.status_msg = "Mission complete! All baubles conquered. :3"
            return

        target = self.baubles[self.target_idx]
        # Stand to the left of the tree/bauble, never overlapping the trunk
        stand_x = max(4.0, min(float(target.tree_x - 10), float(TREE_CENTER_X - 13)))

        if self.phase == "stalk":
            self.cat_facing = 1 if stand_x >= self.cat_x else -1
            dx = stand_x - self.cat_x
            if abs(dx) <= 0.8:
                self.cat_x = stand_x
                self.cat_facing = 1
                self.phase = "crouch"
                self.phase_tick = 0
                self.status_msg = "Wiggle wiggle... locking onto target..."
            else:
                self.cat_x += math.copysign(min(0.9, abs(dx)), dx)
                self.cat_y = float(FLOOR_Y - 3)

        elif self.phase == "crouch":
            if self.phase_tick >= 8:
                need_jump = target.tree_y < FLOOR_Y - 4
                if need_jump:
                    self.phase = "leap"
                    self.phase_tick = 0
                    self.status_msg = "Pounce!"
                else:
                    self.phase = "swipe"
                    self.phase_tick = 0
                    self._knock_target(target)

        elif self.phase == "leap":
            # Arc up to target.tree_y - 1 and back down
            peak_y = max(3.0, float(target.tree_y - 1))
            base_y = float(FLOOR_Y - 3)
            duration = 10
            t = self.phase_tick / duration
            if self.phase_tick == 5:
                self._knock_target(target)
            if t <= 0.5:
                frac = t * 2.0
                self.cat_y = base_y - (base_y - peak_y) * math.sin(frac * math.pi / 2)
            else:
                frac = (t - 0.5) * 2.0
                self.cat_y = peak_y + (base_y - peak_y) * (frac * frac)

            if self.phase_tick >= duration:
                self.cat_y = base_y
                self.phase = "watch"
                self.phase_tick = 0

        elif self.phase == "swipe":
            if self.phase_tick >= 6:
                self.phase = "watch"
                self.phase_tick = 0

        elif self.phase == "watch":
            if target.state == "fallen" and self.phase_tick >= 10:
                self.target_idx += 1
                if self.target_idx < len(self.baubles):
                    self.phase = "stalk"
                    self.phase_tick = 0
                    self.status_msg = "The cat eyes the next shiny bauble..."
                else:
                    self.phase = "celebrate"
                    self.phase_tick = 0
                    self.status_msg = "All baubles knocked off! Purrfect."

    def _knock_target(self, target: Bauble) -> None:
        """Knock a bauble off the tree."""
        if target.state == "on_tree":
            target.state = "falling"
            target.vy = -0.7
            # Push slightly toward its resting floor_x
            diff = target.floor_x - target.tree_x
            target.vx = max(-1.1, min(1.1, diff * 0.08))
            self.status_msg = "*BAP!* Down goes a bauble!"

    def _reset(self) -> None:
        """Re-hang the baubles for the next loop."""
        self.baubles = create_baubles()
        self.target_idx = 0
        self.cat_x = 5.0
        self.cat_y = float(FLOOR_Y - 3)
        self.phase = "stalk"
        self.phase_tick = 0
        self.status_msg = "Tree re-decorated! Here comes the cat again..."

    def render(self) -> str:
        """Draw the current scene onto a 60x18 Canvas."""
        c = Canvas(WIDTH, HEIGHT)
        self._draw_background(c)
        self._draw_header(c)
        self._draw_tree(c)
        self._draw_gifts(c)
        self._draw_baubles(c)
        self._draw_cat(c)
        self._draw_floor_and_footer(c)
        return c.render()

    def _draw_background(self, c: Canvas) -> None:
        stars = [
            (3, 2), (11, 4), (19, 2), (25, 6), (54, 3), (57, 7),
            (7, 8), (15, 10), (53, 11), (2, 12),
        ]
        for i, (sx, sy) in enumerate(stars):
            twinkle = (self.tick // 4 + i) % 3 == 0
            ch = "*" if twinkle else "."
            st = BRIGHT_YELLOW if twinkle else DIM + WHITE
            c.put(sx, sy, ch, st)

    def _draw_header(self, c: Canvas) -> None:
        left = self.remaining_count()
        total = len(self.baubles)
        title = "  *  Cat vs. Christmas Tree  *"
        counter = f"Baubles: {left}/{total}"
        c.text(1, 0, title, BOLD + BRIGHT_WHITE)
        c.text(WIDTH - len(counter) - 2, 0, counter, BRIGHT_YELLOW)

    def _draw_tree(self, c: Canvas) -> None:
        # Star on top
        star_style = BOLD + BRIGHT_YELLOW if self.tick % 4 < 2 else YELLOW
        c.put(TREE_CENTER_X, 1, "★", star_style)

        # Tiered pine branches (rows 2..12)
        tiers = [
            (2, 1, " "),
            (3, 2, "~"),
            (4, 3, " "),
            (5, 4, "_"),
            (6, 3, "~"),
            (7, 5, " "),
            (8, 7, "_"),
            (9, 5, "~"),
            (10, 7, " "),
            (11, 9, "~"),
            (12, 11, "_"),
        ]
        for y, half_w, fill in tiers:
            lx = TREE_CENTER_X - half_w
            rx = TREE_CENTER_X + half_w
            c.put(lx, y, "/", GREEN)
            c.put(rx, y, "\\", GREEN)
            for x in range(lx + 1, rx):
                if fill == "_":
                    c.put(x, y, "_", GREEN)
                elif fill == "~" and (x + y) % 3 == 0:
                    c.put(x, y, "~", BRIGHT_GREEN)
                elif (x * 3 + y) % 7 == 0:
                    c.put(x, y, "^", GREEN)

        # Trunk (rows 13..15)
        for y in range(13, FLOOR_Y):
            c.text(TREE_CENTER_X - 1, y, "| |", YELLOW)

    def _draw_gifts(self, c: Canvas) -> None:
        # Small gift boxes under the tree
        c.text(TREE_CENTER_X + 4, FLOOR_Y - 1, "[+]", BRIGHT_RED)
        c.text(TREE_CENTER_X + 8, FLOOR_Y - 1, "[#]", BRIGHT_CYAN)

    def _draw_baubles(self, c: Canvas) -> None:
        for b in self.baubles:
            bx = int(round(b.x))
            by = int(round(b.y))
            if b.state == "on_tree":
                c.put(bx, by, b.symbol, BOLD + b.color)
            elif b.state == "falling":
                c.put(bx, by, b.symbol, BOLD + b.color)
                # Little motion trail above
                if by - 1 >= 1:
                    c.put(bx, by - 1, "'", DIM + b.color)
            else:
                c.put(b.floor_x, FLOOR_Y - 1, b.symbol, b.color)

    def _draw_cat(self, c: Canvas) -> None:
        cx = int(round(self.cat_x))
        cy = int(round(self.cat_y))
        cat_style = BOLD + YELLOW  # Ginger cat

        tail = "~" if (self.tick // 3) % 2 == 0 else "-"

        if self.phase == "crouch":
            # Low ready-to-pounce pose
            c.text(cx + 1, cy + 1, "/\\_/\\", cat_style)
            c.text(cx, cy + 2, f"{tail}(o.o)_", cat_style)
            return

        if self.phase in ("swipe", "leap") and (
            self.phase == "swipe" or 3 <= self.phase_tick <= 7
        ):
            # Extended paw!
            c.text(cx + 1, cy, "/\\_/\\", cat_style)
            c.text(cx, cy + 1, "( >.< )__/", cat_style)
            c.text(cx, cy + 2, f"{tail}(_u_ )", cat_style)
            c.text(cx + 8, cy, "*bap!*", BOLD + BRIGHT_WHITE)
            return

        if self.phase == "celebrate":
            face = "^.^" if (self.tick // 4) % 2 == 0 else ":3 "
            c.text(cx + 1, cy, "/\\_/\\", cat_style)
            c.text(cx, cy + 1, f"( {face} )", cat_style)
            c.text(cx, cy + 2, f"{tail}(_u_u_)", cat_style)
            return

        # Default walking / watching pose
        step_legs = "(_u_u_)" if (self.tick // 2) % 2 == 0 else "(_n_n_)"
        c.text(cx + 1, cy, "/\\_/\\", cat_style)
        c.text(cx, cy + 1, "( o.o )", cat_style)
        c.text(cx, cy + 2, f"{tail}{step_legs}", cat_style)

    def _draw_floor_and_footer(self, c: Canvas) -> None:
        c.text(0, FLOOR_Y, "═" * WIDTH, DIM + YELLOW)
        msg = self.status_msg[: WIDTH - 14]
        c.text(1, HEIGHT - 1, msg, BRIGHT_WHITE)
        c.text(WIDTH - 12, HEIGHT - 1, "Ctrl+C exit", DIM + WHITE)


def build_once_scene() -> Scene:
    """Create a representative mid-action scene for --once mode."""
    scene = Scene()
    # Knock first 2 baubles onto the floor, 3rd bauble mid-fall while cat swipes!
    for idx in (0, 1):
        b = scene.baubles[idx]
        b.state = "fallen"
        b.x = float(b.floor_x)
        b.y = float(FLOOR_Y - 1)

    active = scene.baubles[2]
    active.state = "falling"
    active.x = float(active.tree_x)
    active.y = float(FLOOR_Y - 2)

    scene.target_idx = 2
    scene.cat_x = float(TREE_CENTER_X - 16)
    scene.cat_y = float(FLOOR_Y - 3)
    scene.phase = "swipe"
    scene.phase_tick = 2
    scene.tick = 4
    scene.status_msg = "*BAP!* Down goes another shiny bauble!"
    return scene


def run_once() -> None:
    """Print one finished picture in colour and exit."""
    scene = build_once_scene()
    sys.stdout.write(scene.render() + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 10.0) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    scene = Scene()
    delay = 1.0 / fps
    hide_cursor = "\x1b[?25l"
    show_cursor = "\x1b[?25h"
    clear_home = "\x1b[2J\x1b[H"
    home = "\x1b[H"

    interrupted = False

    def _handle_sigint(signum: int, frame: object) -> None:
        nonlocal interrupted
        interrupted = True

    old_handler = signal.signal(signal.SIGINT, _handle_sigint)
    try:
        sys.stdout.write(hide_cursor + clear_home)
        sys.stdout.flush()
        while not interrupted:
            frame_str = scene.render()
            sys.stdout.write(home + frame_str)
            sys.stdout.flush()
            scene.step()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + show_cursor + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="A cat that knocks baubles off the Christmas tree one by one."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
