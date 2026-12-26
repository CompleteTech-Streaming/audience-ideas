"""A steam train crossing a bridge in a snowstorm."""

from __future__ import annotations

import argparse
import random
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
FPS = 15

# ANSI 256-color foreground codes
RESET = "\033[0m"
COL_SKY_STAR = "\033[38;5;60m"
COL_CLOUD = "\033[38;5;240m"
COL_MOUNTAIN = "\033[38;5;24m"
COL_SNOW_CAP = "\033[38;5;153m"
COL_PINE = "\033[38;5;22m"
COL_PINE_SNOW = "\033[38;5;195m"
COL_CLIFF = "\033[38;5;238m"
COL_BRIDGE = "\033[38;5;244m"
COL_BRIDGE_DARK = "\033[38;5;239m"
COL_RAIL = "\033[38;5;250m"
COL_RIVER = "\033[38;5;25m"
COL_RIVER_FOAM = "\033[38;5;117m"
COL_RIVER_GLOW = "\033[38;5;220m"

COL_LOCO_BODY = "\033[38;5;160m"   # Classic deep red
COL_LOCO_DARK = "\033[38;5;236m"   # Dark iron boiler
COL_LOCO_TRIM = "\033[38;5;214m"   # Brass trim
COL_WHEEL = "\033[38;5;248m"
COL_COAL = "\033[38;5;234m"
COL_COACH = "\033[38;5;28m"        # Holiday pine green
COL_COACH_ROOF = "\033[38;5;252m"  # Snow-dusted roof
COL_WINDOW = "\033[38;5;226m"      # Warm golden light
COL_HEADLAMP = "\033[38;5;229m"
COL_BEAM = "\033[38;5;222m"

COL_STEAM = ("\033[38;5;255m", "\033[38;5;251m", "\033[38;5;246m", "\033[38;5;242m")
COL_SNOW = ("\033[38;5;255m", "\033[38;5;195m", "\033[38;5;153m", "\033[38;5;250m")

BRIDGE_Y = 8
RIVER_Y = 15


@dataclass
class Snowflake:
    x: float
    y: float
    vx: float
    vy: float
    char: str
    color: str


@dataclass
class SteamPuff:
    x: float
    y: float
    vx: float
    vy: float
    age: int
    max_age: int


