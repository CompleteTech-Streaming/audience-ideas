#!/usr/bin/env python3
"""A toy train that circles a Christmas tree in a 60x18 terminal."""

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

# ANSI color codes (standard 16/256-color SGR sequences)
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_RED = "\x1b[31m"
FG_GREEN = "\x1b[32m"
FG_YELLOW = "\x1b[33m"
FG_BLUE = "\x1b[34m"
FG_MAGENTA = "\x1b[35m"
FG_CYAN = "\x1b[36m"
FG_WHITE = "\x1b[37m"

FG_BRIGHT_RED = "\x1b[91m"
FG_BRIGHT_GREEN = "\x1b[92m"
FG_BRIGHT_YELLOW = "\x1b[93m"
FG_BRIGHT_BLUE = "\x1b[94m"
FG_BRIGHT_MAGENTA = "\x1b[95m"
FG_BRIGHT_CYAN = "\x1b[96m"
FG_BRIGHT_WHITE = "\x1b[97m"
FG_GRAY = "\x1b[90m"
FG_BROWN = "\x1b[38;5;94m"
FG_DARK_GREEN = "\x1b[38;5;22m"
FG_ORANGE = "\x1b[38;5;208m"

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
CLEAR_HOME = "\x1b[H\x1b[2J"
CURSOR_HOME = "\x1b[H"

# Track ellipse geometry
TRACK_CX = 29.5
TRACK_CY = 12.8
TRACK_RX = 24.5
TRACK_RY = 3.1
TREE_CX = 29
TREE_BASE_Y = 12.5


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    sway_phase: float
    char: str


@dataclass
class SmokePuff:
    x: float
    y: float
    vx: float
    vy: float
    age: int
    max_age: int


