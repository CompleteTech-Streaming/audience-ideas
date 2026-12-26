#!/usr/bin/env python3
"""Santa's Workshop: Letter Sorter with a Stamping Machine.

A 60x17 ANSI terminal animation showing North Pole letters dropping from an
inbox hopper onto a conveyor belt, getting stamped by a mechanical press,
and being routed by a diverter gate into TOYS, NICE, or COAL bins.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import re
import sys
import time

WIDTH = 60
HEIGHT = 17

# ANSI escape sequences
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_HOME = "\033[H\033[J"
HOME = "\033[H"

# Colors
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
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

BELT_START_X = 4
BELT_END_X = 39
STAMP_X = 22
HOPPER_X = 5

BIN_NAMES = ("TOYS", "NICE", "COAL")
BIN_COLORS = (BRIGHT_YELLOW, BRIGHT_GREEN, BRIGHT_CYAN)

# Friendly, all-ages letter snippets (no real people, brands, or addresses)
SAMPLE_LETTERS: tuple[tuple[str, int], ...] = (
    ("A wooden train & warm socks!", 0),
    ("Shared my cocoa with my sister!", 1),
    ("A shiny red sled for snow days!", 0),
    ("Helped shovel the front walk!", 1),
    ("Tried to eat all the cookies!", 2),
    ("A telescope to see the stars!", 0),
    ("Wrote a thank-you card!", 1),
    ("Building blocks & a teddy bear!", 0),
    ("Hid my brother's snow boots!", 2),
    ("Baked gingerbread for neighbors!", 1),
    ("A brass compass for adventures!", 0),
    ("Fed the winter birds outside!", 1),
)


@dataclass
class Letter:
    """A single letter traveling along the workshop conveyor."""

    letter_id: int
    x: int
    note: str
    bin_index: int
    stamped: bool = False
    stamp_flash: int = 0


@dataclass
class WorkshopState:
    """Mutable simulation state for the letter sorter and stamping machine."""

    tick: int = 0
    next_id: int = 1
    letters: list[Letter] = field(default_factory=list)
    counts: list[int] = field(default_factory=lambda: [3, 4, 1])
    active_bin: int = 0
    bin_flash: list[int] = field(default_factory=lambda: [0, 0, 0])
    piston_depth: int = 0  # 0 = up, 1 = mid, 2 = stamped!
    stamp_cooldown: int = 0
    latest_status: str = "Workshop ready! Sorting North Pole mail..."

    def step(self) -> None:
        """Advance the simulation by one frame."""
        self.tick += 1

        # Decay bin highlight flashes
        for i in range(len(self.bin_flash)):
            if self.bin_flash[i] > 0:
                self.bin_flash[i] -= 1

        # Decay stamp flashes on letters
        for letter in self.letters:
            if letter.stamp_flash > 0:
                letter.stamp_flash -= 1

        # Check if a letter is currently under the stamping press
        stamping_letter = next(
            (lt for lt in self.letters if lt.x == STAMP_X and not lt.stamped),
            None,
        )

        if stamping_letter is not None:
            if self.piston_depth < 2:
                self.piston_depth += 1
                if self.piston_depth == 2:
                    stamping_letter.stamped = True
                    stamping_letter.stamp_flash = 3
                    self.active_bin = stamping_letter.bin_index
                    target = BIN_NAMES[stamping_letter.bin_index]
                    self.latest_status = (
                        f'[#{stamping_letter.letter_id:02d}] "{stamping_letter.note}" -> {target}'
                    )
                return
        elif self.piston_depth > 0:
            self.piston_depth -= 1

        # Move letters forward along the conveyor belt
        remaining: list[Letter] = []
        for letter in self.letters:
            letter.x += 1
            if letter.x > BELT_END_X:
                self.counts[letter.bin_index] += 1
                self.bin_flash[letter.bin_index] = 4
                self.active_bin = letter.bin_index
            else:
                remaining.append(letter)
        self.letters = remaining

        # Spawn a new letter from the inbox hopper when space is clear
        can_spawn = all(lt.x >= HOPPER_X + 9 for lt in self.letters)
        if can_spawn and self.tick % 4 == 1:
            note, bin_idx = SAMPLE_LETTERS[(self.next_id - 1) % len(SAMPLE_LETTERS)]
            self.letters.append(
                Letter(
                    letter_id=self.next_id,
                    x=HOPPER_X,
                    note=note,
                    bin_index=bin_idx,
                )
            )
            self.next_id += 1


class Canvas:
    """Fixed-size 60x17 character and ANSI style grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.styles: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, style: str = "") -> None:
        """Place a single character with optional ANSI style if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.styles[y][x] = style

    def text(self, x: int, y: int, s: str, style: str = "") -> None:
        """Draw a string horizontally starting at (x, y), clipped to bounds."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, style)

    def box(self, x: int, y: int, w: int, h: int, style: str = "", double: bool = False) -> None:
        """Draw a box border of width w and height h."""
        if w < 2 or h < 2:
            return
        tl, tr, bl, br, hz, vt = (
            ("╔", "╗", "╚", "╝", "═", "║") if double else ("┌", "┐", "└", "┘", "─", "│")
        )
        self.put(x, y, tl, style)
        self.put(x + w - 1, y, tr, style)
        self.put(x, y + h - 1, bl, style)
        self.put(x + w - 1, y + h - 1, br, style)
        for dx in range(1, w - 1):
            self.put(x + dx, y, hz, style)
            self.put(x + dx, y + h - 1, hz, style)
        for dy in range(1, h - 1):
            self.put(x, y + dy, vt, style)
            self.put(x + w - 1, y + dy, vt, style)

    def render(self) -> str:
        """Render the grid to a multi-line ANSI string."""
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


