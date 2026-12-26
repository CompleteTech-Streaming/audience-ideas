#!/usr/bin/env python3
"""A post office where parcels ride a conveyor belt."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import random
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

BLACK = "\x1b[30m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
CYAN = "\x1b[36m"
WHITE = "\x1b[37m"

BRIGHT_RED = "\x1b[91m"
BRIGHT_GREEN = "\x1b[92m"
BRIGHT_YELLOW = "\x1b[93m"
BRIGHT_BLUE = "\x1b[94m"
BRIGHT_MAGENTA = "\x1b[95m"
BRIGHT_CYAN = "\x1b[96m"
BRIGHT_WHITE = "\x1b[97m"

# Conveyor geometry
BELT_Y = 12
BELT_START_X = 4
BELT_END_X = 47
STAMP_X = 27
CHUTE_X = 48


class Canvas:
    """Fixed-size 60x18 character + ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" " for _ in range(width)] for _ in range(height)]
        self.colors: list[list[str]] = [["" for _ in range(width)] for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(ch)
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


@dataclass(frozen=True)
class ParcelStyle:
    name: str
    width: int
    height: int
    box_color: str
    ribbon_color: str
    tag: str
    express: bool = False


PARCEL_STYLES: tuple[ParcelStyle, ...] = (
    ParcelStyle("Gift Box", 5, 3, BRIGHT_YELLOW, BRIGHT_RED, "♥", express=False),
    ParcelStyle("Express", 5, 3, BRIGHT_WHITE, BRIGHT_RED, "⚡", express=True),
    ParcelStyle("Fragile", 4, 3, YELLOW, BRIGHT_YELLOW, "!", express=False),
    ParcelStyle("Airmail", 5, 2, BRIGHT_CYAN, BRIGHT_BLUE, "✈", express=True),
    ParcelStyle("Letter", 3, 2, BRIGHT_WHITE, CYAN, "✉", express=False),
    ParcelStyle("Holiday", 5, 3, GREEN, BRIGHT_RED, "★", express=False),
)


@dataclass
class Parcel:
    parcel_id: int
    x: int
    style: ParcelStyle
    stamped: bool = False
    stamp_flash: int = 0

    @property
    def right(self) -> int:
        return self.x + self.style.width - 1

    @property
    def center_x(self) -> int:
        return self.x + self.style.width // 2


class PostOfficeSim:
    """Simulation state for the post office conveyor belt."""

    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)
        self.tick = 0
        self.next_id = 1
        self.parcels: list[Parcel] = []
        self.sorted_count = 41
        self.express_count = 12
        self.stamp_timer = 0
        self.sack_bounce = 0
        self.last_status = "Ready for morning dispatch"
        self.spawn_cooldown = 0

    def _can_spawn(self) -> bool:
        if self.spawn_cooldown > 0:
            return False
        for p in self.parcels:
            if p.x < BELT_START_X + 7:
                return False
        return True

    def spawn_parcel(self) -> bool:
        if not self._can_spawn():
            return False
        style = self.rng.choice(PARCEL_STYLES)
        parcel = Parcel(
            parcel_id=self.next_id,
            x=BELT_START_X,
            style=style,
        )
        self.next_id += 1
        self.parcels.append(parcel)
        self.spawn_cooldown = self.rng.randint(5, 9)
        self.last_status = f"Loaded #{parcel.parcel_id:03d} ({style.name})"
        return True

    def step(self) -> None:
        self.tick += 1
        if self.spawn_cooldown > 0:
            self.spawn_cooldown -= 1
        if self.stamp_timer > 0:
            self.stamp_timer -= 1
        if self.sack_bounce > 0:
            self.sack_bounce -= 1

        # Move parcels along the belt every tick
        remaining: list[Parcel] = []
        for p in self.parcels:
            p.x += 1
            if p.stamp_flash > 0:
                p.stamp_flash -= 1

            # Trigger stamp arm when parcel center reaches STAMP_X
            if not p.stamped and p.center_x >= STAMP_X:
                p.stamped = True
                p.stamp_flash = 3
                self.stamp_timer = 3
                self.last_status = f"Stamped #{p.parcel_id:03d} -> OK!"

            if p.x <= BELT_END_X - 1:
                remaining.append(p)
            else:
                self.sorted_count += 1
                if p.style.express:
                    self.express_count += 1
                self.sack_bounce = 3
                dest = "EXPRESS" if p.style.express else "BIN-A"
                self.last_status = f"Sorted #{p.parcel_id:03d} -> {dest}"

        self.parcels = remaining

        # Occasionally spawn a new parcel
        if self._can_spawn() and (not self.parcels or self.rng.random() < 0.45):
            self.spawn_parcel()

    def populate_sample(self) -> None:
        """Advance to a lively, photogenic snapshot for --once."""
        for _ in range(47):
            self.step()