class Canvas:
    """Fixed 60x18 character + ANSI-color cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_str(self, x: int, y: int, text: str, color: str = "", skip_space: bool = True) -> None:
        for i, ch in enumerate(text):
            if skip_space and ch == " ":
                continue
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


def build_track_lut(samples: int = 720) -> tuple[list[tuple[float, float, float, float]], float]:
    """Precompute arc-length-parameterized points (x, y, dx, dy) along the track ellipse."""
    raw: list[tuple[float, float, float]] = []
    total_len = 0.0
    prev_x = TRACK_CX + TRACK_RX
    prev_y = TRACK_CY
    for i in range(samples + 1):
        theta = (2.0 * math.pi * i) / samples
        x = TRACK_CX + TRACK_RX * math.cos(theta)
        y = TRACK_CY + TRACK_RY * math.sin(theta)
        if i > 0:
            # Weight vertical distance by 2.0 to match terminal cell aspect ratio
            ds = math.hypot(x - prev_x, (y - prev_y) * 2.0)
            total_len += ds
        raw.append((total_len, x, y))
        prev_x, prev_y = x, y

    lut: list[tuple[float, float, float, float]] = []
    idx = 0
    for i in range(samples):
        target_s = (total_len * i) / samples
        while idx < len(raw) - 2 and raw[idx + 1][0] < target_s:
            idx += 1
        s0, x0, y0 = raw[idx]
        s1, x1, y1 = raw[idx + 1]
        t = 0.0 if s1 == s0 else (target_s - s0) / (s1 - s0)
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        theta = math.atan2((y - TRACK_CY) / TRACK_RY, (x - TRACK_CX) / TRACK_RX)
        dx = -TRACK_RX * math.sin(theta)
        dy = TRACK_RY * math.cos(theta)
        mag = math.hypot(dx, dy) or 1.0
        lut.append((x, y, dx / mag, dy / mag))
    return lut, total_len


TRACK_LUT, TRACK_PERIMETER = build_track_lut()


def sample_track(fraction: float) -> tuple[float, float, float, float]:
    """Return (x, y, dx, dy) at normalized position fraction in [0, 1)."""
    f = fraction % 1.0
    pos = f * len(TRACK_LUT)
    i0 = int(pos) % len(TRACK_LUT)
    i1 = (i0 + 1) % len(TRACK_LUT)
    t = pos - int(pos)
    x0, y0, dx0, dy0 = TRACK_LUT[i0]
    x1, y1, dx1, dy1 = TRACK_LUT[i1]
    return (
        x0 + (x1 - x0) * t,
        y0 + (y1 - y0) * t,
        dx0 + (dx1 - dx0) * t,
        dy0 + (dy1 - dy0) * t,
    )


def draw_sky_and_ground(canvas: Canvas, frame: int) -> None:
    """Draw winter night sky, distant hills, stars, and snowy ground."""
    # Twinkling background stars in upper sky
    stars = [
        (3, 1, "."), (9, 0, "+"), (16, 2, "."), (22, 0, "·"),
        (37, 0, "·"), (44, 1, "+"), (52, 0, "."), (57, 2, "·"),
        (6, 4, "·"), (54, 4, "."),
    ]
    for sx, sy, ch in stars:
        twinkle = (frame // 4 + sx + sy) % 5
        color = FG_BRIGHT_WHITE if twinkle == 0 else (FG_GRAY if twinkle >= 3 else FG_WHITE)
        canvas.put(sx, sy, ch, color)

    # Crescent moon in upper left
    canvas.put_str(4, 1, "▄▀", FG_BRIGHT_YELLOW, skip_space=False)
    canvas.put_str(4, 2, "▀▄", FG_BRIGHT_YELLOW, skip_space=False)

    # Distant snow-covered hills
    for x in range(WIDTH):
        hill_y = 10 + int(round(math.sin(x * 0.11) * 0.9 + math.cos(x * 0.05) * 0.6))
        for y in range(hill_y, HEIGHT):
            if y == hill_y:
                canvas.put(x, y, "▁", FG_CYAN)
            elif y >= 15:
                canvas.put(x, y, "·" if (x + y) % 7 == 0 else " ", FG_WHITE)

    # Snowy foreground base
    for x in range(WIDTH):
        if x % 6 == 0:
            canvas.put(x, 16, ".", FG_WHITE)
        elif x % 9 == 0:
            canvas.put(x, 17, "·", FG_CYAN)
    canvas.put_str(1, 17, "❄", FG_BRIGHT_CYAN)
    canvas.put_str(58, 17, "❄", FG_BRIGHT_CYAN)


def draw_track(canvas: Canvas) -> None:
    """Draw the oval toy train track with steel rails and wooden ties."""
    steps = 140
    # Draw continuous rail first
    for i in range(steps):
        x, y, dx, _ = sample_track(i / steps)
        ix, iy = int(round(x)), int(round(y))
        if abs(dx) > 0.65:
            ch = "═"
        elif abs(dx) > 0.25:
            ch = "─"
        else:
            ch = "│"
        canvas.put(ix, iy, ch, FG_GRAY)

    # Draw wooden sleepers/ties at regular intervals
    for i in range(0, steps, 6):
        x, y, dx, _ = sample_track(i / steps)
        ix, iy = int(round(x)), int(round(y))
        if abs(dx) > 0.4:
            canvas.put(ix, iy, "╬", FG_BROWN)


def draw_presents(canvas: Canvas) -> None:
    """Draw colorful wrapped presents tucked around the base of the tree."""
    presents = [
        (22, 12, "[#]", FG_BRIGHT_RED, FG_BRIGHT_YELLOW),
        (25, 13, "[+]", FG_BRIGHT_BLUE, FG_BRIGHT_WHITE),
        (33, 13, "[*]", FG_BRIGHT_MAGENTA, FG_BRIGHT_YELLOW),
        (36, 12, "[=]", FG_BRIGHT_CYAN, FG_BRIGHT_RED),
    ]
    for px, py, box, box_col, ribbon_col in presents:
        canvas.put(px, py, box[0], box_col)
        canvas.put(px + 1, py, box[1], ribbon_col)
        canvas.put(px + 2, py, box[2], box_col)


def draw_tree(canvas: Canvas, frame: int) -> None:
    """Draw the Christmas tree with twinkling ornaments, garland, and star."""
    # Trunk
    canvas.put_str(TREE_CX - 1, 12, "│█│", FG_BROWN, skip_space=False)
    canvas.put_str(TREE_CX - 1, 13, "└▀┘", FG_BROWN, skip_space=False)

    # Tree tiers: (y, half_width)
    tiers = [
        (2, 1),
        (3, 2),
        (4, 3),
        (5, 4),
        (6, 5),
        (7, 6),
        (8, 8),
        (9, 9),
        (10, 10),
        (11, 11),
    ]

    ornament_colors = [
        FG_BRIGHT_RED,
        FG_BRIGHT_YELLOW,
        FG_BRIGHT_CYAN,
        FG_BRIGHT_MAGENTA,
        FG_BRIGHT_WHITE,
    ]

    for row_idx, (y, hw) in enumerate(tiers):
        left = TREE_CX - hw
        right = TREE_CX + hw
        for x in range(left, right + 1):
            if x == left:
                ch, col = "╱", FG_GREEN
            elif x == right:
                ch, col = "╲", FG_GREEN
            else:
                # Deterministic ornament & garland pattern
                seed = (x * 7 + y * 13) % 19
                if seed in (2, 11):
                    # Twinkling ornament
                    phase = (frame // 3 + x + y) % len(ornament_colors)
                    ch = "●" if (frame // 4 + x) % 2 == 0 else "o"
                    col = BOLD + ornament_colors[phase]
                elif (x + y) % 5 == 0 and y >= 4:
                    # Tinsel garland
                    ch = "~"
                    col = FG_BRIGHT_YELLOW if (frame // 5 + row_idx) % 2 == 0 else FG_YELLOW
                else:
                    ch = "^" if (x + y) % 3 == 0 else "*"
                    col = FG_GREEN if (x + y) % 2 == 0 else FG_DARK_GREEN
            canvas.put(x, y, ch, col)

    # Star topper
    star_bright = (frame // 3) % 2 == 0
    star_col = (BOLD + FG_BRIGHT_YELLOW) if star_bright else FG_YELLOW
    canvas.put(TREE_CX, 1, "✦", star_col)
    if star_bright:
        canvas.put(TREE_CX - 1, 1, "·", FG_BRIGHT_YELLOW)
        canvas.put(TREE_CX + 1, 1, "·", FG_BRIGHT_YELLOW)
        canvas.put(TREE_CX, 0, "·", FG_BRIGHT_YELLOW)


def draw_car(canvas: Canvas, car_type: str, x: float, y: float, dx: float, frame: int) -> tuple[float, float] | None:
    """Draw one train car at (x, y) oriented by dx. Returns smokestack tip for loco."""
    ix = int(round(x))
    iy = int(round(y))
    facing_right = dx >= 0.0
    side_view = abs(dx) > 0.30
    wheel_ch = "o" if (frame % 2 == 0) else "●"

    if car_type == "loco":
        if side_view:
            if facing_right:
                # Top: cab + boiler + smokestack
                canvas.put_str(ix - 3, iy - 1, "▄█_▄", FG_BRIGHT_RED, skip_space=True)
                canvas.put(ix + 1, iy - 1, "▀", FG_GRAY)
                # Bottom: chassis + cowcatcher + wheels
                canvas.put_str(ix - 3, iy, "████", FG_RED, skip_space=False)
                canvas.put(ix + 1, iy, "►", FG_BRIGHT_YELLOW)
                canvas.put(ix - 2, iy, wheel_ch, FG_BRIGHT_YELLOW)
                canvas.put(ix, iy, wheel_ch, FG_BRIGHT_YELLOW)
                # Headlight beam
                canvas.put(ix + 2, iy, "·", FG_BRIGHT_YELLOW)
                return (x + 1.0, y - 1.5)
            else:
                canvas.put_str(ix - 1, iy - 1, "▄_█▄", FG_BRIGHT_RED, skip_space=True)
                canvas.put(ix - 2, iy - 1, "▀", FG_GRAY)
                canvas.put_str(ix - 2, iy, "████", FG_RED, skip_space=False)
                canvas.put(ix - 3, iy, "◄", FG_BRIGHT_YELLOW)
                canvas.put(ix - 1, iy, wheel_ch, FG_BRIGHT_YELLOW)
                canvas.put(ix + 1, iy, wheel_ch, FG_BRIGHT_YELLOW)
                canvas.put(ix - 4, iy, "·", FG_BRIGHT_YELLOW)
                return (x - 2.0, y - 1.5)
        else:
            # Rounding the curve (end-on view)
            canvas.put_str(ix - 1, iy - 1, "▄█▄", FG_BRIGHT_RED, skip_space=False)
            canvas.put_str(ix - 1, iy, "[*]", FG_BRIGHT_YELLOW, skip_space=False)
            return (x, y - 1.5)

    elif car_type == "tender":
        if side_view:
            canvas.put_str(ix - 2, iy - 1, "▄██▄", FG_GRAY, skip_space=False)
            canvas.put_str(ix - 2, iy, "████", FG_RED, skip_space=False)
            canvas.put(ix - 1, iy, wheel_ch, FG_YELLOW)
            canvas.put(ix + 1, iy, wheel_ch, FG_YELLOW)
        else:
            canvas.put_str(ix - 1, iy - 1, "▄▄▄", FG_GRAY, skip_space=False)
            canvas.put_str(ix - 1, iy, "███", FG_RED, skip_space=False)

    elif car_type == "coach":
        if side_view:
            canvas.put_str(ix - 2, iy - 1, "╭──╮", FG_BRIGHT_GREEN, skip_space=False)
            canvas.put(ix - 2, iy, "│", FG_GREEN)
            canvas.put(ix - 1, iy, "▫", FG_BRIGHT_YELLOW)
            canvas.put(ix, iy, "▫", FG_BRIGHT_YELLOW)
            canvas.put(ix + 1, iy, "│", FG_GREEN)
        else:
            canvas.put_str(ix - 1, iy - 1, "╭─╮", FG_BRIGHT_GREEN, skip_space=False)
            canvas.put_str(ix - 1, iy, "│▫│", FG_BRIGHT_YELLOW, skip_space=False)

    elif car_type == "gifts":
        if side_view:
            canvas.put(ix - 2, iy - 1, "▄", FG_BRIGHT_MAGENTA)
            canvas.put(ix - 1, iy - 1, "▄", FG_BRIGHT_CYAN)
            canvas.put(ix, iy - 1, "▄", FG_BRIGHT_YELLOW)
            canvas.put(ix + 1, iy - 1, "▄", FG_BRIGHT_RED)
            canvas.put_str(ix - 2, iy, "╰──╯", FG_ORANGE, skip_space=False)
        else:
            canvas.put_str(ix - 1, iy - 1, "▄▄▄", FG_BRIGHT_CYAN, skip_space=False)
            canvas.put_str(ix - 1, iy, "╰─╯", FG_ORANGE, skip_space=False)

    elif car_type == "caboose":
        if side_view:
            canvas.put_str(ix - 1, iy - 1, "▄█▄", FG_BRIGHT_RED, skip_space=False)
            canvas.put_str(ix - 2, iy, "████", FG_RED, skip_space=False)
            canvas.put(ix - 1, iy, wheel_ch, FG_BRIGHT_YELLOW)
            canvas.put(ix + 1, iy, wheel_ch, FG_BRIGHT_YELLOW)
        else:
            canvas.put_str(ix - 1, iy - 1, "▄█▄", FG_BRIGHT_RED, skip_space=False)
            canvas.put_str(ix - 1, iy, "███", FG_RED, skip_space=False)

    return None


def update_snow(snowflakes: list[Snowflake], frame: int, rng: random.Random) -> None:
    for flake in snowflakes:
        flake.y += flake.speed
        flake.x += math.sin(frame * 0.15 + flake.sway_phase) * 0.18
        if flake.y >= HEIGHT - 1:
            flake.y = 0.0
            flake.x = rng.uniform(0, WIDTH - 1)
        flake.x %= WIDTH


def draw_snow(canvas: Canvas, snowflakes: list[Snowflake]) -> None:
    for flake in snowflakes:
        ix = int(round(flake.x)) % WIDTH
        iy = int(round(flake.y))
        if 0 <= iy < HEIGHT - 1 and canvas.chars[iy][ix] == " ":
            canvas.put(ix, iy, flake.char, FG_BRIGHT_WHITE if flake.char == "*" else FG_WHITE)


def update_smoke(puffs: list[SmokePuff], stack_pos: tuple[float, float] | None, frame: int) -> None:
    if stack_pos is not None and frame % 2 == 0:
        sx, sy = stack_pos
        puffs.append(SmokePuff(x=sx, y=sy, vx=0.06, vy=-0.26, age=0, max_age=11))

    alive: list[SmokePuff] = []
    for p in puffs:
        p.x += p.vx
        p.y += p.vy
        p.age += 1
        if p.age < p.max_age:
            alive.append(p)
    puffs[:] = alive


def draw_smoke(canvas: Canvas, puffs: list[SmokePuff]) -> None:
    for p in puffs:
        ix, iy = int(round(p.x)), int(round(p.y))
        ratio = p.age / p.max_age
        if ratio < 0.25:
            ch, col = "o", FG_BRIGHT_WHITE
        elif ratio < 0.55:
            ch, col = "O", FG_WHITE
        elif ratio < 0.80:
            ch, col = "°", FG_GRAY
        else:
            ch, col = ".", FG_GRAY
        canvas.put(ix, iy, ch, col)


def render_frame(
    frame: int,
    train_pos: float,
    snowflakes: list[Snowflake],
    puffs: list[SmokePuff],
    update_particles: bool = True,
) -> str:
    """Build and render a single 60x18 frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_ground(canvas, frame)
    draw_track(canvas)

    # Compute car positions along the track (loco leads, cars trail behind)
    car_types = ["loco", "tender", "coach", "gifts", "caboose"]
    car_spacing = 0.062
    cars: list[tuple[str, float, float, float]] = []
    for idx, ctype in enumerate(car_types):
        pos = (train_pos - idx * car_spacing) % 1.0
        cx, cy, dx, _ = sample_track(pos)
        cars.append((ctype, cx, cy, dx))

    # Split cars into behind-tree and in-front-of-tree for 3D occlusion
    back_cars = [c for c in cars if c[2] < TREE_BASE_Y]
    front_cars = [c for c in cars if c[2] >= TREE_BASE_Y]

    # Sort back-to-front by y so overlapping cars layer cleanly
    back_cars.sort(key=lambda c: c[2])
    front_cars.sort(key=lambda c: c[2])

    stack_pos: tuple[float, float] | None = None

    for ctype, cx, cy, dx in back_cars:
        res = draw_car(canvas, ctype, cx, cy, dx, frame)
        if res is not None:
            stack_pos = res

    draw_presents(canvas)
    draw_tree(canvas, frame)

    for ctype, cx, cy, dx in front_cars:
        res = draw_car(canvas, ctype, cx, cy, dx, frame)
        if res is not None:
            stack_pos = res

    if update_particles:
        update_smoke(puffs, stack_pos, frame)

    draw_smoke(canvas, puffs)
    draw_snow(canvas, snowflakes)

    return canvas.render()


