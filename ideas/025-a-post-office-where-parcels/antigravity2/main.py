#!/usr/bin/env python3
"""Northwood Post Office: parcels riding a conveyor belt in 60x18 ANSI art."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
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
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

BELT_START_X = 4
BELT_END_X = 44
BELT_Y = 10
SCANNER_X = 25

CLERK_LINES = (
    "Next parcel, please!",
    "Keep those parcels moving!",
    "Fragile? Handle with care!",
    "Express mail right on time!",
    "Stamp, weigh, and dispatch!",
)

PARCEL_TEMPLATES: dict[str, tuple[list[str], str, bool]] = {
    "gift": (
        [
            "┌─┼─┐",
            "│GFT│",
        ],
        BRIGHT_RED,
        False,
    ),
    "letter": (
        [
            "┌───┐",
            "│ ✉ │",
        ],
        BRIGHT_CYAN,
        False,
    ),
    "air": (
        [
            "┌────┐",
            "│AIR │",
            "│MAIL│",
        ],
        BRIGHT_YELLOW,
        True,
    ),
    "fragile": (
        [
            "╔════╗",
            "║FRAG║",
            "╚════╝",
        ],
        BRIGHT_MAGENTA,
        False,
    ),
}

SPAWN_ORDER = ("gift", "air", "letter", "fragile")


@dataclass
class Parcel:
    """A parcel riding along the post office conveyor belt."""

    x: int
    kind: str
    stamped: bool = False

    @property
    def art(self) -> list[str]:
        return PARCEL_TEMPLATES[self.kind][0]

    @property
    def color(self) -> str:
        return PARCEL_TEMPLATES[self.kind][1]

    @property
    def is_express(self) -> bool:
        return PARCEL_TEMPLATES[self.kind][2]

    @property
    def width(self) -> int:
        return len(self.art[0])

    @property
    def height(self) -> int:
        return len(self.art)


class Canvas:
    """Fixed-size 60x18 character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars = [[" "] * width for _ in range(height)]
        self.colors = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw text onto the canvas at (x, y), clipping to bounds."""
        if not (0 <= y < self.height):
            return
        for offset, ch in enumerate(text):
            cx = x + offset
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def render_lines(self) -> list[str]:
        """Convert the buffer into ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            active_color = ""
            for x in range(self.width):
                color = self.colors[y][x]
                if color != active_color:
                    if active_color:
                        parts.append(RESET)
                    if color:
                        parts.append(color)
                    active_color = color
                parts.append(self.chars[y][x])
            if active_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