def _draw_chrome(canvas: Canvas, state: WorkshopState) -> None:
    """Draw the outer workshop frame, title, and bottom status bar."""
    border_style = RED + BOLD
    canvas.box(0, 0, WIDTH, HEIGHT, style=border_style, double=True)
    canvas.text(0, 2, "╠" + "═" * (WIDTH - 2) + "╣", border_style)
    canvas.text(0, 14, "╠" + "─" * (WIDTH - 2) + "╣", RED)

    title = " * SANTA'S WORKSHOP: LETTER SORTER & STAMP * "
    canvas.text(2, 1, title[: WIDTH - 14], BRIGHT_YELLOW + BOLD)

    total = sum(state.counts)
    badge = f"SORTED:{total:02d}"
    canvas.text(WIDTH - len(badge) - 2, 1, badge, BRIGHT_GREEN + BOLD)

    status = state.latest_status[: WIDTH - 4]
    canvas.text(2, 15, status, BRIGHT_WHITE)

    footer = " North Pole Postal Service "
    hint = "[ Ctrl+C to exit ]"
    canvas.text(2, 16, footer, CYAN)
    canvas.text(WIDTH - len(hint) - 2, 16, hint, DIM + WHITE)


def _draw_hopper(canvas: Canvas, state: WorkshopState) -> None:
    """Draw the incoming mail chute on the left."""
    canvas.box(2, 3, 11, 4, style=CYAN)
    canvas.text(4, 3, " INBOX ", BRIGHT_CYAN + BOLD)
    canvas.text(3, 4, " \\_____/ ", YELLOW)
    canvas.text(3, 5, "  |   |  ", CYAN)
    canvas.text(4, 6, "─┤   ├─", CYAN)

    # Animated falling dot when a letter is near the hopper
    drop_active = any(lt.x <= HOPPER_X + 1 for lt in state.letters)
    drop_style = BRIGHT_YELLOW + BOLD if drop_active else DIM + CYAN
    canvas.text(6, 7, "▼ ▼", drop_style)


def _draw_stamping_press(canvas: Canvas, state: WorkshopState) -> None:
    """Draw the mechanical stamping machine above the conveyor belt."""
    px = 15
    canvas.box(px, 3, 20, 5, style=BRIGHT_RED + BOLD)
    canvas.text(px + 2, 3, " STAMPING PRESS ", BRIGHT_YELLOW + BOLD)

    if state.piston_depth == 2:
        lamp = "● STAMP!"
        lamp_style = BRIGHT_RED + BOLD
    elif state.piston_depth == 1:
        lamp = "● PRESS "
        lamp_style = BRIGHT_YELLOW + BOLD
    else:
        lamp = "○ READY "
        lamp_style = BRIGHT_GREEN

    canvas.text(px + 2, 4, lamp, lamp_style)
    canvas.text(px + 13, 4, "[NP]", BRIGHT_YELLOW + BOLD)

    # Piston shaft and stamp head
    head_y = 6 + state.piston_depth
    for shaft_y in range(5, head_y):
        canvas.text(STAMP_X + 2, shaft_y, "║", BRIGHT_WHITE + BOLD)

    head_style = BRIGHT_RED + BOLD if state.piston_depth == 2 else BRIGHT_YELLOW + BOLD
    canvas.text(STAMP_X, head_y, "╔═══╗", head_style)
    if state.piston_depth == 2:
        canvas.text(STAMP_X - 1, head_y, "*", BRIGHT_YELLOW + BOLD)
        canvas.text(STAMP_X + 5, head_y, "*", BRIGHT_YELLOW + BOLD)
        canvas.text(STAMP_X, head_y + 1, "THUNK", BRIGHT_RED + BOLD)


