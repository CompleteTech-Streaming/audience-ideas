#!/usr/bin/env python3
"""A bear family sleeping while snow piles up outside the den."""

from __future__ import annotations

import argparse
import math
import random
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

# 256-color ANSI foreground helpers
def fg(code: int) -> str:
    return f"\x1b[38;5;{code}m"


def fg_bg(fg_code: int, bg_code: int) -> str:
    return f"\x1b[38;5;{fg_code};48;5;{bg_code}m"


# Palette (256-color codes)
C_SKY_BG = 17       # Deep midnight blue
C_DEN_BG = 52       # Very dark warm mahogany/amber-brown
C_STAR = fg(229)    # Soft pale yellow
C_MOON = fg(228)    # Warm moon yellow
C_SNOW = fg(255)    # Bright crisp white
C_SNOW_DIM = fg(195)  # Icy pale blue-white
C_SNOW_SHADOW = fg(153)  # Cool blue-gray snow shadow
C_PINE = fg(28)     # Deep forest green
C_PINE_TOP = fg(34) # Slightly lighter pine green
C_TRUNK = fg(94)    # Wood brown
C_EARTH = fg(94)    # Den outer earth/rock
C_EARTH_DARK = fg(58)  # Den inner wall
C_DEN_WARM = fg(179)   # Warm amber glow
C_BEDDING = fg(136)    # Dry leaves / moss
C_PAPA = fg(130)       # Rich warm brown
C_MAMA = fg(173)       # Soft cinnamon
C_CUB = fg(216)        # Warm cream-tan
C_NOSE = fg(16)        # Dark snout/eyes
C_ZZZ_BRIGHT = fg(229) # Bright sleepy Z
C_ZZZ_MID = fg(180)    # Fading Z
C_ZZZ_DIM = fg(137)    # Almost faded Z

SNOW_BLOCKS = " ▁▂▃▄▅▆▇█"


@dataclass
class Snowflake:
    x: float
    y: float
    vy: float
    vx: float
    char: str
    phase: float


@dataclass
class ZzzParticle:
    x: float
    y: float
    age: int
    max_age: int
    char: str