class PostOfficeSim:
    """State machine for the post office parcel conveyor belt."""

    def __init__(self) -> None:
        self.tick = 0
        self.parcels: list[Parcel] = []
        self.next_kind_idx = 0
        self.stamped_count = 0
        self.sorted_count = 0
        self.express_count = 0
        self.scan_flash = 0
        self.drop_flash = 0

    def _can_spawn(self) -> bool:
        if not self.parcels:
            return True
        leftmost = min(p.x for p in self.parcels)
        return leftmost >= BELT_START_X + 10

    def _spawn_parcel(self) -> None:
        kind = SPAWN_ORDER[self.next_kind_idx % len(SPAWN_ORDER)]
        self.next_kind_idx += 1
        self.parcels.append(Parcel(x=BELT_START_X, kind=kind))

    def step(self) -> None:
        """Advance the simulation by one frame."""
        self.tick += 1
        if self.scan_flash > 0:
            self.scan_flash -= 1
        if self.drop_flash > 0:
            self.drop_flash -= 1

        remaining: list[Parcel] = []
        for parcel in self.parcels:
            parcel.x += 1
            center_x = parcel.x + parcel.width // 2
            if not parcel.stamped and center_x >= SCANNER_X:
                parcel.stamped = True
                self.stamped_count += 1
                self.scan_flash = 3

            if parcel.x >= BELT_END_X:
                self.sorted_count += 1
                if parcel.is_express:
                    self.express_count += 1
                self.drop_flash = 4
            else:
                remaining.append(parcel)

        self.parcels = remaining
        if self._can_spawn():
            self._spawn_parcel()

    def _draw_frame_border(self, canvas: Canvas) -> None:
        border_color = CYAN
        canvas.put(0, 0, "┌" + "─" * (WIDTH - 2) + "┐", border_color)
        for y in range(1, HEIGHT - 1):
            canvas.put(0, y, "│", border_color)
            canvas.put(WIDTH - 1, y, "│", border_color)
        canvas.put(0, 2, "├" + "─" * (WIDTH - 2) + "┤", border_color)
        canvas.put(0, HEIGHT - 1, "└" + "─" * (WIDTH - 2) + "┘", border_color)

        canvas.put(2, 1, "✉", BRIGHT_YELLOW)
        canvas.put(4, 1, "NORTHWOOD POST OFFICE", BOLD + BRIGHT_WHITE)
        canvas.put(27, 1, "═══", DIM + CYAN)
        canvas.put(32, 1, "PARCEL CONVEYOR LINE #1", BRIGHT_GREEN)

    def _draw_stations(self, canvas: Canvas) -> None:
        # Intake chute (left)
        chute_color = BLUE
        canvas.put(3, 3, "┌─────────┐", chute_color)
        canvas.put(3, 4, "│ INTAKE  │", BRIGHT_WHITE)
        canvas.put(3, 5, "│  CHUTE  │", DIM + WHITE)
        canvas.put(3, 6, "└───┬─┬───┘", chute_color)
        canvas.put(7, 7, "│ │", chute_color)

        # Scanner / stamp arch (center, x=19..31, width 13)
        scan_active = self.scan_flash > 0
        arch_color = BRIGHT_YELLOW if scan_active else YELLOW
        badge = "[STAMP!]" if scan_active else "[ READY]"
        badge_color = BOLD + BRIGHT_GREEN if scan_active else DIM + GREEN
        canvas.put(19, 3, "┌───────────┐", arch_color)
        canvas.put(19, 4, "│  SCANNER  │", BRIGHT_WHITE)
        canvas.put(19, 5, "│ ", arch_color)
        canvas.put(21, 5, badge, badge_color)
        canvas.put(29, 5, "  │", arch_color)
        canvas.put(19, 6, "└──┬─────┬──┘", arch_color)
        beam = "▼" if scan_active else "│"
        beam_color = BRIGHT_GREEN if scan_active else DIM + YELLOW
        canvas.put(22, 7, beam, beam_color)
        canvas.put(28, 7, beam, beam_color)

        # Dispatch & mail bag (right)
        bag_color = BRIGHT_GREEN if self.drop_flash > 0 else GREEN
        canvas.put(44, 3, "┌────────────┐", GREEN)
        canvas.put(44, 4, "│  DISPATCH  │", BRIGHT_WHITE)
        canvas.put(44, 5, "│    BINS    │", DIM + WHITE)
        canvas.put(44, 6, "└────────────┘", GREEN)
        canvas.put(47, 7, "┌───────┐", bag_color)
        canvas.put(47, 8, "│ MAIL  │", BRIGHT_WHITE)
        canvas.put(47, 9, "│  BAG  │", BRIGHT_WHITE)
        canvas.put(47, 10, "│ [===] │", bag_color)
        canvas.put(47, 11, "└───────┘", bag_color)
        if self.drop_flash > 0:
            canvas.put(56, 7, "+1", BOLD + BRIGHT_YELLOW)

    def _draw_conveyor(self, canvas: Canvas) -> None:
        # Moving belt surface (x=3..46, width 44)
        tread_chars = ("═", "═", "►", "═")
        shift = self.tick % len(tread_chars)
        belt_str = "".join(
            tread_chars[(i - shift) % len(tread_chars)] for i in range(44)
        )
        canvas.put(3, BELT_Y, belt_str, YELLOW)

        # Spinning rollers underneath (x=3..46, width 44)
        spokes = ("|", "/", "─", "\\")
        spoke = spokes[self.tick % len(spokes)]
        roller_unit = f"({spoke})──"
        roller_line = (roller_unit * 9)[:44]
        canvas.put(3, BELT_Y + 1, roller_line, DIM + WHITE)
        canvas.put(3, BELT_Y + 2, "└" + "─" * 42 + "┘", DIM + CYAN)
        canvas.put(6, BELT_Y + 3, "║", DIM + CYAN)
        canvas.put(43, BELT_Y + 3, "║", DIM + CYAN)

    def _draw_parcels(self, canvas: Canvas) -> None:
        for parcel in self.parcels:
            top_y = BELT_Y - parcel.height
            for row_idx, row_text in enumerate(parcel.art):
                canvas.put(parcel.x, top_y + row_idx, row_text, parcel.color)
            if parcel.stamped:
                canvas.put(parcel.x + parcel.width // 2, top_y, "✓", BRIGHT_GREEN)

    def _draw_status(self, canvas: Canvas) -> None:
        canvas.put(2, 14, "Stamps:", DIM + WHITE)
        canvas.put(10, 14, f"{self.stamped_count:02d}", BOLD + BRIGHT_CYAN)
        canvas.put(16, 14, "Sorted:", DIM + WHITE)
        canvas.put(24, 14, f"{self.sorted_count:02d}", BOLD + BRIGHT_GREEN)
        canvas.put(30, 14, "Express:", DIM + WHITE)
        canvas.put(39, 14, f"{self.express_count:02d}", BOLD + BRIGHT_YELLOW)
        canvas.put(45, 14, "Belt:", DIM + WHITE)
        canvas.put(51, 14, "RUN [►]", BRIGHT_GREEN)

        msg = CLERK_LINES[(self.tick // 18) % len(CLERK_LINES)]
        canvas.put(2, 15, "Clerk:", BRIGHT_YELLOW)
        canvas.put(9, 15, f'"{msg}"', WHITE)
        canvas.put(2, 16, "Press Ctrl+C to close the post office.", DIM + WHITE)

    def render(self) -> list[str]:
        """Render the current simulation state as 18 lines of <=60 visible chars."""
        canvas = Canvas(WIDTH, HEIGHT)
        self._draw_frame_border(canvas)
        self._draw_stations(canvas)
        self._draw_conveyor(canvas)
        self._draw_parcels(canvas)
        self._draw_status(canvas)
        return canvas.render_lines()


def build_once_sim() -> PostOfficeSim:
    """Create a well-populated simulation state for --once."""
    sim = PostOfficeSim()
    for _ in range(62):
        sim.step()
    return sim


def run_once() -> None:
    """Print one colored 60x18 picture and exit."""
    sim = build_once_sim()
    print("\n".join(sim.render()))


def run_animation() -> None:
    """Run the live post office conveyor animation until Ctrl+C."""
    sim = PostOfficeSim()
    running = True

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _handle_sigint)
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while running:
            frame = "\n".join(sim.render())
            sys.stdout.write("\033[H" + frame)
            sys.stdout.flush()
            sim.step()
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\nPost office closed. Safe travels!\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Northwood Post Office parcel conveyor belt."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print a single 60x18 frame and exit.",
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
