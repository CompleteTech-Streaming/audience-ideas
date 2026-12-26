"""A sheep in a scarf counting snowflakes — 60x18 terminal animation."""

from __future__ import annotations

import argparse
import random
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

FG_WHITE = "\033[97m"
FG_CYAN = "\033[96m"
FG_BLUE = "\033[94m"
FG_DIM_BLUE = "\033[2;34m"
FG_YELLOW = "\033[93m"
FG_RED = "\033[91m"
FG_GREEN = "\033[32m"
FG_BRIGHT_GREEN = "\033[92m"
FG_GRAY = "\033[90m"
FG_SILVER = "\033[37m"
FG_MAGENTA = "\033[95m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
CURSOR_HOME = "\033[H"


class Canvas:
    """Fixed-size 60x18 character-and-colour buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(s):
            if ch != "\n":
                self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the buffer to an ANSI-coloured string."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                c = self.colors[y][x]
                if c != cur_color:
                    if cur_color:
                        parts.append(RESET)
                    if c:
                        parts.append(c)
                    cur_color = c
                parts.append(self.chars[y][x])
            if cur_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


@dataclass
class Snowflake:
    """A single falling snowflake."""

    x: int
    y: int
    speed: int
    glyph: str
    color: str
    drift: int = 0


class Scene:
    """State and renderer for the sheep counting snowflakes."""

    SNOW_GLYPHS = [
        ("*", FG_WHITE),
        ("+", FG_CYAN),
        ("·", FG_SILVER),
        ("°", FG_BLUE),
    ]

    STARS = [
        (4, 2, "."),
        (11, 1, "+"),
        (19, 2, "."),
        (34, 1, "."),
        (51, 2, "+"),
        (56, 3, "."),
    ]

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.tick = 0
        self.count = 0
        self.flakes: list[Snowflake] = []
        self._init_flakes()

    def _make_flake(self, y: int | None = None) -> Snowflake:
        glyph, color = self.rng.choice(self.SNOW_GLYPHS)
        return Snowflake(
            x=self.rng.randint(1, WIDTH - 2),
            y=y if y is not None else 1,
            speed=self.rng.choice([1, 1, 2]),
            glyph=glyph,
            color=color,
            drift=self.rng.choice([-1, 0, 0, 1]),
        )

    def _init_flakes(self) -> None:
        self.flakes = [
            self._make_flake(y=self.rng.randint(1, HEIGHT - 4))
            for _ in range(18)
        ]

    def step(self) -> None:
        """Advance the animation by one frame."""
        self.tick += 1
        for flake in self.flakes:
            if self.tick % flake.speed == 0:
                flake.y += 1
                if self.tick % 3 == 0:
                    flake.x += flake.drift
                    if flake.x < 1:
                        flake.x = WIDTH - 2
                    elif flake.x > WIDTH - 2:
                        flake.x = 1

            # Landed on the snowy ground
            if flake.y >= HEIGHT - 3:
                self.count += 1
                new_flake = self._make_flake(y=1)
                flake.x = new_flake.x
                flake.y = new_flake.y
                flake.speed = new_flake.speed
                flake.glyph = new_flake.glyph
                flake.color = new_flake.color
                flake.drift = new_flake.drift

    def _bubble_text(self) -> str:
        """Return the sheep's current counting thought."""
        n = self.count
        if n == 0:
            return "Ooh, snow! 1..."
        if n % 25 == 0:
            return f"{n}! Getting cozy!"
        if n % 10 == 0:
            return f"{n}! So fluffy!"
        return f"{n}... {n + 1}... *"

    def draw(self) -> Canvas:
        """Render the current scene state onto a 60x18 Canvas."""
        c = Canvas(WIDTH, HEIGHT)

        # 1. Stars & crescent moon
        for sx, sy, sg in self.STARS:
            twinkle = FG_YELLOW if (self.tick + sx) % 7 == 0 else FG_GRAY
            c.put(sx, sy, sg, twinkle)

        c.text(44, 1, "_..", FG_YELLOW)
        c.text(43, 2, "/  .'", FG_YELLOW)
        c.text(43, 3, "\\  '.", FG_YELLOW)
        c.text(44, 4, "`''", FG_YELLOW)

        # 2. Distant pine tree on the right with a star on top
        tree_x = 49
        c.put(tree_x + 3, 6, "*", FG_YELLOW)
        c.text(tree_x + 3, 7, "/\\", FG_BRIGHT_GREEN)
        c.text(tree_x + 2, 8, "/  \\", FG_GREEN)
        c.text(tree_x + 1, 9, "/ /\\ \\", FG_BRIGHT_GREEN)
        c.text(tree_x + 1, 10, "/____\\", FG_GREEN)
        c.text(tree_x, 11, "/  /\\  \\", FG_BRIGHT_GREEN)
        c.text(tree_x, 12, "/______\\", FG_GREEN)
        c.text(tree_x + 3, 13, "||", FG_GRAY)
        c.text(tree_x + 3, 14, "||", FG_GRAY)

        # 3. Snowbank ground (rows 15 and 16)
        c.text(1, 15, "~~~___~~~___~~~___~~~___~~~___~~~___~~~___~~~___~~~___~~~_", FG_WHITE)
        c.text(1, 16, "  .     *      .     ·     .      *     ·     .     *     ", FG_SILVER)

        # 4. Falling snowflakes (background layer)
        for flake in self.flakes:
            if 1 <= flake.x < WIDTH - 1 and 1 <= flake.y < HEIGHT - 3:
                c.put(flake.x, flake.y, flake.glyph, flake.color)

        # 5. Speech bubble above/beside the sheep
        msg = self._bubble_text()
        bw = len(msg) + 2
        bx = 17
        by = 3
        c.text(bx, by, "╭" + "─" * bw + "╮", FG_CYAN)
        c.text(bx, by + 1, "│ " + msg + " │", FG_WHITE)
        c.text(bx, by + 2, "╰─v" + "─" * (bw - 2) + "╯", FG_CYAN)
        # Keep the text inside the bubble bright
        c.text(bx + 2, by + 1, msg, FG_YELLOW)

        # 6. The sheep in a scarf (rows 6..14)
        eye = "-" if self.tick % 16 in (0, 1) else "o"
        flutter = self.tick % 4 < 2

        # Fluffy crown & head (facing left)
        c.text(12, 6, ".~~~.", FG_WHITE)
        c.text(10, 7, f".(  {eye}  )~.", FG_WHITE)
        c.put(14, 7, eye, FG_CYAN)  # bright eye
        c.text(10, 8, "(   '-'  )", FG_SILVER)
        c.text(11, 8, "   '-'", FG_GRAY)

        # Striped scarf around the neck + fluttering tails
        c.text(11, 9, "`~", FG_WHITE)
        scarf = [("#", FG_RED), ("=", FG_YELLOW), ("#", FG_RED), ("=", FG_YELLOW), ("#", FG_RED)]
        for i, (ch, col) in enumerate(scarf):
            c.put(13 + i, 9, ch, col)
        c.text(18, 9, "~`", FG_WHITE)

        if flutter:
            c.text(20, 9, "~-~", FG_RED)
            c.put(21, 9, "-", FG_YELLOW)
            c.text(23, 10, "~-", FG_RED)
        else:
            c.text(20, 9, "-~-", FG_YELLOW)
            c.put(21, 9, "~", FG_RED)
            c.text(24, 10, "-~", FG_YELLOW)

        # Fluffy body
        c.text(9, 10, ".' ~  ~  ~  '.", FG_WHITE)
        c.text(8, 11, "(  ~  ~   ~  ~ )", FG_WHITE)
        c.text(9, 12, "'. ~  ~  ~  .'", FG_WHITE)
        c.text(10, 13, "'-.______.-'", FG_SILVER)

        # Legs & hooves
        c.text(13, 14, "||  ||", FG_GRAY)
        c.text(13, 15, "^^  ^^", FG_GRAY)

        # 7. Border & header counter
        count_str = f"[Count: {self.count:3d}]"
        title = " * Sheep's Snowflake Counter "
        fill_len = INNER_W - len(title) - len(count_str) - 1
        top_bar = "╭" + title + "─" * max(1, fill_len) + count_str + "─╮"
        c.text(0, 0, top_bar[:WIDTH], FG_BLUE)

        for y in range(1, HEIGHT - 1):
            c.put(0, y, "│", FG_BLUE)
            c.put(WIDTH - 1, y, "│", FG_BLUE)

        c.text(0, HEIGHT - 1, "╰" + "─" * INNER_W + "╯", FG_BLUE)
        # Highlight title & counter in header
        c.text(1, 0, title, FG_WHITE)
        c.text(WIDTH - 1 - len(count_str) - 1, 0, count_str, FG_YELLOW)

        return c


def run_once(seed: int = 42, steps: int = 14) -> int:
    """Render a single finished frame in colour and exit."""
    scene = Scene(seed=seed)
    for _ in range(steps):
        scene.step()
    print(scene.draw().render())
    return 0


def run_animation(fps: float = 6.0, seed: int = 42) -> int:
    """Run the terminal animation until Ctrl+C."""
    scene = Scene(seed=seed)
    delay = 1.0 / max(1.0, fps)

    def _handle_sigint(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    previous_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while True:
            frame = scene.draw().render()
            sys.stdout.write(CURSOR_HOME + frame)
            sys.stdout.flush()
            time.sleep(delay)
            scene.step()
    except KeyboardInterrupt:
        sys.stdout.write(f"\n{RESET}{SHOW_CURSOR}")
        sys.stdout.write(f"Goodnight, little sheep! Counted {scene.count} snowflakes.\n")
        sys.stdout.flush()
        return 0
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        sys.stdout.write(SHOW_CURSOR + RESET)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A sheep in a scarf counting snowflakes in a 60x18 terminal."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the snowflake-counting sheep."""
    args = parse_args(argv)
    if args.once:
        return run_once()
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