class Canvas:
    """Fixed-size 60x18 character + ANSI-color canvas."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str | None]] = [[None] * width for _ in range(height)]

    def set(self, x: int, y: int, ch: str, color: str | None = None) -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def get(self, x: int, y: int) -> str:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.chars[y][x]
        return " "

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        color: str | None = None,
        transparent_space: bool = False,
    ) -> None:
        if not (0 <= y < self.height):
            return
        for idx, ch in enumerate(text):
            if transparent_space and ch == " ":
                continue
            self.set(x + idx, y, ch, color)

    def render(self, use_color: bool = True) -> list[str]:
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            if not use_color:
                lines.append("".join(row_chars))
                continue
            row_cols = self.colors[y]
            parts: list[str] = []
            active_col: str | None = None
            for x in range(self.width):
                col = row_cols[x]
                if col != active_col:
                    if col is None:
                        parts.append(RESET)
                    else:
                        parts.append(col)
                    active_col = col
                parts.append(row_chars[x])
            if active_col is not None:
                parts.append(RESET)
            lines.append("".join(parts))
        return lines


class Scene:
    """Simulates the snowstorm, steam plume, and train crossing the bridge."""

    def __init__(self, seed: int = 2026) -> None:
        self.rng = random.Random(seed)
        self.frame = 0
        self.train_front_x = -4.0
        self.train_speed = 0.55
        self.flakes: list[Snowflake] = self._init_snow(75)
        self.steam: list[SteamPuff] = []

    def _init_snow(self, count: int) -> list[Snowflake]:
        chars = ("*", "·", ".", ",", "'")
        flakes: list[Snowflake] = []
        for _ in range(count):
            depth = self.rng.random()
            flakes.append(
                Snowflake(
                    x=self.rng.uniform(0, WIDTH),
                    y=self.rng.uniform(0, HEIGHT),
                    vx=-0.45 - depth * 0.75,
                    vy=0.22 + depth * 0.35,
                    char=self.rng.choice(chars),
                    color=self.rng.choice(COL_SNOW),
                )
            )
        return flakes

    def step(self) -> None:
        self.frame += 1
        self.train_front_x += self.train_speed
        if self.train_front_x > WIDTH + 60:
            self.train_front_x = -4.0
            self.steam.clear()

        # Move snow in gusting wind
        gust = 0.15 if (self.frame // 25) % 3 == 1 else 0.0
        for flake in self.flakes:
            flake.x = (flake.x + flake.vx - gust) % WIDTH
            flake.y += flake.vy
            if flake.y >= HEIGHT:
                flake.y -= HEIGHT
                flake.x = self.rng.uniform(0, WIDTH)

        # Spawn steam from locomotive smokestack
        stack_x = self.train_front_x - 4.0
        if -2 <= stack_x <= WIDTH + 4:
            for _ in range(2):
                self.steam.append(
                    SteamPuff(
                        x=stack_x + self.rng.uniform(-0.3, 0.3),
                        y=3.5,
                        vx=-0.35 - self.rng.uniform(0.1, 0.45),
                        vy=-0.12 - self.rng.uniform(0.0, 0.16),
                        age=0,
                        max_age=self.rng.randint(14, 24),
                    )
                )

        # Update steam puffs
        alive: list[SteamPuff] = []
        for puff in self.steam:
            puff.age += 1
            if puff.age < puff.max_age:
                puff.x += puff.vx
                puff.y += puff.vy
                puff.vx *= 0.98
                puff.vy *= 0.95
                alive.append(puff)
        self.steam = alive

    def _draw_backdrop(self, canvas: Canvas) -> None:
        # Distant snowy mountains
        peaks = [
            (2, 5, 11),
            (13, 4, 15),
            (31, 5, 13),
            (44, 3, 15),
        ]
        for px, top_y, half_w in peaks:
            for dy in range(BRIDGE_Y - top_y):
                y = top_y + dy
                span = max(1, (dy * half_w) // max(1, BRIDGE_Y - top_y))
                for dx in range(-span, span + 1):
                    x = px + dx
                    if dy <= 1:
                        ch = "^" if dy == 0 and dx == 0 else "░"
                        col = COL_SNOW_CAP
                    elif dx == -span:
                        ch, col = "/", COL_MOUNTAIN
                    elif dx == span:
                        ch, col = "\\", COL_MOUNTAIN
                    else:
                        ch, col = "▒", COL_MOUNTAIN
                    canvas.set(x, y, ch, col)

    def _draw_bridge_and_gorge(self, canvas: Canvas) -> None:
        # Gorge cliffs on left and right edges
        for y in range(BRIDGE_Y, HEIGHT):
            depth = y - BRIDGE_Y
            left_w = max(2, 6 - depth // 3)
            right_w = max(2, 6 - depth // 3)
            for x in range(left_w):
                canvas.set(x, y, "▓" if x == left_w - 1 else "█", COL_CLIFF)
            for x in range(WIDTH - right_w, WIDTH):
                canvas.set(x, y, "▓" if x == WIDTH - right_w else "█", COL_CLIFF)

        # Snow-covered pine trees on cliffs (kept clear of the train deck)
        pines = [(1, 5), (57, 5)]
        for tx, ty in pines:
            canvas.draw_text(tx - 1, ty, " ^ ", COL_PINE_SNOW, transparent_space=True)
            canvas.draw_text(tx - 1, ty + 1, "/▒\\", COL_PINE_SNOW)
            canvas.draw_text(tx - 1, ty + 2, "/▓\\", COL_PINE)

        # Bridge deck & snow-dusted rails
        for x in range(WIDTH):
            canvas.set(x, BRIDGE_Y, "═", COL_RAIL)
            canvas.set(x, BRIDGE_Y + 1, "▓" if x % 3 == 0 else "█", COL_BRIDGE)

        # Stone piers and arches spanning the gorge
        pier_xs = (14, 29, 44)
        for px in pier_xs:
            for y in range(BRIDGE_Y + 1, HEIGHT):
                canvas.draw_text(px, y, "▐██▌", COL_BRIDGE_DARK)

        # Arches between piers
        spans = ((6, 14), (18, 29), (33, 44), (48, 54))
        for left_x, right_x in spans:
            canvas.draw_text(left_x, BRIDGE_Y + 2, "╭", COL_BRIDGE)
            canvas.draw_text(right_x - 1, BRIDGE_Y + 2, "╮", COL_BRIDGE)
            for x in range(left_x + 1, right_x - 1):
                canvas.set(x, BRIDGE_Y + 2, "─", COL_BRIDGE)
            for arch_y in (BRIDGE_Y + 3, BRIDGE_Y + 4):
                canvas.set(left_x, arch_y, "│", COL_BRIDGE_DARK)
                canvas.set(right_x - 1, arch_y, "│", COL_BRIDGE_DARK)

        # Icy river at the bottom of the gorge
        phase = self.frame // 3
        for y in range(RIVER_Y, HEIGHT):
            for x in range(6, WIDTH - 6):
                if any(px <= x < px + 4 for px in pier_xs):
                    continue
                wave = (x + phase + y * 3) % 7
                if wave == 0:
                    canvas.set(x, y, "~", COL_RIVER_FOAM)
                elif wave == 3:
                    canvas.set(x, y, "≈", COL_RIVER)
                else:
                    canvas.set(x, y, "-", COL_RIVER)

    def _draw_steam(self, canvas: Canvas) -> None:
        for puff in self.steam:
            ratio = puff.age / max(1, puff.max_age)
            if ratio < 0.25:
                ch, col = "▓", COL_STEAM[0]
            elif ratio < 0.5:
                ch, col = "▒", COL_STEAM[1]
            elif ratio < 0.78:
                ch, col = "░", COL_STEAM[2]
            else:
                ch, col = "·", COL_STEAM[3]
            canvas.set(int(round(puff.x)), int(round(puff.y)), ch, col)

    def _draw_train(self, canvas: Canvas) -> None:
        fx = int(round(self.train_front_x))
        spin = (self.frame // 2) % 2
        w_big = "O" if spin == 0 else "0"
        w_sml = "o" if spin == 0 else "°"

        # Locomotive (17 cols: fx - 16 .. fx)
        lx = fx - 16
        canvas.draw_text(lx, 4, " ____", COL_COACH_ROOF)
        canvas.draw_text(lx + 10, 4, "_||_", COL_LOCO_TRIM)

        canvas.draw_text(lx, 5, "|", COL_LOCO_BODY)
        canvas.draw_text(lx + 1, 5, " [] ", COL_WINDOW)
        canvas.draw_text(lx + 5, 5, "|", COL_LOCO_BODY)
        canvas.draw_text(lx + 6, 5, "____/", COL_LOCO_DARK)
        canvas.draw_text(lx + 11, 5, " || ", COL_LOCO_DARK)
        canvas.draw_text(lx + 15, 5, "\\", COL_LOCO_DARK)

        canvas.draw_text(lx, 6, "|____|", COL_LOCO_BODY)
        canvas.draw_text(lx + 6, 6, "=======", COL_LOCO_DARK)
        canvas.draw_text(lx + 13, 6, "[O]>", COL_HEADLAMP)

        canvas.draw_text(lx, 7, f" {w_sml}-{w_big}-{w_big}---{w_big}-{w_big}", COL_WHEEL)
        canvas.draw_text(lx + 13, 7, "--/\\", COL_LOCO_TRIM)

        # Headlamp beam cutting into the snowstorm
        for dx in range(1, 7):
            bx = fx + dx
            if dx <= 2:
                canvas.set(bx, 6, "=", COL_HEADLAMP)
            elif dx <= 4:
                canvas.set(bx, 6, "-", COL_BEAM)
                canvas.set(bx, 5, ".", COL_BEAM)
                canvas.set(bx, 7, ".", COL_BEAM)
            else:
                canvas.set(bx, 6, "·", COL_BEAM)

        # Coal tender (10 cols: lx - 10 .. lx - 1)
        tx = lx - 10
        canvas.draw_text(tx + 1, 5, " .▓▓▓▓. ", COL_COAL)
        canvas.draw_text(tx, 6, "|_______|-", COL_LOCO_DARK)
        canvas.draw_text(tx + 1, 7, f"{w_sml}     {w_sml}", COL_WHEEL)

        # Two passenger coaches (14 cols + 1 coupler = 15 cols each)
        for idx in range(2):
            cx = tx - 15 * (idx + 1)
            canvas.draw_text(cx, 4, " ____________ ", COL_COACH_ROOF)
            canvas.draw_text(cx, 5, "|", COL_COACH)
            canvas.draw_text(cx + 1, 5, " [] [] [] []", COL_WINDOW)
            canvas.draw_text(cx + 13, 5, "|", COL_COACH)
            canvas.draw_text(cx, 6, "|____________|-", COL_COACH)
            canvas.draw_text(cx + 2, 7, f"{w_sml}-{w_sml}    {w_sml}-{w_sml}", COL_WHEEL)

        # Warm window reflections shimmering in the river below
        for x in range(max(6, tx - 30), min(WIDTH - 6, fx + 2)):
            ch = canvas.get(x, 5)
            if ch in ("[", "]") and (x + self.frame) % 3 == 0:
                ry = RIVER_Y + ((x + self.frame) % 2)
                if canvas.get(x, ry) in ("-", "~", "≈"):
                    canvas.set(x, ry, "~", COL_RIVER_GLOW)

    def _draw_snow(self, canvas: Canvas, foreground: bool) -> None:
        # Split snow into background (sky/mountains) and sparse foreground
        solid_chars = {"█", "▓", "▌", "▐", "|", "=", "[", "]", "_", "═"}
        for idx, flake in enumerate(self.flakes):
            is_fg = idx % 4 == 0
            if is_fg != foreground:
                continue
            x = int(flake.x) % WIDTH
            y = int(flake.y) % HEIGHT
            if foreground and canvas.get(x, y) in solid_chars:
                continue
            canvas.set(x, y, flake.char, flake.color)

    def render(self, use_color: bool = True) -> list[str]:
        canvas = Canvas(WIDTH, HEIGHT)
        self._draw_backdrop(canvas)
        self._draw_snow(canvas, foreground=False)
        self._draw_bridge_and_gorge(canvas)
        self._draw_steam(canvas)
        self._draw_train(canvas)
        self._draw_snow(canvas, foreground=True)
        return canvas.render(use_color=use_color)


def build_once_frame() -> list[str]:
    """Build the finished --once picture with developed steam and snow."""
    scene = Scene(seed=2026)
    # Advance until the train is framed across the bridge with a full steam plume
    for _ in range(109):
        scene.step()
    return scene.render(use_color=True)


def run_animation() -> None:
    """Run the live 60x18 terminal animation until Ctrl+C."""
    scene = Scene(seed=2026)
    sys.stdout.write("\033[?25l\033[2J\033[H")
    sys.stdout.flush()
    try:
        while True:
            lines = scene.render(use_color=True)
            sys.stdout.write("\033[H" + "\n".join(lines))
            sys.stdout.flush()
            scene.step()
            time.sleep(1.0 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A steam train crossing a bridge in a snowstorm."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        print("\n".join(build_once_frame()))
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
