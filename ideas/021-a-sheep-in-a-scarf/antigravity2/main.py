#!/usr/bin/env python3
"""A sheep in a scarf counting snowflakes."""

from __future__ import annotations

import argparse
import random
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_WHITE = "\x1b[97m"
FG_CYAN = "\x1b[96m"
FG_BLUE = "\x1b[94m"
FG_DARK_BLUE = "\x1b[34m"
FG_YELLOW = "\x1b[93m"
FG_RED = "\x1b[91m"
FG_GREEN = "\x1b[92m"
FG_DARK_GREEN = "\x1b[32m"
FG_MAGENTA = "\x1b[95m"
FG_GRAY = "\x1b[90m"
FG_BROWN = "\x1b[33m"


@dataclass
class Snowflake:
    """A single falling snowflake in the winter sky."""

    x: float
    y: float
    glyph: str
    speed: float
    drift: float
    color: str
    counted: bool = False


class CellBuffer:
    """2D character and ANSI-color buffer of fixed WIDTH x HEIGHT."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if inside bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def put_text(self, x: int, y: int, text: str, color: str = "") -> None:
        """Place a string horizontally starting at (x, y), clipped to bounds."""
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the buffer into ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            active_color = ""
            for x in range(self.width):
                color = self.colors[y][x]
                ch = self.chars[y][x]
                if color != active_color:
                    if active_color:
                        parts.append(RESET)
                    if color:
                        parts.append(color)
                    active_color = color
                parts.append(ch)
            if active_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


class SheepScene:
    """Simulation state for a sheep in a scarf counting snowflakes."""

    SNOW_GLYPHS = ("*", "❄", "+", "·", "❅")
    SNOW_COLORS = (FG_WHITE, FG_CYAN, FG_BLUE + BOLD, FG_WHITE)
    PHRASES = (
        "{n}! *baa*",
        "{n}... so fluffy!",
        "Ooh, #{n}!",
        "{n} snowflakes!",
        "Count: {n} *baa*",
    )

    def __init__(self, seed: int = 2026) -> None:
        self.rng = random.Random(seed)
        self.tick = 0
        self.counted = 0
        self.blink_ticks = 0
        self.ear_wiggle = 0
        self.phrase_idx = 0
        self.flakes: list[Snowflake] = []
        self.stars: list[tuple[int, int, int]] = [
            (21, 1, 0),
            (29, 2, 1),
            (37, 0, 2),
            (43, 3, 1),
            (56, 4, 0),
            (6, 4, 2),
            (15, 5, 1),
        ]
        for _ in range(18):
            self._spawn_flake(initial=True)

    def _spawn_flake(self, initial: bool = False) -> None:
        y = self.rng.uniform(0.0, HEIGHT - 3.5) if initial else 0.0
        x = self.rng.uniform(1.0, WIDTH - 2.0)
        glyph = self.rng.choice(self.SNOW_GLYPHS)
        speed = self.rng.uniform(0.28, 0.58)
        drift = self.rng.uniform(-0.18, 0.18)
        color = self.rng.choice(self.SNOW_COLORS)
        self.flakes.append(
            Snowflake(x=x, y=y, glyph=glyph, speed=speed, drift=drift, color=color)
        )

    def step(self) -> None:
        """Advance the animation by one frame."""
        self.tick += 1

        if self.blink_ticks > 0:
            self.blink_ticks -= 1
        elif self.tick % 27 == 0:
            self.blink_ticks = 2

        if self.tick % 12 == 0:
            self.ear_wiggle = 1 - self.ear_wiggle

        for flake in self.flakes:
            flake.y += flake.speed
            flake.x += flake.drift + (0.08 if (self.tick % 6 < 3) else -0.08)
            if flake.x < 1:
                flake.x = WIDTH - 2
            elif flake.x >= WIDTH - 1:
                flake.x = 1

            # Count snowflakes as they drift past the sheep's gaze level.
            if not flake.counted and flake.y >= 8.5:
                flake.counted = True
                self.counted += 1
                if self.counted % 5 == 0:
                    self.phrase_idx = (self.phrase_idx + 1) % len(self.PHRASES)

        # Recycle flakes that reach the snowbank.
        alive: list[Snowflake] = []
        respawn = 0
        for flake in self.flakes:
            if flake.y < HEIGHT - 2.2:
                alive.append(flake)
            else:
                respawn += 1
        self.flakes = alive
        for _ in range(respawn):
            self._spawn_flake(initial=False)

    def _draw_sky_and_hud(self, buf: CellBuffer) -> None:
        # Twinkling stars
        for sx, sy, phase in self.stars:
            twinkle = (self.tick + phase) % 6
            ch = "✦" if twinkle < 2 else "·"
            color = FG_YELLOW if twinkle < 2 else FG_DARK_BLUE + BOLD
            buf.put(sx, sy, ch, color)

        # Crescent moon in upper right
        buf.put_text(50, 1, ".-.", FG_YELLOW + BOLD)
        buf.put_text(49, 2, "(  (", FG_YELLOW + BOLD)
        buf.put_text(50, 3, "`-'", FG_YELLOW + BOLD)

        # Cozy snowflake counter badge in top-left
        badge = f" ❄ Snowflakes: {self.counted:<3} "
        top = "╭" + "─" * len(badge) + "╮"
        mid = "│" + badge + "│"
        bot = "╰" + "─" * len(badge) + "╯"
        buf.put_text(1, 0, top, FG_CYAN)
        buf.put_text(1, 1, mid, FG_CYAN)
        buf.put_text(3, 1, "❄", FG_WHITE + BOLD)
        buf.put_text(5, 1, "Snowflakes:", FG_WHITE)
        buf.put_text(17, 1, f"{self.counted:<3}", FG_YELLOW + BOLD)
        buf.put_text(1, 2, bot, FG_CYAN)

    def _draw_pine_tree(self, buf: CellBuffer) -> None:
        # Small snow-dusted pine tree on the right
        tree_x = 48
        buf.put_text(tree_x + 3, 9, "*", FG_YELLOW + BOLD)
        buf.put_text(tree_x + 2, 10, "/^\\", FG_GREEN + BOLD)
        buf.put_text(tree_x + 1, 11, "/^^^\\", FG_DARK_GREEN + BOLD)
        buf.put(tree_x + 3, 11, "o", FG_RED + BOLD)
        buf.put_text(tree_x, 12, "/~*~*~\\", FG_GREEN + BOLD)
        buf.put_text(tree_x - 1, 13, "/^^^^^^^\\", FG_DARK_GREEN + BOLD)
        buf.put(tree_x + 1, 13, "o", FG_CYAN + BOLD)
        buf.put(tree_x + 5, 13, "o", FG_YELLOW + BOLD)
        buf.put_text(tree_x + 2, 14, "|||", FG_BROWN)
        buf.put_text(tree_x + 2, 15, "|||", FG_BROWN)

    def _draw_ground(self, buf: CellBuffer) -> None:
        # Rolling snowdrifts at the bottom
        drift_16 = "  ~^~   ~^^~    ~^~      ~^^~   ~^~     ~^^~   ~^~    ~^^~  "
        drift_17 = "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~"
        buf.put_text(0, 15, "_" * WIDTH, FG_WHITE)
        buf.put_text(0, 16, drift_16[:WIDTH], FG_CYAN + BOLD)
        buf.put_text(0, 17, drift_17[:WIDTH], FG_WHITE + BOLD)

    def _draw_sheep(self, buf: CellBuffer) -> None:
        # Fluffy sheep on the left-center (cols 6..24, rows 7..15)
        ear_l = "<" if self.ear_wiggle == 0 else "("
        ear_r = ">" if self.ear_wiggle == 0 else ")"
        eyes = "-  -" if self.blink_ticks > 0 else "^  ^"

        # Wool crown & face
        buf.put_text(11, 7, ".~~~~.", FG_WHITE + BOLD)
        buf.put_text(8, 8, f"{ear_l}( {eyes} ){ear_r}", FG_WHITE + BOLD)
        if self.blink_ticks == 0:
            buf.put(11, 8, "^", FG_CYAN + BOLD)
            buf.put(14, 8, "^", FG_CYAN + BOLD)
        buf.put_text(10, 9, "'-( w )-'", FG_WHITE + BOLD)
        buf.put(14, 9, "w", FG_MAGENTA + BOLD)

        # Cozy striped scarf around neck (row 10) + fluttering tail
        scarf_pattern = "▓▓▒▒▓▓▒▒▓▓"
        buf.put_text(9, 10, "(", FG_WHITE + BOLD)
        for i, ch in enumerate(scarf_pattern):
            color = FG_RED + BOLD if ch == "▓" else FG_GREEN + BOLD
            buf.put(10 + i, 10, ch, color)
        buf.put_text(20, 10, ")", FG_WHITE + BOLD)

        # Fluttering scarf tail
        tail = "~~*" if (self.tick % 4 < 2) else "~*~"
        buf.put_text(21, 10, tail[0], FG_RED + BOLD)
        buf.put_text(22, 10, tail[1], FG_GREEN + BOLD)
        buf.put_text(23, 10, tail[2], FG_RED + BOLD)

        # Fluffy wool body
        buf.put_text(7, 11, ".(  o  o  o  ).", FG_WHITE + BOLD)
        buf.put_text(6, 12, "(   o  o  o  o   )", FG_WHITE + BOLD)
        buf.put_text(7, 13, "`-(  o  o  o  )-'", FG_WHITE + BOLD)
        buf.put_text(9, 14, "||", FG_GRAY + BOLD)
        buf.put_text(19, 14, "||", FG_GRAY + BOLD)
        buf.put_text(9, 15, "^^", FG_GRAY + BOLD)
        buf.put_text(19, 15, "^^", FG_GRAY + BOLD)

    def _draw_speech_bubble(self, buf: CellBuffer) -> None:
        phrase = self.PHRASES[self.phrase_idx].format(n=self.counted)
        inner = f" {phrase} "
        top = "╭" + "─" * len(inner) + "╮"
        mid = "│" + inner + "│"
        bot = "╰─v" + "─" * max(0, len(inner) - 2) + "╯"

        bx, by = 22, 5
        buf.put_text(bx, by, top, FG_YELLOW)
        buf.put_text(bx, by + 1, mid, FG_YELLOW)
        buf.put_text(bx + 1, by + 1, inner, FG_WHITE + BOLD)
        buf.put_text(bx, by + 2, bot, FG_YELLOW)

    def _draw_snowflakes(self, buf: CellBuffer) -> None:
        for flake in self.flakes:
            fx = int(round(flake.x))
            fy = int(round(flake.y))
            if 0 <= fx < WIDTH and 0 <= fy < HEIGHT - 2:
                # Don't overwrite the HUD box or sheep face
                if (1 <= fx <= 22 and 0 <= fy <= 2) or (6 <= fx <= 24 and 7 <= fy <= 15):
                    continue
                buf.put(fx, fy, flake.glyph, flake.color)

    def render_frame(self) -> str:
        """Render the current scene state to a 60x18 ANSI string."""
        buf = CellBuffer(WIDTH, HEIGHT)
        self._draw_sky_and_hud(buf)
        self._draw_ground(buf)
        self._draw_pine_tree(buf)
        self._draw_snowflakes(buf)
        self._draw_speech_bubble(buf)
        self._draw_sheep(buf)
        return buf.render()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A sheep in a scarf counting snowflakes."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def run_once() -> int:
    """Render a single finished frame and exit."""
    scene = SheepScene(seed=2026)
    for _ in range(25):
        scene.step()
    print(scene.render_frame())
    return 0


def run_animation() -> int:
    """Run the terminal animation until Ctrl+C."""
    scene = SheepScene(seed=2026)
    running = True

    def _handle_signal(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while running:
            sys.stdout.write("\x1b[H" + scene.render_frame())
            sys.stdout.flush()
            scene.step()
            time.sleep(0.16)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        return run_once()
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