def init_snow(count: int = 24, seed: int = 2026) -> tuple[list[Snowflake], random.Random]:
    rng = random.Random(seed)
    flakes = [
        Snowflake(
            x=rng.uniform(0, WIDTH - 1),
            y=rng.uniform(0, HEIGHT - 2),
            speed=rng.uniform(0.18, 0.42),
            sway_phase=rng.uniform(0, math.tau),
            char=rng.choice(["*", "·", "."]),
        )
        for _ in range(count)
    ]
    return flakes, rng


def run_once() -> None:
    """Print a single finished frame in colour and exit."""
    snowflakes, rng = init_snow(count=22, seed=42)
    puffs: list[SmokePuff] = []
    train_pos = 0.19
    speed = 0.0085
    output = ""
    # Run 20 warm-up frames so smoke puffs trail naturally from the locomotive
    for frame in range(20):
        update_snow(snowflakes, frame, rng)
        output = render_frame(
            frame=frame,
            train_pos=train_pos,
            snowflakes=snowflakes,
            puffs=puffs,
            update_particles=True,
        )
        train_pos = (train_pos + speed) % 1.0
    sys.stdout.write(output + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 12.0) -> None:
    """Run the endless toy train animation until Ctrl+C."""
    snowflakes, rng = init_snow()
    puffs: list[SmokePuff] = []
    frame = 0
    train_pos = 0.22
    speed = 0.0085  # revolutions per frame
    dt = 1.0 / fps

    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, handle_sigint)

    try:
        sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        while not stop:
            t0 = time.monotonic()
            update_snow(snowflakes, frame, rng)
            rendered = render_frame(frame, train_pos, snowflakes, puffs, update_particles=True)
            sys.stdout.write(CURSOR_HOME + rendered)
            sys.stdout.flush()

            frame += 1
            train_pos = (train_pos + speed) % 1.0

            elapsed = time.monotonic() - t0
            sleep_time = dt - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="A toy train that circles a Christmas tree.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