def _draw_frame_border(c: Canvas, sim: PostOfficeSim) -> None:
    border_col = BRIGHT_CYAN
    c.text(0, 0, "╔" + "═" * (WIDTH - 2) + "╗", border_col)
    for y in range(1, HEIGHT - 1):
        c.put(0, y, "║", border_col)
        c.put(WIDTH - 1, y, "║", border_col)
    c.text(0, HEIGHT - 1, "╚" + "═" * (WIDTH - 2) + "╝", border_col)

    # Header bar (row 1)
    c.text(2, 1, "✉", BRIGHT_YELLOW)
    c.text(4, 1, "SNOWY PINE POST", BOLD + BRIGHT_WHITE)
    c.text(20, 1, "[OPEN]", BRIGHT_GREEN)
    c.text(28, 1, f"Sorted:{sim.sorted_count:03d}", BRIGHT_CYAN)
    c.text(40, 1, f"Express:{sim.express_count:02d}", BRIGHT_MAGENTA)
    c.text(52, 1, "12:05", DIM + WHITE)

    c.text(0, 2, "╠" + "═" * (WIDTH - 2) + "╣", border_col)


def _draw_background(c: Canvas, sim: PostOfficeSim) -> None:
    # Festive fairy lights along row 3
    light_colors = (BRIGHT_RED, BRIGHT_GREEN, BRIGHT_YELLOW, BRIGHT_CYAN)
    for x in range(2, WIDTH - 2, 3):
        c.put(x, 3, "~", DIM + GREEN)
        if x + 1 < WIDTH - 2:
            c.put(x + 1, 3, "~", DIM + GREEN)
        if x + 2 < WIDTH - 2:
            idx = ((x // 3) + (sim.tick // 3)) % len(light_colors)
            c.put(x + 2, 3, "•", light_colors[idx])

    # Left: Clerk window & drop-in chute
    c.text(2, 4, "┌─────────┐", DIM + WHITE)
    c.text(2, 5, "│", DIM + WHITE)
    c.text(3, 5, " ☃ CLERK ", BRIGHT_WHITE)
    c.text(12, 5, "│", DIM + WHITE)
    c.text(2, 6, "└────┬────┘", DIM + WHITE)
    c.text(2, 7, "  \\  │  /", YELLOW)
    c.text(2, 8, "   \\ │ / ", YELLOW)

    # Center: Overhead sorting sign & Stamp press
    c.text(20, 4, "┌───────────────┐", BLUE)
    c.text(20, 5, "│", BLUE)
    c.text(21, 5, "  AUTO-STAMPER ", BOLD + BRIGHT_WHITE)
    c.text(36, 5, "│", BLUE)
    c.text(20, 6, "└───────┬───────┘", BLUE)

    # Stamp press piston (rows 7-8)
    c.text(STAMP_X - 1, 7, "│█│", DIM + WHITE)
    if sim.stamp_timer > 0:
        c.text(STAMP_X - 2, 8, "[✓]", BOLD + BRIGHT_GREEN)
        c.text(STAMP_X + 2, 7, "✦", BRIGHT_YELLOW)
    else:
        c.text(STAMP_X - 1, 8, "└┬┘", WHITE)
        c.text(STAMP_X, 9, "▽", BRIGHT_CYAN)

    # Right: Chute sign & Clock/Lamp
    c.text(44, 4, "┌───────────┐", MAGENTA)
    c.text(44, 5, "│", MAGENTA)
    c.text(45, 5, " DISPATCH  ", BRIGHT_WHITE)
    c.text(56, 5, "│", MAGENTA)
    c.text(44, 6, "└─────┬─────┘", MAGENTA)
    c.text(48, 7, "↘", BRIGHT_MAGENTA)
    c.text(50, 8, "↘", BRIGHT_MAGENTA)


def _draw_parcel(c: Canvas, p: Parcel) -> None:
    s = p.style
    top_y = BELT_Y - s.height
    x = p.x

    # Draw box outline
    if s.width == 3 and s.height == 2:
        c.text(x, top_y, "┌─┐", s.box_color)
        c.put(x, top_y + 1, "└", s.box_color)
        c.put(x + 1, top_y + 1, s.tag, s.ribbon_color)
        c.put(x + 2, top_y + 1, "┘", s.box_color)
    elif s.height == 2:
        c.text(x, top_y, "┌" + "─" * (s.width - 2) + "┐", s.box_color)
        c.put(x, top_y + 1, "└", s.box_color)
        c.text(x + 1, top_y + 1, "─" * (s.width - 2), s.box_color)
        c.put(x + s.width // 2, top_y + 1, s.tag, s.ribbon_color)
        c.put(x + s.width - 1, top_y + 1, "┘", s.box_color)
    else:
        c.text(x, top_y, "┌" + "─" * (s.width - 2) + "┐", s.box_color)
        c.put(x, top_y + 1, "│", s.box_color)
        for ix in range(1, s.width - 1):
            if ix == s.width // 2:
                c.put(x + ix, top_y + 1, s.tag, s.ribbon_color)
            else:
                c.put(x + ix, top_y + 1, "═", s.ribbon_color)
        c.put(x + s.width - 1, top_y + 1, "│", s.box_color)
        c.text(x, top_y + 2, "└" + "─" * (s.width - 2) + "┘", s.box_color)

    # Stamped badge on top-right corner of box, or floating above short parcels
    if p.stamp_flash > 0 and s.height == 2:
        c.text(p.center_x, top_y - 1, "✓", BOLD + BRIGHT_GREEN)
    elif p.stamped:
        c.put(x + s.width - 1, top_y, "✓", BRIGHT_GREEN)


def _draw_conveyor_and_floor(c: Canvas, sim: PostOfficeSim) -> None:
    # Belt top surface (row 12)
    tread = "▸" if sim.tick % 2 == 0 else "▹"
    for x in range(BELT_START_X - 1, BELT_END_X + 1):
        ch = tread if (x + sim.tick) % 3 == 0 else "═"
        col = BRIGHT_YELLOW if ch == tread else WHITE
        c.put(x, BELT_Y, ch, col)

    # Belt rollers & frame (row 13)
    c.put(BELT_START_X - 1, BELT_Y + 1, "(", CYAN)
    c.put(BELT_END_X, BELT_Y + 1, ")", CYAN)
    for x in range(BELT_START_X, BELT_END_X):
        if (x - sim.tick) % 4 == 0:
            c.put(x, BELT_Y + 1, "o", BRIGHT_CYAN)
        else:
            c.put(x, BELT_Y + 1, "─", DIM + WHITE)

    # Support legs & motor (rows 14-15)
    spinner = "|/-\\"[sim.tick % 4]
    c.text(8, 14, "║", DIM + WHITE)
    c.text(8, 15, "╩", DIM + WHITE)
    c.text(24, 14, f"[MTR:{spinner}]", BRIGHT_GREEN)
    c.text(28, 15, "╩", DIM + WHITE)
    c.text(42, 14, "║", DIM + WHITE)
    c.text(42, 15, "╩", DIM + WHITE)

    # Mail sack / collection bin at right end (rows 12-15)
    c.text(CHUTE_X + 1, 13, "\\_______/", BRIGHT_YELLOW)
    c.text(CHUTE_X + 1, 14, "│  MAIL │", YELLOW)
    c.text(CHUTE_X + 1, 15, "└───────┘", YELLOW)
    if sim.sack_bounce > 0:
        c.text(CHUTE_X + 3, 12, "+1 ✓", BOLD + BRIGHT_GREEN)

    # Outgoing stack on left floor
    c.text(2, 14, "┌──┐", GREEN)
    c.text(2, 15, "└──┘", GREEN)

    # Status ticker on row 16
    c.text(2, 16, "Status:", DIM + CYAN)
    status_text = sim.last_status[:35]
    c.text(10, 16, status_text, BRIGHT_WHITE)
    c.text(47, 16, "Ctrl+C:Quit", DIM + WHITE)


def render_frame(sim: PostOfficeSim) -> str:
    """Render the current simulation state into a 60x18 ANSI string."""
    c = Canvas(WIDTH, HEIGHT)
    _draw_frame_border(c, sim)
    _draw_background(c, sim)
    _draw_conveyor_and_floor(c, sim)
    for parcel in sim.parcels:
        _draw_parcel(c, parcel)
    return c.render()


def run_once(seed: int = 7) -> str:
    """Create a finished snapshot and return the rendered 60x18 frame."""
    sim = PostOfficeSim(seed=seed)
    sim.populate_sample()
    return render_frame(sim)


def run_animation(fps: float = 10.0, seed: int | None = None) -> int:
    """Run the live terminal animation until Ctrl+C."""
    sim = PostOfficeSim(seed=seed)
    sim.spawn_parcel()
    interval = 1.0 / fps
    stop = False

    def _handle_sigint(signum: int, frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        sys.stdout.flush()
        while not stop:
            start = time.monotonic()
            sys.stdout.write("\x1b[H" + render_frame(sim))
            sys.stdout.flush()
            sim.step()
            elapsed = time.monotonic() - start
            remaining = interval - elapsed
            if remaining > 0:
                time.sleep(remaining)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write("\x1b[?25h" + RESET + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A post office where parcels ride a conveyor belt."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(run_once() + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