class Canvas:
    """60x18 character + color cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.styles: list[list[str]] = [[""] * width for _ in range(height)]

    def set(self, x: int, y: int, ch: str, style: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            self.styles[y][x] = style

    def draw_text(self, x: int, y: int, text: str, style: str = "") -> None:
        for i, ch in enumerate(text):
            if ch != "\x00":
                self.set(x + i, y, ch, style)

    def render(self) -> str:
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            last_style = None
            for x in range(self.width):
                style = self.styles[y][x]
                if style != last_style:
                    parts.append(RESET + style if style else RESET)
                    last_style = style
                parts.append(self.chars[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def is_inside_den(x: int, y: int) -> bool:
    """Return True if (x, y) is inside the warm den interior."""
    if x < 26 or x > 56:
        return False
    if y < 6 or y > 15:
        return False
    if y == 6 and (x < 28 or x > 54):
        return False
    if y == 7 and (x < 27 or x > 55):
        return False
    return True


def roof_y_at(x: int) -> int | None:
    """Return the y coordinate just above the den hill surface for roof snow."""
    if x == 26 or x == 56:
        return 5
    if 27 <= x <= 55:
        return 4
    return None


class BearDenScene:
    """Simulates and renders the sleeping bear family and piling snow."""

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.frame = 0

        # Snow height in eighths of a cell (0..40) on the outside ground (x=0..25)
        self.ground_snow: list[float] = [
            6.0 + 2.0 * math.sin(x * 0.25) + (0.25 * x if x > 14 else 0.0)
            for x in range(26)
        ]
        # Snow height on the den roof (x=26..56) in eighths (0..8)
        self.roof_snow: dict[int, float] = {
            x: 3.0 for x in range(26, 57)
        }

        # Stars: (x, y, phase, char)
        self.stars: list[tuple[int, int, float, str]] = [
            (2, 0, 0.0, "·"),
            (10, 1, 1.2, "*"),
            (16, 0, 2.4, "·"),
            (21, 2, 0.7, "+"),
            (28, 1, 1.9, "·"),
            (35, 0, 3.1, "*"),
            (42, 1, 0.4, "·"),
            (51, 0, 2.0, "+"),
            (57, 2, 1.5, "·"),
        ]

        # Snowflakes
        self.flakes: list[Snowflake] = []
        for _ in range(38):
            self.flakes.append(self._spawn_flake(random_y=True))

        # Zzz particles
        self.zzzs: list[ZzzParticle] = []

    def _spawn_flake(self, random_y: bool = False) -> Snowflake:
        x = self.rng.uniform(0, WIDTH - 1)
        y = self.rng.uniform(0, 14) if random_y else self.rng.uniform(-1.0, 0.5)
        vy = self.rng.uniform(0.18, 0.36)
        vx = self.rng.uniform(-0.08, 0.04)
        ch = self.rng.choices(["*", "·", "+"], weights=[3, 5, 2])[0]
        phase = self.rng.uniform(0, math.tau)
        return Snowflake(x=x, y=y, vy=vy, vx=vx, char=ch, phase=phase)

    def step(self) -> None:
        self.frame += 1

        # Update snowflakes
        for i, f in enumerate(self.flakes):
            sway = 0.06 * math.sin(self.frame * 0.12 + f.phase)
            f.x = (f.x + f.vx + sway) % WIDTH
            f.y += f.vy

            ix = int(f.x) % WIDTH
            iy = int(f.y)

            # Check landing on den roof
            ry = roof_y_at(ix)
            if ry is not None and iy >= ry:
                if self.roof_snow[ix] < 8.0:
                    self.roof_snow[ix] = min(8.0, self.roof_snow[ix] + 0.5)
                self.flakes[i] = self._spawn_flake(random_y=False)
                continue

            # Check landing on outside ground snow (x=0..25)
            if ix < 26:
                ground_top_y = 16.0 - (self.ground_snow[ix] / 8.0)
                if f.y >= ground_top_y:
                    # Pile higher near the den entrance (x=19..25)
                    gain = 0.85 if ix >= 19 else 0.55
                    if self.ground_snow[ix] < 34.0:
                        self.ground_snow[ix] = min(34.0, self.ground_snow[ix] + gain)
                        # Smooth snow into neighbors so drifts look natural
                        if ix > 0 and self.ground_snow[ix] - self.ground_snow[ix - 1] > 3.0:
                            self.ground_snow[ix - 1] += 0.35
                        if ix < 25 and self.ground_snow[ix] - self.ground_snow[ix + 1] > 3.0:
                            self.ground_snow[ix + 1] += 0.35
                    self.flakes[i] = self._spawn_flake(random_y=False)
                    continue
            elif iy >= 16:
                self.flakes[i] = self._spawn_flake(random_y=False)
                continue

        # Gentle snow settling if it gets very deep (keeps endless loop pretty)
        if self.frame % 40 == 0:
            avg = sum(self.ground_snow) / len(self.ground_snow)
            if avg > 28.0:
                for x in range(len(self.ground_snow)):
                    self.ground_snow[x] = max(8.0, self.ground_snow[x] - 0.35)

        # Spawn Zzzs from the sleeping bears
        if self.frame % 9 == 2:
            origin_x, origin_y = self.rng.choice([(30, 10), (39, 12), (46, 9)])
            ch = self.rng.choice(["z", "z", "Z"])
            self.zzzs.append(
                ZzzParticle(x=float(origin_x), y=float(origin_y), age=0, max_age=24, char=ch)
            )

        alive_zzzs: list[ZzzParticle] = []
        for z in self.zzzs:
            z.age += 1
            z.y -= 0.16
            z.x += 0.14 * math.sin(z.age * 0.45)
            if z.age < z.max_age and z.y >= 7.0:
                alive_zzzs.append(z)
        self.zzzs = alive_zzzs

    def _draw_background(self, canvas: Canvas) -> None:
        sky_style = fg_bg(250, C_SKY_BG)
        den_style = fg_bg(223, C_DEN_BG)
        for y in range(HEIGHT):
            for x in range(WIDTH):
                if is_inside_den(x, y):
                    canvas.set(x, y, " ", den_style)
                else:
                    canvas.set(x, y, " ", sky_style)

        # Moon
        canvas.set(5, 1, "☾", fg_bg(228, C_SKY_BG))

        # Twinkling stars
        for sx, sy, phase, ch in self.stars:
            if not is_inside_den(sx, sy):
                twinkle = math.sin(self.frame * 0.15 + phase)
                style = fg_bg(229, C_SKY_BG) if twinkle > 0 else fg_bg(60, C_SKY_BG)
                canvas.set(sx, sy, ch, style)

    def _draw_trees(self, canvas: Canvas) -> None:
        # Left tall pine tree (base at y=15, x=5)
        tree_1 = [
            (5, 9, "^", C_SNOW),
            (4, 10, "/", C_PINE_TOP), (5, 10, "*", C_SNOW), (6, 10, "\\", C_PINE_TOP),
            (3, 11, "/", C_PINE), (4, 11, " ", C_PINE), (5, 11, "^", C_PINE_TOP), (6, 11, " ", C_PINE), (7, 11, "\\", C_PINE),
            (2, 12, "/", C_SNOW), (3, 12, "_", C_PINE), (4, 12, "^", C_PINE), (5, 12, "*", C_SNOW), (6, 12, "^", C_PINE), (7, 12, "_", C_PINE), (8, 12, "\\", C_SNOW),
            (2, 13, "/", C_PINE), (3, 13, "_", C_PINE), (4, 13, "_", C_PINE), (5, 13, "|", C_TRUNK), (6, 13, "_", C_PINE), (7, 13, "_", C_PINE), (8, 13, "\\", C_PINE),
            (5, 14, "|", C_TRUNK),
            (5, 15, "|", C_TRUNK),
        ]
        for tx, ty, ch, st in tree_1:
            canvas.set(tx, ty, ch, fg_bg(int(st.split(";")[2][:-1]), C_SKY_BG))

        # Mid-left smaller pine tree (base at y=15, x=14)
        tree_2 = [
            (14, 11, "^", C_SNOW),
            (13, 12, "/", C_PINE_TOP), (14, 12, "*", C_SNOW), (15, 12, "\\", C_PINE_TOP),
            (12, 13, "/", C_PINE), (13, 13, "_", C_PINE), (14, 13, "|", C_TRUNK), (15, 13, "_", C_PINE), (16, 13, "\\", C_PINE),
            (14, 14, "|", C_TRUNK),
            (14, 15, "|", C_TRUNK),
        ]
        for tx, ty, ch, st in tree_2:
            canvas.set(tx, ty, ch, fg_bg(int(st.split(";")[2][:-1]), C_SKY_BG))

        # Small pine tree atop the den hill (x=47, base y=4)
        tree_3 = [
            (47, 1, "^", C_SNOW),
            (46, 2, "/", C_PINE_TOP), (47, 2, "*", C_SNOW), (48, 2, "\\", C_PINE_TOP),
            (45, 3, "/", C_PINE), (46, 3, "_", C_PINE), (47, 3, "|", C_TRUNK), (48, 3, "_", C_PINE), (49, 3, "\\", C_PINE),
            (47, 4, "|", C_TRUNK),
        ]
        for tx, ty, ch, st in tree_3:
            canvas.set(tx, ty, ch, fg_bg(int(st.split(";")[2][:-1]), C_SKY_BG))

    def _draw_den_structure(self, canvas: Canvas) -> None:
        earth_out = fg_bg(94, C_SKY_BG)
        earth_in = fg_bg(58, C_DEN_BG)
        earth_solid = fg_bg(94, 52)
        bed_style = fg_bg(136, C_DEN_BG)

        # Top arch / roof of the hill
        canvas.draw_text(27, 5, "╭" + "─" * 27 + "╮", earth_out)
        canvas.set(26, 6, "╭", earth_out)
        canvas.set(27, 6, "▓", earth_solid)
        canvas.draw_text(28, 6, "▀" * 27, earth_in)
        canvas.set(55, 6, "▓", earth_solid)
        canvas.set(56, 6, "╮", earth_out)

        # Left entrance lintel (y=7..9) & side wall (x=56..57)
        canvas.set(25, 7, "╭", earth_out)
        canvas.set(26, 7, "▓", earth_solid)
        canvas.set(56, 7, "▓", earth_solid)
        canvas.set(57, 7, "╮", earth_out)

        for y in (8, 9):
            canvas.set(24, y, "▓", earth_out)
            canvas.set(25, y, "▒", earth_solid)
            canvas.set(57, y, "▓", earth_solid)
            canvas.set(58, y, "▒", earth_out)

        # Den doorway opening on left (y=10..15, x=24..25 open to snowy outside)
        # Right cave wall (y=10..15)
        for y in range(10, 16):
            canvas.set(57, y, "▓", earth_solid)
            canvas.set(58, y, "▒", earth_out)

        # Cozy leaf/moss bedding inside the den floor (y=15)
        bed_pattern = "~,~\"~,~\"~,~\"~,~\"~,~\"~,~\"~,~\"~,~"
        canvas.draw_text(26, 15, bed_pattern[:31], bed_style)

        # Den floor / earth base (y=16..17)
        canvas.draw_text(24, 16, "▓" * 36, earth_solid)
        canvas.draw_text(24, 17, "▒" * 36, earth_solid)

        # Outside frozen earth under snow (y=16..17)
        ground_earth = fg_bg(58, C_SKY_BG)
        canvas.draw_text(0, 16, "▓" * 24, ground_earth)
        canvas.draw_text(0, 17, "▒" * 24, ground_earth)

    def _draw_bears(self, canvas: Canvas) -> None:
        papa_s = fg_bg(130, C_DEN_BG)
        mama_s = fg_bg(173, C_DEN_BG)
        cub_s = fg_bg(216, C_DEN_BG)
        face_s = fg_bg(16, C_DEN_BG)

        # Gentle breathing cycle (every ~16 frames)
        breathe = (self.frame // 16) % 2 == 0

        # Papa Bear (right side, x=44..55, y=10..14)
        canvas.draw_text(46, 10, "╭╮ ╭╮", papa_s)
        canvas.draw_text(45, 11, "(", papa_s)
        canvas.draw_text(46, 11, "-.-", face_s)
        back_top = " )╭───╮" if breathe else " )╭─^─╮"
        canvas.draw_text(49, 11, back_top, papa_s)
        canvas.draw_text(44, 12, "╭╯  ╰─╯   ╰╮", papa_s)
        canvas.draw_text(44, 13, "│  ~   ~   │", papa_s)
        canvas.draw_text(44, 14, "╰──────────╯", papa_s)

        # Mama Bear (left side, x=27..36, y=11..14)
        canvas.draw_text(28, 11, "╭╮╭╮", mama_s)
        canvas.draw_text(27, 12, "(", mama_s)
        canvas.draw_text(28, 12, "-.-", face_s)
        mama_back = ")╭──╮" if breathe else ")╭^─╮"
        canvas.draw_text(31, 12, mama_back, mama_s)
        canvas.draw_text(27, 13, "╭╯ ╰─╯  ╰╮", mama_s)
        canvas.draw_text(27, 14, "╰────────╯", mama_s)

        # Little Cub nestled snugly between Mama and Papa (x=37..42, y=13..15)
        canvas.draw_text(38, 13, "∩∩", cub_s)
        canvas.draw_text(37, 14, "(", cub_s)
        canvas.draw_text(38, 14, "-.-", face_s)
        cub_back = ")╮" if breathe else ")┐"
        canvas.draw_text(41, 14, cub_back, cub_s)
        canvas.draw_text(37, 15, "╰────╯", cub_s)

    def _draw_snow_piles(self, canvas: Canvas) -> None:
        snow_ground_style = fg_bg(255, C_SKY_BG)
        snow_solid_style = fg_bg(255, 255)
        snow_shade_style = fg_bg(195, C_SKY_BG)

        # Outside snow pile (x=0..25), growing upward from y=16
        for x in range(26):
            eighths = int(round(self.ground_snow[x]))
            full_rows = eighths // 8
            rem = eighths % 8

            for r in range(full_rows):
                y = 15 - r
                if y >= 0:
                    ch = "█" if r < full_rows - 1 else "█"
                    st = snow_shade_style if r == 0 and full_rows > 1 else snow_solid_style
                    canvas.set(x, y, ch, st)

            if rem > 0:
                y = 15 - full_rows
                if y >= 0:
                    canvas.set(x, y, SNOW_BLOCKS[rem], snow_ground_style)

        # Roof snow pile (x=26..56)
        for x in range(26, 57):
            ry = roof_y_at(x)
            if ry is None:
                continue
            eighths = int(round(self.roof_snow[x]))
            full_rows = eighths // 8
            rem = eighths % 8
            for r in range(full_rows):
                y = ry - r
                if y >= 0:
                    canvas.set(x, y, "█", snow_solid_style)
            if rem > 0:
                y = ry - full_rows
                if y >= 0:
                    canvas.set(x, y, SNOW_BLOCKS[rem], snow_ground_style)

    def _draw_flakes_and_zzzs(self, canvas: Canvas) -> None:
        # Falling snowflakes (only outside the den, in open air!)
        solid_or_wall = {"█", "▓", "▒", "╭", "╮", "─", "▀"}
        for f in self.flakes:
            ix = int(f.x) % WIDTH
            iy = int(f.y)
            if 0 <= iy < HEIGHT and not is_inside_den(ix, iy):
                if canvas.chars[iy][ix] not in solid_or_wall:
                    style = fg_bg(255, C_SKY_BG) if f.char == "*" else fg_bg(195, C_SKY_BG)
                    canvas.set(ix, iy, f.char, style)

        # Floating Zzzs inside the den
        for z in self.zzzs:
            ix = int(round(z.x))
            iy = int(round(z.y))
            if is_inside_den(ix, iy):
                ratio = z.age / z.max_age
                if ratio < 0.4:
                    st = fg_bg(229, C_DEN_BG)
                elif ratio < 0.75:
                    st = fg_bg(180, C_DEN_BG)
                else:
                    st = fg_bg(137, C_DEN_BG)
                canvas.set(ix, iy, z.char, st)

    def render_frame(self) -> str:
        canvas = Canvas(WIDTH, HEIGHT)
        self._draw_background(canvas)
        self._draw_trees(canvas)
        self._draw_den_structure(canvas)
        self._draw_bears(canvas)
        self._draw_snow_piles(canvas)
        self._draw_flakes_and_zzzs(canvas)
        return canvas.render()


def render_once(frames: int = 160) -> str:
    """Advance the scene to a cozy drifted state and return one 60x18 frame."""
    scene = BearDenScene(seed=42)
    for _ in range(frames):
        scene.step()
    return scene.render_frame()


def run_animation(fps: float = 10.0) -> int:
    """Run the live terminal animation until Ctrl+C."""
    scene = BearDenScene(seed=42)
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, handle_sigint)

    delay = 1.0 / fps
    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while not stop:
            frame_str = scene.render_frame()
            sys.stdout.write(HOME_CURSOR + frame_str)
            sys.stdout.flush()
            scene.step()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A bear family sleeping while snow piles up outside the den."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_once() + "\n")
        sys.stdout.flush()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
