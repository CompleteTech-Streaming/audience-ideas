#!/usr/bin/env python3
"""Two beavers playing ice hockey for The Winter Games of the Animals."""

from __future__ import annotations

import argparse
import math
import re
import signal
import sys
import time
from dataclasses import dataclass, field

WIDTH = 60
HEIGHT = 18

# Standard ANSI colour codes
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# 256-colour and standard ANSI palette for crisp winter hockey visuals
C_BORDER = "\033[36m"        # Cyan outer frame
C_GOLD = "\033[93m"          # Bright yellow/gold banner & stars
C_SNOW = "\033[97m"          # Bright white snow & teeth
C_PINE = "\033[32m"          # Green pine trees
C_ICE_BOARD = "\033[94m"     # Bright blue rink boards
C_ICE_LINE = "\033[91m"      # Red center line & faceoff circle
C_ICE_SPARK = "\033[96m"     # Cyan ice sparkles
C_GOAL = "\033[97m"          # White goal posts
C_GOAL_NET = "\033[90m"      # Dark grey goal mesh
C_FUR = "\033[38;5;130m"     # Warm beaver brown
C_TAIL = "\033[38;5;94m"     # Darker brown flat tail
C_RED_JERSEY = "\033[91m"    # Timber beaver red jersey
C_BLUE_JERSEY = "\033[94m"   # Birch beaver blue jersey
C_STICK = "\033[38;5;180m"   # Wooden hockey stick
C_PUCK = "\033[1;97;40m"     # High-contrast puck
C_SPRAY = "\033[96m"         # Ice spray
C_TEXT = "\033[37m"          # Light grey commentary text
C_GOAL_FLASH = "\033[1;93m"  # Gold goal celebration

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return the visible terminal column width of a string."""
    return len(strip_ansi(text))


@dataclass
class HockeyState:
    """Simulation state for the two-beaver ice hockey match."""

    tick: int = 0
    timber_score: int = 2
    birch_score: int = 1
    period: int = 1
    clock_seconds: int = 84

    # Left beaver (Timber, facing right)
    left_x: float = 12.0
    left_y: float = 8.0
    left_swing: bool = False

    # Right beaver (Birch, facing left)
    right_x: float = 38.0
    right_y: float = 8.0
    right_swing: bool = False

    # Puck position and velocity
    puck_x: float = 29.0
    puck_y: float = 10.0
    puck_vx: float = 1.8
    puck_vy: float = -0.2
    puck_trail: list[tuple[int, int]] = field(default_factory=list)

    goal_timer: int = 0
    last_scorer: str = ""
    commentary: str = "Timber winds up for a big tail-slap shot!"

    def step(self) -> None:
        """Advance the hockey simulation by one frame."""
        self.tick += 1

        if self.tick % 12 == 0 and self.clock_seconds > 0:
            self.clock_seconds -= 1
            if self.clock_seconds == 0:
                self.period = (self.period % 3) + 1
                self.clock_seconds = 90

        if self.goal_timer > 0:
            self.goal_timer -= 1
            if self.goal_timer == 0:
                self._reset_faceoff()
            return

        # Smooth skating AI for both beavers
        phase = self.tick * 0.14
        target_ly = 7.5 + 1.8 * math.sin(phase)
        target_ry = 7.5 + 1.8 * math.cos(phase * 0.9)

        # Follow puck horizontally within their respective zones
        target_lx = max(7.0, min(26.0, self.puck_x - 8.0))
        target_rx = max(28.0, min(43.0, self.puck_x + 2.0))

        self.left_x += (target_lx - self.left_x) * 0.18
        self.left_y += (target_ly - self.left_y) * 0.22
        self.right_x += (target_rx - self.right_x) * 0.18
        self.right_y += (target_ry - self.right_y) * 0.22

        # Record puck trail
        self.puck_trail.append((round(self.puck_x), round(self.puck_y)))
        if len(self.puck_trail) > 4:
            self.puck_trail.pop(0)

        # Move puck
        self.puck_x += self.puck_vx
        self.puck_y += self.puck_vy

        # Bounce off top and bottom rink boards (rows 5..14)
        if self.puck_y <= 5.5:
            self.puck_y = 5.5
            self.puck_vy = abs(self.puck_vy) + 0.15
        elif self.puck_y >= 13.5:
            self.puck_y = 13.5
            self.puck_vy = -abs(self.puck_vy) - 0.15

        self.left_swing = False
        self.right_swing = False

        # Left beaver stick collision
        l_stick_x = self.left_x + 9.0
        l_stick_y = self.left_y + 3.0
        if abs(self.puck_x - l_stick_x) < 2.2 and abs(self.puck_y - l_stick_y) < 2.0:
            self.puck_vx = 1.9 + 0.3 * math.sin(self.tick)
            self.puck_vy = 0.45 * math.cos(self.tick * 0.7)
            self.left_swing = True
            self.commentary = "Timber cracks a slap shot across the ice!"

        # Right beaver stick collision
        r_stick_x = self.right_x
        r_stick_y = self.right_y + 3.0
        if abs(self.puck_x - r_stick_x) < 2.2 and abs(self.puck_y - r_stick_y) < 2.0:
            self.puck_vx = -1.9 - 0.3 * math.cos(self.tick)
            self.puck_vy = 0.45 * math.sin(self.tick * 0.7)
            self.right_swing = True
            self.commentary = "Birch blocks it and fires back!"

        # Goal detection (left goal x<=6.5, right goal x>=52.5, goal mouth y in 6..10)
        if self.puck_x <= 6.5:
            if 6.0 <= self.puck_y <= 10.5:
                self.birch_score += 1
                self.last_scorer = "BIRCH"
                self.goal_timer = 18
                self.puck_vx = 0.0
                self.puck_vy = 0.0
                self.commentary = "GOAL! Birch scores with a rapid tail-flick!"
            else:
                self.puck_x = 6.5
                self.puck_vx = abs(self.puck_vx)
                self.commentary = "Clang! Off the left goal post!"

        elif self.puck_x >= 52.5:
            if 6.0 <= self.puck_y <= 10.5:
                self.timber_score += 1
                self.last_scorer = "TIMBER"
                self.goal_timer = 18
                self.puck_vx = 0.0
                self.puck_vy = 0.0
                self.commentary = "GOAL! Timber buries it in the top corner!"
            else:
                self.puck_x = 52.5
                self.puck_vx = -abs(self.puck_vx)
                self.commentary = "Off the boards behind Birch's net!"

    def _reset_faceoff(self) -> None:
        self.left_x = 14.0
        self.left_y = 7.5
        self.right_x = 36.0
        self.right_y = 7.5
        self.puck_x = 29.0
        self.puck_y = 10.0
        self.puck_vx = 1.6 if self.last_scorer == "BIRCH" else -1.6
        self.puck_vy = 0.25
        self.puck_trail.clear()
        self.last_scorer = ""
        self.commentary = "Faceoff at center ice! Sticks down!"


def make_once_state() -> HockeyState:
    """Create a lively, well-composed snapshot for --once."""
    return HockeyState(
        tick=7,
        timber_score=2,
        birch_score=1,
        period=2,
        clock_seconds=42,
        left_x=13.0,
        left_y=7.0,
        left_swing=True,
        right_x=37.0,
        right_y=8.0,
        right_swing=False,
        puck_x=34.0,
        puck_y=11.0,
        puck_vx=1.9,
        puck_vy=-0.2,
        puck_trail=[(25, 11), (27, 11), (30, 11)],
        goal_timer=0,
        commentary="Timber fires a slap shot past center ice!",
    )


class Canvas:
    """60x18 character + colour cell buffer for flicker-free rendering."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Write a string at (x, y) clipped to canvas bounds."""
        if not (0 <= y < self.height):
            return
        for i, ch in enumerate(text):
            cx = x + i
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def put_nonspace(self, x: int, y: int, text: str, color: str = "") -> None:
        """Write non-space characters at (x, y) so transparent spaces don't overwrite."""
        if not (0 <= y < self.height):
            return
        for i, ch in enumerate(text):
            if ch == " ":
                continue
            cx = x + i
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def render(self) -> list[str]:
        """Render the buffer into lines with minimal ANSI colour transitions."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                if col != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    cur_color = col
                parts.append(self.chars[y][x])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


def _draw_beaver(
    canvas: Canvas,
    x: int,
    y: int,
    facing_right: bool,
    jersey_char: str,
    jersey_color: str,
    swinging: bool,
    celebrating: bool,
    tick: int,
) -> None:
    """Draw a 10x5 beaver hockey player with flat tail, buck teeth, and stick."""
    stride = (tick // 3) % 2 == 0
    skates = "  d   b   " if stride else "   d  b   "
    eyes = "( ^.^ )" if celebrating else "( o.o )"

    if facing_right:
        canvas.put_nonspace(x, y, "  /\\_/\\   ", C_FUR)
        canvas.put_nonspace(x, y + 1, f" {eyes}  ", C_FUR)
        canvas.put_nonspace(x, y + 2, "  (>  <)  ", C_FUR)
        canvas.put_nonspace(x + 4, y + 2, "vv", C_SNOW)
        canvas.put_nonspace(x, y + 3, "▓▓", C_TAIL)
        canvas.put_nonspace(x + 2, y + 3, f"/[{jersey_char}]\\", jersey_color)
        if celebrating:
            canvas.put_nonspace(x + 7, y + 2, "/", C_STICK)
            canvas.put_nonspace(x + 8, y + 1, "*", C_GOLD)
        elif swinging:
            canvas.put_nonspace(x + 7, y + 3, "──", C_STICK)
            canvas.put_nonspace(x + 9, y + 2, "/", C_STICK)
        else:
            canvas.put_nonspace(x + 7, y + 3, "__", C_STICK)
            canvas.put_nonspace(x + 9, y + 4, "\\", C_STICK)
        canvas.put_nonspace(x, y + 4, skates, C_FUR)
    else:
        canvas.put_nonspace(x, y, "   /\\_/\\  ", C_FUR)
        canvas.put_nonspace(x, y + 1, f"  {eyes} ", C_FUR)
        canvas.put_nonspace(x, y + 2, "  (>  <)  ", C_FUR)
        canvas.put_nonspace(x + 4, y + 2, "vv", C_SNOW)
        canvas.put_nonspace(x + 8, y + 3, "▓▓", C_TAIL)
        canvas.put_nonspace(x + 3, y + 3, f"/[{jersey_char}]\\", jersey_color)
        if celebrating:
            canvas.put_nonspace(x + 2, y + 2, "\\", C_STICK)
            canvas.put_nonspace(x + 1, y + 1, "*", C_GOLD)
        elif swinging:
            canvas.put_nonspace(x + 1, y + 3, "──", C_STICK)
            canvas.put_nonspace(x, y + 2, "\\", C_STICK)
        else:
            canvas.put_nonspace(x + 1, y + 3, "__", C_STICK)
            canvas.put_nonspace(x, y + 4, "/", C_STICK)
        canvas.put_nonspace(x, y + 4, skates, C_FUR)


def render_frame(state: HockeyState) -> list[str]:
    """Render the current HockeyState into 18 lines of 60 visible columns."""
    canvas = Canvas(WIDTH, HEIGHT)

    # Outer frame
    canvas.put(0, 0, "╭" + "─" * (WIDTH - 2) + "╮", C_BORDER)
    canvas.put(0, 2, "├" + "─" * (WIDTH - 2) + "┤", C_BORDER)
    canvas.put(0, HEIGHT - 1, "╰" + "─" * (WIDTH - 2) + "╯", C_BORDER)
    for row in range(1, HEIGHT - 1):
        if row != 2:
            canvas.put(0, row, "│", C_BORDER)
            canvas.put(WIDTH - 1, row, "│", C_BORDER)

    # Header scoreboard (row 1)
    mins, secs = divmod(state.clock_seconds, 60)
    canvas.put(2, 1, "* WINTER GAMES *", C_GOLD + BOLD)
    canvas.put(20, 1, "TIMBER", C_RED_JERSEY + BOLD)
    canvas.put(27, 1, f"[{state.timber_score}]", C_SNOW + BOLD)
    canvas.put(31, 1, ":", C_TEXT)
    canvas.put(33, 1, f"[{state.birch_score}]", C_SNOW + BOLD)
    canvas.put(37, 1, "BIRCH", C_BLUE_JERSEY + BOLD)
    canvas.put(45, 1, f"P{state.period} {mins:02d}:{secs:02d}", C_ICE_SPARK)

    # Snowy pine backdrop (row 3) - symmetrically centered
    canvas.put(3, 3, "*  ·  /\\  /\\  *", C_SNOW)
    canvas.put(9, 3, "/\\", C_PINE)
    canvas.put(13, 3, "/\\", C_PINE)
    canvas.put(22, 3, "SNOWY PINE ARENA", C_GOLD)
    canvas.put(42, 3, "*  /\\  /\\  ·  *", C_SNOW)
    canvas.put(45, 3, "/\\", C_PINE)
    canvas.put(49, 3, "/\\", C_PINE)

    # Rink boards (rows 4..15)
    canvas.put(2, 4, "╭" + "─" * 54 + "╮", C_ICE_BOARD)
    canvas.put(2, 15, "╰" + "─" * 54 + "╯", C_ICE_BOARD)
    for row in range(5, 15):
        canvas.put(2, row, "│", C_ICE_BOARD)
        canvas.put(57, row, "│", C_ICE_BOARD)

    # Center ice red line & faceoff circle
    for row in range(5, 15):
        canvas.put(29, row, "│", C_ICE_LINE)
    canvas.put(27, 7, "(", C_ICE_LINE)
    canvas.put(31, 7, ")", C_ICE_LINE)
    canvas.put(27, 9, "(", C_ICE_LINE)
    canvas.put(31, 9, ")", C_ICE_LINE)
    canvas.put(29, 8, "┼", C_ICE_LINE)

    # Ice sparkles
    sparkles = [(8, 5), (19, 13), (38, 6), (49, 12), (14, 14), (44, 5)]
    for idx, (sx, sy) in enumerate(sparkles):
        ch = "·" if (state.tick + idx) % 4 != 0 else "+"
        canvas.put(sx, sy, ch, C_ICE_SPARK + DIM)

    # Left & right goals
    canvas.put(4, 6, "╭─┐", C_GOAL)
    canvas.put(4, 10, "╰─┘", C_GOAL)
    canvas.put(53, 6, "┌─╮", C_GOAL)
    canvas.put(53, 10, "└─╯", C_GOAL)
    for row in range(7, 10):
        canvas.put(4, row, "│", C_GOAL)
        canvas.put(5, row, "▒", C_GOAL_NET)
        canvas.put(6, row, "│", C_GOAL)
        canvas.put(53, row, "│", C_GOAL)
        canvas.put(54, row, "▒", C_GOAL_NET)
        canvas.put(55, row, "│", C_GOAL)

    # Goal light flash when someone scores
    if state.goal_timer > 0 and state.goal_timer % 2 == 0:
        if state.last_scorer == "BIRCH":
            canvas.put(3, 5, "*!*", C_GOAL_FLASH)
        else:
            canvas.put(54, 5, "*!*", C_GOAL_FLASH)

    # Puck motion trail & ice spray
    for idx, (tx, ty) in enumerate(state.puck_trail):
        if 3 <= tx <= 56 and 5 <= ty <= 14:
            trail_ch = "·" if idx < 2 else "~"
            canvas.put(tx, ty, trail_ch, C_SPRAY)

    # Draw both beavers
    _draw_beaver(
        canvas,
        round(state.left_x),
        round(state.left_y),
        facing_right=True,
        jersey_char="T",
        jersey_color=C_RED_JERSEY + BOLD,
        swinging=state.left_swing,
        celebrating=state.goal_timer > 0 and state.last_scorer == "TIMBER",
        tick=state.tick,
    )
    _draw_beaver(
        canvas,
        round(state.right_x),
        round(state.right_y),
        facing_right=False,
        jersey_char="B",
        jersey_color=C_BLUE_JERSEY + BOLD,
        swinging=state.right_swing,
        celebrating=state.goal_timer > 0 and state.last_scorer == "BIRCH",
        tick=state.tick,
    )

    # Draw puck on top
    px = max(4, min(55, round(state.puck_x)))
    py = max(5, min(14, round(state.puck_y)))
    canvas.put(px, py, "●", C_PUCK)

    # Commentary bar (row 16)
    msg = state.commentary[:54]
    msg_color = C_GOAL_FLASH if state.goal_timer > 0 else C_TEXT
    canvas.put(2, 16, "> " + msg.ljust(54), msg_color)

    return canvas.render()


def run_once() -> None:
    """Print one finished colour picture and exit."""
    lines = render_frame(make_once_state())
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 12.0) -> None:
    """Run the live terminal animation until Ctrl+C."""
    state = HockeyState()
    interval = 1.0 / fps
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.signal(signal.SIGINT, _handle_sigint)
    # Enter alternate screen and hide cursor
    sys.stdout.write("\033[?1049h\033[?25l")
    sys.stdout.flush()
    try:
        while not stop:
            frame_start = time.monotonic()
            lines = render_frame(state)
            sys.stdout.write("\033[H" + "\n".join(lines))
            sys.stdout.flush()
            state.step()
            elapsed = time.monotonic() - frame_start
            if elapsed < interval:
                time.sleep(interval - elapsed)
    except KeyboardInterrupt:
        pass
    finally:
        # Show cursor and leave alternate screen cleanly
        sys.stdout.write("\033[?25h\033[?1049l" + RESET)
        sys.stdout.flush()
        signal.signal(signal.SIGINT, old_handler)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Two beavers playing ice hockey in the terminal."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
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