def _draw_conveyor(canvas: Canvas, state: WorkshopState) -> None:
    """Draw the moving conveyor belt and any envelopes on it."""
    # Belt surface and rollers
    canvas.text(2, 11, "═" * 39, BRIGHT_BLUE + BOLD)
    roller_offset = state.tick % 4
    rollers = "".join("o" if (i - roller_offset) % 4 == 0 else " " for i in range(39))
    canvas.text(2, 12, rollers, YELLOW + BOLD)
    canvas.text(2, 13, "─" * 39, BLUE)

    # Envelopes (5x2) sitting on rows 9-10
    for letter in state.letters:
        x = letter.x
        if letter.stamp_flash > 0:
            env_style = BRIGHT_YELLOW + BOLD
            seal_style = BRIGHT_RED + BOLD
            top = "┌─*─┐"
            bot = "│NP!│"
        elif letter.stamped:
            env_style = BRIGHT_WHITE + BOLD
            seal_style = BRIGHT_RED + BOLD
            top = "┌───┐"
            bot = "│NP*│"
        else:
            env_style = WHITE
            seal_style = CYAN
            top = "┌───┐"
            bot = "│ M │"

        canvas.text(x, 9, top, env_style)
        canvas.text(x, 10, bot, env_style)
        if letter.stamped:
            canvas.text(x + 1, 10, "NP", seal_style)
        if letter.stamp_flash > 0:
            canvas.put(x + 2, 9, "*", seal_style)


def _draw_sorter_and_bins(canvas: Canvas, state: WorkshopState) -> None:
    """Draw the diverter gate and the three destination sorting bins."""
    # Diverter arm between col 41..44
    gate_x = 41
    canvas.text(gate_x, 11, "╬", BRIGHT_YELLOW + BOLD)
    if state.active_bin == 0:
        canvas.text(gate_x + 1, 10, "/", BRIGHT_YELLOW + BOLD)
        canvas.text(gate_x + 2, 8, "/", BRIGHT_YELLOW + BOLD)
        canvas.text(gate_x + 2, 6, "/", BRIGHT_YELLOW + BOLD)
        canvas.text(gate_x + 3, 4, "►", BRIGHT_YELLOW + BOLD)
    elif state.active_bin == 1:
        canvas.text(gate_x + 1, 10, "/", BRIGHT_GREEN + BOLD)
        canvas.text(gate_x + 2, 9, "/", BRIGHT_GREEN + BOLD)
        canvas.text(gate_x + 2, 8, "/", BRIGHT_GREEN + BOLD)
        canvas.text(gate_x + 3, 7, "►", BRIGHT_GREEN + BOLD)
    else:
        canvas.text(gate_x + 1, 10, "─", BRIGHT_CYAN + BOLD)
        canvas.text(gate_x + 2, 10, "─", BRIGHT_CYAN + BOLD)
        canvas.text(gate_x + 3, 10, "►", BRIGHT_CYAN + BOLD)

    # 3 Sort Bins at cols 45..58, rows 3..11 (3 rows each)
    bin_x = 45
    bin_w = 13
    for idx, name in enumerate(BIN_NAMES):
        by = 3 + idx * 3
        color = BIN_COLORS[idx]
        flashing = state.bin_flash[idx] > 0
        border_style = (color + BOLD) if flashing or state.active_bin == idx else color
        canvas.box(bin_x, by, bin_w, 3, style=border_style)
        label = f" {name} "
        canvas.text(bin_x + 2, by, label, color + BOLD)

        count = state.counts[idx]
        fill = min(5, count)
        bar = ("█" * fill) + ("░" * (5 - fill))
        canvas.text(bin_x + 2, by + 1, f"{bar} {count:02d}", BRIGHT_WHITE if flashing else color)


def render_frame(state: WorkshopState) -> str:
    """Render the current WorkshopState into a 60x17 ANSI frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_chrome(canvas, state)
    _draw_hopper(canvas, state)
    _draw_stamping_press(canvas, state)
    _draw_conveyor(canvas, state)
    _draw_sorter_and_bins(canvas, state)
    return canvas.render()


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def build_once_state() -> WorkshopState:
    """Advance a fresh workshop to an expressive mid-stamp snapshot."""
    state = WorkshopState()
    # Step until a second letter is actively stamped while the first is on the belt
    for _ in range(60):
        state.step()
        if state.piston_depth == 2 and len(state.letters) >= 2:
            break
    return state


def run_animation(fps: float = 8.0) -> int:
    """Run the endless terminal animation until Ctrl+C."""
    state = WorkshopState()
    interval = 1.0 / max(1.0, fps)
    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(state)
            sys.stdout.write(HOME + frame)
            sys.stdout.flush()
            state.step()
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the letter sorter and stamping machine."""
    parser = argparse.ArgumentParser(
        description="Santa's Workshop: A letter sorter with a stamping machine."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one coloured frame and exit immediately.",
    )
    args = parser.parse_args(argv)

    if args.once:
        state = build_once_state()
        print(render_frame(state))
        return 0

    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
