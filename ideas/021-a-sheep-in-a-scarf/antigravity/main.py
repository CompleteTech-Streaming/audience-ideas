#!/usr/bin/env python3
"""A sheep in a scarf counting snowflakes."""

from __future__ import annotations

import argparse
import random
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
INNER_W = WIDTH - 2
INNER_H = HEIGHT - 2

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# ANSI foreground colors
WHITE = "\033[97m"
SILVER = "\033[37m"
GRAY = "\033[90m"
CYAN = "\033[96m"
BLUE = "\033[94m"
YELLOW = "\033[93m"
RED = "\033[91m"
GREEN = "\033[92m"
CREAM = "\033[38;5;223m"
PINK = "\033[38;5;218m"
SKY_BLUE = "\033[38;5;117m"
DARK_BLUE = "\033[38;5;24m"

ANSI_RE = re.compile(r"\033\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences for length measurement."""
    return ANSI_RE.sub("", text)


@dataclass
class Snowflake:
    x: float
    y: float
    char: str
    vy: float
    vx: float
    phase: float
    color: str
    counted: bool = False


class Canvas:
    """Fixed-size 60x18 character-and-color grid."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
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


class Scene:
    """Simulation state for the sheep counting snowflakes."""

    SNOW_CHARS = ("*", "+", "·", "°", "*")
    SNOW_COLORS = (WHITE, CYAN, SKY_BLUE, WHITE, SILVER)

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.frame = 0
        self.count = 0
        self.flakes: list[Snowflake] = []
        self._init_flakes()

    def _spawn_flake(self, y: float | None = None) -> Snowflake:
        return Snowflake(
            x=self.rng.uniform(2, INNER_W - 2),
            y=y if y is not None else self.rng.uniform(1.0, 2.5),
            char=self.rng.choice(self.SNOW_CHARS),
            vy=self.rng.uniform(0.28, 0.55),
            vx=self.rng.uniform(-0.12, 0.08),
            phase=self.rng.uniform(0.0, 6.28),
            color=self.rng.choice(self.SNOW_COLORS),
            counted=False,
        )

    def _init_flakes(self) -> None:
        for _ in range(18):
            y = self.rng.uniform(1.2, 13.5)
            f = self._spawn_flake(y=y)
            if y > 10.0:
                f.counted = True
                self.count += 1
            self.flakes.append(f)

    def step(self) -> None:
        self.frame += 1
        for i, f in enumerate(self.flakes):
            sway = 0.14 if (self.frame + int(f.phase * 3)) % 6 < 3 else -0.10
            f.x += f.vx + sway * 0.4
            f.y += f.vy

            if f.x < 2:
                f.x = INNER_W - 2
            elif f.x >= INNER_W - 1:
                f.x = 2.0

            if not f.counted and f.y >= 11.5:
                f.counted = True
                self.count += 1

            if f.y >= 15.0:
                self.flakes[i] = self._spawn_flake(y=1.0)

    def _draw_border(self, c: Canvas) -> None:
        c.put(0, 0, "╭", DARK_BLUE)
        c.put(WIDTH - 1, 0, "╮", DARK_BLUE)
        c.put(0, HEIGHT - 1, "╰", DARK_BLUE)
        c.put(WIDTH - 1, HEIGHT - 1, "╯", DARK_BLUE)

        for x in range(1, WIDTH - 1):
            c.put(x, 0, "─", DARK_BLUE)
            c.put(x, HEIGHT - 1, "─", DARK_BLUE)

        for y in range(1, HEIGHT - 1):
            c.put(0, y, "│", DARK_BLUE)
            c.put(WIDTH - 1, y, "│", DARK_BLUE)

        title = " * Sheep Counting Snowflakes * "
        c.text(2, 0, title, BOLD + CYAN)

        badge = f" Counted: {self.count:02d} "
        c.text(WIDTH - len(badge) - 2, 0, badge, BOLD + YELLOW)

        hint = " Ctrl+C to quit "
        c.text(WIDTH - len(hint) - 2, HEIGHT - 1, hint, DIM + SILVER)

    def _draw_sky(self, c: Canvas) -> None:
        # Crescent moon in top-left
        c.text(4, 2, " _.._", YELLOW)
        c.text(4, 3, "/  .`", YELLOW)
        c.text(4, 4, "\\  `.", YELLOW)
        c.text(4, 5, " `--'", YELLOW)

        # Twinkling stars
        stars = [(12, 2), (20, 3), (28, 2), (48, 2), (54, 4), (16, 5), (52, 6)]
        for idx, (sx, sy) in enumerate(stars):
            ch = "." if (self.frame // 4 + idx) % 3 == 0 else "·"
            col = YELLOW if (self.frame // 3 + idx) % 4 == 0 else GRAY
            c.put(sx, sy, ch, col)

    def _draw_tree_and_ground(self, c: Canvas) -> None:
        # Small snow-dusted pine tree on the left
        tree = [
            (7, 9, "^", GREEN),
            (6, 10, "/\\", GREEN),
            (5, 11, "/  \\", GREEN),
            (4, 12, "/    \\", GREEN),
            (3, 13, "/______\\", GREEN),
            (6, 14, "||", CREAM),
        ]
        for tx, ty, s, col in tree:
            c.text(tx, ty, s, col)
        # Snow caps on tree
        c.put(7, 9, "*", WHITE)
        c.put(6, 10, "*", WHITE)
        c.put(8, 11, "*", WHITE)
        c.put(4, 12, "*", WHITE)
        c.put(9, 13, "*", WHITE)

        # Rolling snowdrift on rows 15-16
        for x in range(1, WIDTH - 1):
            if x in (1, 2, 18, 19, 20, 56, 57):
                c.put(x, 15, "▄", WHITE)
            else:
                c.put(x, 15, "█", WHITE)
            c.put(x, 16, "█", WHITE)
        # Subtle snow texture
        for sx in (5, 14, 23, 33, 46, 53):
            c.put(sx, 16, "░", SKY_BLUE)

    def _draw_sheep(self, c: Canvas) -> None:
        # Sheep stands on the right-center, facing left, looking up at snowflakes
        blink = (self.frame % 26) in (24, 25)
        eye = "-" if blink else "o"
        flutter = (self.frame // 3) % 2

        # Fluffy wool top of head
        c.text(30, 9, ",@@@@,", BOLD + WHITE)
        # Ear + face + back wool
        c.text(28, 10, "d(", CREAM)
        c.put(30, 10, eye, BOLD + CYAN)
        c.text(31, 10, "  ", CREAM)
        c.put(33, 10, eye, BOLD + CYAN)
        c.text(34, 10, " )@", CREAM)
        c.text(37, 10, ",@@@@@@@@,", BOLD + WHITE)

        # Snout + body wool
        c.text(29, 11, "(  v  )", CREAM)
        c.text(36, 11, "@(@@@@@@@@@@)", BOLD + WHITE)

        # Colorful striped winter scarf around neck
        c.put(29, 12, "╭", RED)
        scarf_mid = [
            ("▓", RED),
            ("▓", GREEN),
            ("▓", YELLOW),
            ("▓", RED),
            ("▓", GREEN),
        ]
        for idx, (sch, scol) in enumerate(scarf_mid):
            c.put(30 + idx, 12, sch, BOLD + scol)
        c.put(35, 12, "╮", RED)
        c.text(36, 12, "@@@@@@@@@@@@@)", BOLD + WHITE)

        # Lower scarf wrap + wool belly
        c.put(29, 13, "╰", GREEN)
        c.text(30, 13, "═", RED)
        c.text(31, 13, "▓▓▓", BOLD + YELLOW)
        c.text(34, 13, "═", RED)
        c.put(35, 13, "╯", GREEN)
        c.text(36, 13, "\\@@@@@@@@@@@/", BOLD + WHITE)

        # Dangling scarf ends + 2 pairs of legs standing in the snow
        if flutter == 0:
            c.put(31, 14, "▓", BOLD + RED)
            c.put(32, 14, "~", YELLOW)
            c.put(33, 14, "▓", BOLD + GREEN)
        else:
            c.put(31, 14, "~", YELLOW)
            c.put(32, 14, "▓", BOLD + RED)
            c.put(33, 14, "~", GREEN)
        c.text(37, 14, "||", GRAY)
        c.text(46, 14, "||", GRAY)

        # Cozy breath puff in cold air every few frames
        if self.frame % 14 in (2, 3, 4):
            c.put(27, 11, "°", SKY_BLUE)
        elif self.frame % 14 in (5, 6):
            c.put(25, 10, "o", DIM + SKY_BLUE)

        # Speech bubble above the sheep
        n = self.count
        if n == 0:
            msg = "Ready!"
        elif n % 10 == 0:
            msg = f"{n}! So cozy"
        else:
            msg = f"{max(1, n - 1)}.. {n}!"

        bubble_w = max(10, len(msg) + 4)
        bx = 24
        by = 5
        c.put(bx, by, "╭", SILVER)
        for i in range(1, bubble_w - 1):
            c.put(bx + i, by, "─", SILVER)
        c.put(bx + bubble_w - 1, by, "╮", SILVER)

        c.put(bx, by + 1, "│", SILVER)
        c.text(bx + 1, by + 1, " " * (bubble_w - 2))
        c.text(bx + 2, by + 1, msg, BOLD + YELLOW)
        c.put(bx + bubble_w - 1, by + 1, "│", SILVER)

        c.put(bx, by + 2, "╰", SILVER)
        for i in range(1, bubble_w - 1):
            c.put(bx + i, by + 2, "─", SILVER)
        c.put(bx + 4, by + 2, "╮", SILVER)
        c.put(bx + bubble_w - 1, by + 2, "╯", SILVER)
        c.put(bx + 4, by + 3, "╰", SILVER)

    def _draw_flakes(self, c: Canvas) -> None:
        for f in self.flakes:
            fx = int(round(f.x))
            fy = int(round(f.y))
            if 1 <= fx < WIDTH - 1 and 1 <= fy < HEIGHT - 2:
                c.put(fx, fy, f.char, f.color)

    def render_frame(self) -> str:
        c = Canvas()
        self._draw_sky(c)
        self._draw_flakes(c)
        self._draw_tree_and_ground(c)
        self._draw_sheep(c)
        self._draw_border(c)
        return c.render()


def run_once(seed: int = 42, frames: int = 18) -> str:
    """Advance the scene to a lively state and return one rendered frame."""
    scene = Scene(seed=seed)
    for _ in range(frames):
        scene.step()
    return scene.render_frame()


def run_animation(fps: float = 10.0) -> int:
    """Run the terminal animation until Ctrl+C."""
    scene = Scene()
    delay = 1.0 / fps
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    try:
        sys.stdout.write("\033[?25l\033[2J")
        sys.stdout.flush()
        while not stop:
            frame_str = scene.render_frame()
            sys.stdout.write("\033[H" + frame_str)
            sys.stdout.flush()
            time.sleep(delay)
            scene.step()
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write("\033[?25h" + RESET + "\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A sheep in a scarf counting snowflakes."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        print(run_once())
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
