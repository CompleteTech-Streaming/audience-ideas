"""A Christmas tree farm where the trees grow and light up."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import random
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes (standard 16/256-safe SGR sequences)
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_NIGHT = "\x1b[38;5;24m"
FG_STAR = "\x1b[38;5;229m"
FG_MOON = "\x1b[38;5;222m"
FG_SNOW = "\x1b[38;5;255m"
FG_SNOW_DIM = "\x1b[38;5;250m"
FG_HILL = "\x1b[38;5;252m"
FG_FENCE = "\x1b[38;5;137m"
FG_CABIN = "\x1b[38;5;130m"
FG_CABIN_ROOF = "\x1b[38;5;254m"
FG_WINDOW = "\x1b[38;5;220m"
FG_TRUNK = "\x1b[38;5;94m"
FG_SEEDLING = "\x1b[38;5;71m"
FG_PINE_DARK = "\x1b[38;5;28m"
FG_PINE_MID = "\x1b[38;5;34m"
FG_PINE_BRIGHT = "\x1b[38;5;40m"
FG_TOPPER = "\x1b[1;38;5;220m"
FG_STATUS = "\x1b[38;5;159m"
FG_STATUS_ACCENT = "\x1b[1;38;5;220m"

LIGHT_COLORS = (
    "\x1b[1;38;5;196m",  # bright red
    "\x1b[1;38;5;220m",  # warm gold
    "\x1b[1;38;5;51m",   # cyan
    "\x1b[1;38;5;201m",  # magenta
    "\x1b[1;38;5;226m",  # yellow
    "\x1b[1;38;5;255m",  # bright white
)

LIGHT_CHARS = ("*", "o", "+", "•")


@dataclass
class Cell:
    """A single terminal character cell with an ANSI color prefix."""

    ch: str = " "
    color: str = ""


@dataclass
class Tree:
    """A Christmas tree on the farm with growth and lighting state."""

    x: int
    base_y: int
    max_stages: int
    stage: float
    grow_rate: float
    lit_ticks: int = 0
    max_lit_ticks: int = 90
    seed: int = 0
    light_offsets: list[tuple[int, int, int]] = field(default_factory=list)

    @property
    def is_mature(self) -> bool:
        return int(self.stage) >= self.max_stages

    @property
    def is_lit(self) -> bool:
        return self.is_mature and self.lit_ticks >= 3

    def step(self, rng: random.Random) -> None:
        """Advance growth or twinkling, resetting after a full glow cycle."""
        if not self.is_mature:
            self.stage = min(float(self.max_stages), self.stage + self.grow_rate)
            if self.is_mature:
                self.lit_ticks = 0
            return

        self.lit_ticks += 1
        if self.lit_ticks >= self.max_lit_ticks:
            # Replant a fresh seedling in this plot
            self.stage = 0.0
            self.lit_ticks = 0
            self.seed = rng.randint(0, 9999)
            self.light_offsets = _build_light_offsets(self.max_stages, self.seed)


@dataclass
class Snowflake:
    """A drifting snowflake in the night sky."""

    x: float
    y: float
    speed_y: float
    drift_x: float
    glyph: str


def _build_light_offsets(max_stages: int, seed: int) -> list[tuple[int, int, int]]:
    """Precompute decorative light positions (dx, dy_from_base, color_idx) for a tree."""
    rng = random.Random(seed)
    offsets: list[tuple[int, int, int]] = []
    # Mature tree foliage occupies rows from (base_y - max_stages) up to (base_y - 1)
    # Row dy=1 is just above trunk; dy=max_stages is the top foliage tip.
    for tier in range(1, max_stages):
        half_w = max_stages - tier
        if half_w < 1:
            continue
        # Place 1 or 2 lights per tier inside the foliage triangle
        step = 2 if half_w >= 3 else 3
        for dx in range(-half_w + 1, half_w, step):
            if rng.random() < 0.72:
                offsets.append((dx, tier + 1, rng.randrange(len(LIGHT_COLORS))))
    return offsets


class Canvas:
    """Fixed 60x18 character buffer with ANSI color support."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(width)] for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Draw a single character if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.grid[y][x] = Cell(ch[0], color)

    def text(self, x: int, y: int, s: str, color: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render(self) -> str:
        """Render the buffer into ANSI-colored lines (at most 60x18)."""
        lines: list[str] = []
        for row in self.grid:
            parts: list[str] = []
            last_color = ""
            for cell in row:
                if cell.color != last_color:
                    if last_color:
                        parts.append(RESET)
                    if cell.color:
                        parts.append(cell.color)
                    last_color = cell.color
                parts.append(cell.ch)
            if last_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


class TreeFarm:
    """Simulation state for the Christmas tree farm."""

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.tick = 0
        self.stars = self._init_stars()
        self.snowflakes = self._init_snow()
        self.trees = self._init_trees()

    def _init_stars(self) -> list[tuple[int, int, str, int]]:
        stars: list[tuple[int, int, str, int]] = []
        glyphs = ("·", "*", "+", "✦")
        for _ in range(18):
            x = self.rng.randint(1, WIDTH - 9)
            y = self.rng.randint(0, 4)
            glyph = self.rng.choice(glyphs)
            phase = self.rng.randint(0, 15)
            stars.append((x, y, glyph, phase))
        return stars

    def _init_snow(self) -> list[Snowflake]:
        flakes: list[Snowflake] = []
        for _ in range(22):
            flakes.append(
                Snowflake(
                    x=self.rng.uniform(0, WIDTH - 1),
                    y=self.rng.uniform(0, HEIGHT - 2),
                    speed_y=self.rng.uniform(0.18, 0.42),
                    drift_x=self.rng.uniform(-0.18, 0.18),
                    glyph=self.rng.choice((".", "*", "·")),
                )
            )
        return flakes

    def _init_trees(self) -> list[Tree]:
        # Staggered plots: 3 trees in back row, 4 taller trees in front row.
        # Horizontal lanes are spaced so no two trees overlap.
        specs = [
            # (x, base_y, max_stages, initial_stage, grow_rate)
            (14, 11, 3, 3.0, 0.11),   # back left: mature & lit
            (30, 11, 3, 1.5, 0.10),   # back center: growing sapling
            (46, 11, 3, 3.0, 0.12),   # back right: mature & lit
            (6, 15, 4, 0.4, 0.10),    # front far-left: fresh seedling
            (22, 15, 5, 5.0, 0.11),   # front center-left: tall mature & lit
            (38, 15, 5, 3.2, 0.10),   # front center-right: growing tall
            (54, 15, 4, 4.0, 0.12),   # front far-right: mature & lit
        ]
        trees: list[Tree] = []
        for idx, (x, base_y, max_stages, stage, rate) in enumerate(specs):
            seed = 100 + idx * 37
            tree = Tree(
                x=x,
                base_y=base_y,
                max_stages=max_stages,
                stage=stage,
                grow_rate=rate,
                lit_ticks=25 + idx * 11 if int(stage) >= max_stages else 0,
                max_lit_ticks=95 + idx * 7,
                seed=seed,
                light_offsets=_build_light_offsets(max_stages, seed),
            )
            trees.append(tree)
        return trees

    def step(self) -> None:
        """Advance one animation frame."""
        self.tick += 1
        for flake in self.snowflakes:
            flake.y += flake.speed_y
            flake.x = (flake.x + flake.drift_x) % WIDTH
            if flake.y >= HEIGHT - 1:
                flake.y = 0.0
                flake.x = self.rng.uniform(0, WIDTH - 1)
        for tree in self.trees:
            tree.step(self.rng)

    def draw(self) -> Canvas:
        """Draw the entire farm scene into a fresh 60x18 Canvas."""
        canvas = Canvas(WIDTH, HEIGHT)
        self._draw_sky(canvas)
        self._draw_hills_and_fence(canvas)
        self._draw_cabin(canvas)
        self._draw_snow_ground(canvas)

        # Draw back-row trees first, then front-row trees for proper depth
        for tree in sorted(self.trees, key=lambda t: t.base_y):
            self._draw_tree(canvas, tree)

        self._draw_snowflakes(canvas)
        self._draw_status_bar(canvas)
        return canvas

    def _draw_sky(self, canvas: Canvas) -> None:
        for x, y, glyph, phase in self.stars:
            if (self.tick + phase) % 12 < 9:
                color = FG_STAR if (self.tick + phase) % 6 < 4 else FG_NIGHT
                canvas.put(x, y, glyph, color)

        # Crescent moon in upper right sky
        canvas.text(53, 1, ".-.", FG_MOON)
        canvas.text(52, 2, "( (", FG_MOON)
        canvas.text(53, 3, "`-'", FG_MOON)

    def _draw_hills_and_fence(self, canvas: Canvas) -> None:
        # Gentle snowy horizon across row 5
        horizon = "       .---.         .-----.          .----.       .---.    "
        canvas.text(0, 5, horizon[:WIDTH], FG_HILL)
        # Wooden farm fence along row 6 (behind the trees)
        fence = "─┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──┼──"
        canvas.text(7, 6, fence[: WIDTH - 7], FG_FENCE)

    def _draw_cabin(self, canvas: Canvas) -> None:
        # Cozy little farm shed on the left (rows 4..8, cols 0..5)
        canvas.text(2, 4, "/\\", FG_CABIN_ROOF)
        canvas.text(1, 5, "/  \\", FG_CABIN_ROOF)
        canvas.text(0, 6, "/____\\", FG_CABIN_ROOF)
        canvas.text(0, 7, "| ▓  |", FG_CABIN)
        canvas.put(2, 7, "▓", FG_WINDOW)
        canvas.text(0, 8, "|_[]_|", FG_CABIN)

    def _draw_snow_ground(self, canvas: Canvas) -> None:
        for y in range(9, HEIGHT - 1):
            for x in range(WIDTH):
                if (x * 7 + y * 13) % 19 == 0:
                    canvas.put(x, y, ".", FG_SNOW_DIM)
                elif (x * 11 + y * 5) % 31 == 0:
                    canvas.put(x, y, "~", FG_HILL)

    def _draw_tree(self, canvas: Canvas, tree: Tree) -> None:
        stage_int = int(tree.stage)

        # Stage 0: freshly planted seedling
        if stage_int == 0:
            canvas.put(tree.x, tree.base_y, "|", FG_TRUNK)
            canvas.text(tree.x - 1, tree.base_y - 1, "\\|/", FG_SEEDLING)
            return

        # Trunk
        canvas.put(tree.x, tree.base_y, "|", FG_TRUNK)

        # Foliage tiers grow from bottom (base_y - 1) upward
        height = stage_int
        for tier in range(height):
            y = tree.base_y - 1 - tier
            half_w = height - tier
            if tier == height - 1:
                # Top tip of current growth
                canvas.text(tree.x - 1, y, "/^\\", FG_PINE_BRIGHT)
            else:
                color = FG_PINE_DARK if tier == 0 else FG_PINE_MID
                canvas.put(tree.x - half_w, y, "/", color)
                canvas.put(tree.x + half_w, y, "\\", color)
                for dx in range(-half_w + 1, half_w):
                    fill = "^" if (dx + tier) % 2 == 0 else "*"
                    fill_color = FG_PINE_MID if fill == "^" else FG_PINE_DARK
                    canvas.put(tree.x + dx, y, fill, fill_color)

        # Mature tree lights up with a golden topper and twinkling lights
        if tree.is_lit:
            topper_y = tree.base_y - 1 - height
            topper_ch = "★" if (self.tick + tree.seed) % 8 < 6 else "✦"
            canvas.put(tree.x, topper_y, topper_ch, FG_TOPPER)

            for idx, (dx, dy, color_idx) in enumerate(tree.light_offsets):
                # Stagger twinkle timing across lights
                phase = (self.tick + idx * 3 + tree.seed) % 10
                if phase < 7:
                    ch = LIGHT_CHARS[(idx + self.tick // 4) % len(LIGHT_CHARS)]
                    color = LIGHT_COLORS[(color_idx + self.tick // 12) % len(LIGHT_COLORS)]
                    canvas.put(tree.x + dx, tree.base_y - dy, ch, color)

    def _draw_snowflakes(self, canvas: Canvas) -> None:
        for flake in self.snowflakes:
            ix = int(flake.x)
            iy = int(flake.y)
            if 0 <= ix < WIDTH and 0 <= iy < HEIGHT - 1:
                # Only draw snow on empty sky/ground cells so trees stay crisp
                if canvas.grid[iy][ix].ch == " ":
                    canvas.put(ix, iy, flake.glyph, FG_SNOW)

    def _draw_status_bar(self, canvas: Canvas) -> None:
        lit_count = sum(1 for t in self.trees if t.is_lit)
        growing_count = sum(1 for t in self.trees if not t.is_mature)
        bar = (
            f" Evergreen Farm  |  Lit: {lit_count}/{len(self.trees)}"
            f"  Growing: {growing_count}  |  Ctrl+C quit "
        )
        padded = bar.ljust(WIDTH)[:WIDTH]
        canvas.text(0, HEIGHT - 1, padded, FG_STATUS)
        canvas.text(1, HEIGHT - 1, "Evergreen Farm", FG_STATUS_ACCENT)


def build_once_frame(seed: int = 42) -> str:
    """Render a single finished frame showing growing and lit trees."""
    farm = TreeFarm(seed=seed)
    # Advance a few ticks so stars, snow, and twinkling lights look lively
    for _ in range(5):
        farm.step()
    return farm.draw().render()


def run_animation(fps: float = 10.0, seed: int = 42) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    farm = TreeFarm(seed=seed)
    delay = 1.0 / fps
    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _stop)

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while running:
            frame = farm.draw().render()
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            farm.step()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        sys.stdout.write("\x1b[?25h\x1b[0m\n")
        sys.stdout.flush()
        signal.signal(signal.SIGINT, prev_handler)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="A Christmas tree farm where the trees grow and light up."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sys.stdout.write(build_once_frame() + "\n")
        sys.stdout.flush()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
