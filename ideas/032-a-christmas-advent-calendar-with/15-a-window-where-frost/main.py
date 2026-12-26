"""Advent Window #15: A window where frost patterns grow."""

from __future__ import annotations

import argparse
import heapq
import random
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

PANE_W = 26
PANE_H = 6

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

# Colors
C_FRAME = "\x1b[38;5;94m"       # Warm wood brown
C_FRAME_HI = "\x1b[38;5;137m"   # Lighter wood highlight
C_SILL = "\x1b[38;5;130m"       # Sill wood
C_NIGHT = "\x1b[38;5;17m"       # Deep night sky
C_STAR = "\x1b[38;5;229m"       # Warm starlight
C_MOON = "\x1b[38;5;230m"       # Pale moon
C_PINE = "\x1b[38;5;22m"        # Dark evergreen
C_SNOW_HILL = "\x1b[38;5;189m"  # Moonlit snow
C_SNOWFLAKE = "\x1b[38;5;255m"  # Falling snow

C_FROST_DENSE = "\x1b[38;5;195m"
C_FROST_MID = "\x1b[38;5;159m"
C_FROST_BRANCH = "\x1b[38;5;117m"
C_FROST_TIP = "\x1b[38;5;87m"
C_FROST_SPARK = "\x1b[97m"

C_HOLLY_G = "\x1b[38;5;28m"
C_HOLLY_R = "\x1b[38;5;196m"
C_CANDLE = "\x1b[38;5;223m"
C_FLAME = "\x1b[38;5;220m"
C_FLAME_HI = "\x1b[38;5;208m"
C_TEXT = "\x1b[38;5;252m"
C_TEXT_DIM = "\x1b[38;5;244m"


def visible_len(text: str) -> int:
    """Return display length of a string excluding ANSI escape sequences."""
    return len(ANSI_RE.sub("", text))


@dataclass(frozen=True)
class FrostCell:
    """A single frosted cell on a window pane."""

    age: int
    kind: str  # 'edge', 'stem', 'branch', 'tip'
    dx: int
    dy: int


class FrostPane:
    """Simulates dendritic frost crystal growth on one window pane."""

    def __init__(self, width: int, height: int, seed: int, quadrant: int) -> None:
        self.width = width
        self.height = height
        self.rng = random.Random(seed + quadrant * 97)
        self.quadrant = quadrant
        self.cells: dict[tuple[int, int], FrostCell] = {}
        self.frontier: list[tuple[float, int, int, int, int, str]] = []
        self._counter = 0
        self._init_seeds()

    def _init_seeds(self) -> None:
        """Seed nucleation points along the cold outer edges and corners."""
        # Corners always nucleate first
        corners = [
            (0, 0, 1, 1),
            (self.width - 1, 0, -1, 1),
            (0, self.height - 1, 1, -1),
            (self.width - 1, self.height - 1, -1, -1),
        ]
        for x, y, dx, dy in corners:
            self._push(0.0 + self.rng.random() * 0.4, x, y, dx, dy, "edge")

        # Additional edge nucleation sites (stronger near corners, sparser in middle)
        for x in range(2, self.width - 2, 3):
            edge_dist = abs(x - self.width / 2) / (self.width / 2)
            if self.rng.random() < (0.35 + 0.5 * edge_dist):
                self._push(0.6 + self.rng.random() * 1.8, x, 0, 0, 1, "edge")
            if self.rng.random() < (0.35 + 0.5 * edge_dist):
                self._push(0.6 + self.rng.random() * 1.8, x, self.height - 1, 0, -1, "edge")

        for y in range(1, self.height - 1, 2):
            if self.rng.random() < 0.75:
                self._push(0.4 + self.rng.random() * 1.5, 0, y, 1, 0, "edge")
            if self.rng.random() < 0.75:
                self._push(0.4 + self.rng.random() * 1.5, self.width - 1, y, -1, 0, "edge")

    def _push(
        self, priority: float, x: int, y: int, dx: int, dy: int, kind: str
    ) -> None:
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        self._counter += 1
        heapq.heappush(self.frontier, (priority, self._counter, x, y, dx, dy, kind))

    def step(self, grow_count: int = 2) -> None:
        """Advance frost growth by up to `grow_count` cells and age existing ones."""
        # Age existing cells
        for pos, cell in list(self.cells.items()):
            self.cells[pos] = FrostCell(
                age=cell.age + 1, kind=cell.kind, dx=cell.dx, dy=cell.dy
            )

        grown = 0
        while self.frontier and grown < grow_count:
            prio, _, x, y, dx, dy, kind = heapq.heappop(self.frontier)
            if (x, y) in self.cells:
                continue

            # Keep a small clear breathing hole near the center until late
            cx = (x - self.width / 2) / (self.width / 2)
            cy = (y - self.height / 2) / (self.height / 2)
            dist_center = (cx * cx + cy * cy) ** 0.5

            self.cells[(x, y)] = FrostCell(age=0, kind=kind, dx=dx, dy=dy)
            grown += 1

            # Continue main stem with slight curve, slowing near pane center
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.width and 0 <= ny < self.height and (nx, ny) not in self.cells:
                center_penalty = 1.8 if dist_center < 0.55 else 0.0
                stem_delay = 0.6 + self.rng.random() * 0.7 + center_penalty
                self._push(prio + stem_delay, nx, ny, dx, dy, "stem")

            # Spawn feathery side branches
            if dx != 0 and dy != 0:
                side_dirs = [(dx, 0), (0, dy)]
            elif dx != 0:
                side_dirs = [(dx, -1), (dx, 1), (0, -1), (0, 1)]
            else:
                side_dirs = [(-1, dy), (1, dy), (-1, 0), (1, 0)]

            for sdx, sdy in side_dirs:
                if self.rng.random() < 0.48:
                    sx, sy = x + sdx, y + sdy
                    if 0 <= sx < self.width and 0 <= sy < self.height and (sx, sy) not in self.cells:
                        b_kind = "branch" if self.rng.random() < 0.7 else "tip"
                        b_delay = 1.2 + self.rng.random() * 1.5 + (1.4 if dist_center < 0.55 else 0.0)
                        self._push(prio + b_delay, sx, sy, sdx, sdy, b_kind)

    def coverage(self) -> float:
        """Return fraction of pane covered by frost in [0.0, 1.0]."""
        return len(self.cells) / (self.width * self.height)

    def glyph_at(self, x: int, y: int) -> tuple[str, str] | None:
        """Return (color, char) for frost at (x, y), or None if clear glass."""
        cell = self.cells.get((x, y))
        if cell is None:
            return None

        # Corner / dense edge buildup only at the outer rim
        in_corner = (x <= 1 or x >= self.width - 2) and (y == 0 or y == self.height - 1)
        near_edge = x == 0 or x == self.width - 1 or y == 0 or y == self.height - 1
        if cell.age > 14 and in_corner:
            return (C_FROST_DENSE, "░")
        if cell.age > 12 and near_edge and (x + y) % 3 == 0:
            return (C_FROST_DENSE, "❄")

        # Directional fern-like crystal glyphs
        if cell.kind == "tip" or cell.age <= 1:
            char = "✧" if (x + y) % 2 == 0 else "·"
            return (C_FROST_TIP, char)

        if cell.dx != 0 and cell.dy != 0:
            if (cell.dx > 0 and cell.dy > 0) or (cell.dx < 0 and cell.dy < 0):
                char = "╲" if cell.age < 10 else "✦"
            else:
                char = "╱" if cell.age < 10 else "✦"
        elif cell.dx != 0:
            char = "─" if cell.age < 8 else "✧"
        else:
            char = "│" if cell.age < 8 else "❄"

        if cell.age > 9:
            return (C_FROST_SPARK if (x * 3 + y) % 7 == 0 else C_FROST_MID, char)
        return (C_FROST_BRANCH, char)


class FrostWindowScene:
    """Renders the 60x18 Advent #15 frosted window scene."""

    def __init__(self, seed: int = 2026) -> None:
        self.seed = seed
        self.rng = random.Random(seed)
        self.panes = [FrostPane(PANE_W, PANE_H, seed, q) for q in range(4)]
        self.tick = 0
        self.snowflakes: list[list[int]] = []
        self._init_snow()

    def _init_snow(self) -> None:
        # Track falling snowflakes across total glass area (52 x 12 virtual)
        for _ in range(18):
            self.snowflakes.append([
                self.rng.randrange(0, PANE_W * 2),
                self.rng.randrange(0, PANE_H * 2),
            ])

    def step(self) -> None:
        """Advance animation by one frame."""
        self.tick += 1
        for flake in self.snowflakes:
            flake[1] = (flake[1] + 1) % (PANE_H * 2)
            if self.tick % 2 == 0:
                flake[0] = (flake[0] + self.rng.choice([-1, 0, 1])) % (PANE_W * 2)

        avg_cov = sum(p.coverage() for p in self.panes) / 4.0
        if avg_cov < 0.72:
            for pane in self.panes:
                pane.step(grow_count=2)
        elif self.tick % 90 == 0:
            # Reset for a fresh frost cycle after admiring the full pattern
            self.panes = [
                FrostPane(PANE_W, PANE_H, self.seed + self.tick, q)
                for q in range(4)
            ]

    def advance_to_showcase(self) -> None:
        """Advance simulation to the peak lacy frost state for --once."""
        for _ in range(32):
            self.step()

    def _night_bg(self, q: int, x: int, y: int) -> tuple[str, str]:
        """Return (color, char) for the winter night scene outside pane `q`."""
        # Virtual coordinates across the 2x2 glass
        gx = x + (PANE_W if q in (1, 3) else 0)
        gy = y + (PANE_H if q in (2, 3) else 0)

        # Crescent moon in upper-right pane (clear center-top sky)
        if q == 1 and (x, y) == (13, 1):
            return (C_MOON, "☾")
        if q == 1 and (x, y) == (14, 1):
            return (C_STAR, "·")

        # Twinkling stars in upper panes
        stars = {
            (4, 1), (11, 2), (21, 0), (8, 4),
            (31, 1), (38, 3), (49, 2), (42, 0),
        }
        if (gx, gy) in stars:
            twinkle = (self.tick // 3 + gx + gy) % 4 == 0
            return (C_STAR, "✦" if twinkle else "·")

        # Snowy hills & distant pine silhouettes in lower panes (gy in 6..11)
        if q in (2, 3):
            pine_cells = {
                # Left pane pines
                (9, 8), (8, 9), (9, 9), (10, 9), (7, 10), (8, 10), (9, 10), (10, 10), (11, 10),
                (16, 7), (15, 8), (16, 8), (17, 8), (14, 9), (15, 9), (16, 9), (17, 9), (18, 9),
                (13, 10), (14, 10), (15, 10), (16, 10), (17, 10), (18, 10), (19, 10),
                # Right pane pines
                (35, 8), (34, 9), (35, 9), (36, 9), (33, 10), (34, 10), (35, 10), (36, 10), (37, 10),
                (42, 7), (41, 8), (42, 8), (43, 8), (40, 9), (41, 9), (42, 9), (43, 9), (44, 9),
                (39, 10), (40, 10), (41, 10), (42, 10), (43, 10), (44, 10), (45, 10),
            }
            if (gx, gy) in pine_cells:
                return (C_PINE, "▲")
            if gy == PANE_H * 2 - 1:
                return (C_SNOW_HILL, "▄")

        # Falling snow
        for fx, fy in self.snowflakes:
            if fx == gx and fy == gy:
                return (C_SNOWFLAKE, "*" if (fx + fy) % 2 == 0 else "·")

        return (C_NIGHT, " ")

    def _render_pane_row(self, left_q: int, right_q: int, y: int) -> str:
        """Render one horizontal row across left and right panes."""
        parts = ["  ", C_FRAME, "┃", RESET]
        for q in (left_q, right_q):
            pane = self.panes[q]
            for x in range(PANE_W):
                frost = pane.glyph_at(x, y)
                if frost is not None:
                    color, ch = frost
                else:
                    color, ch = self._night_bg(q, x, y)
                parts.append(color)
                parts.append(ch)
            parts.append(C_FRAME)
            parts.append("┃")
            parts.append(RESET)
        return "".join(parts)

    def render(self) -> list[str]:
        """Render the complete 60x18 frame as a list of 18 lines."""
        lines: list[str] = []

        # Row 0: Festive Advent header (centered over the 57-col window)
        header = (
            f"      {C_HOLLY_G}♣{C_HOLLY_R}•{C_HOLLY_G}♣ "
            f"{C_FROST_SPARK}{BOLD}Advent Window #15{RESET} "
            f"{C_TEXT}· Frost on the Glass{RESET} "
            f"{C_HOLLY_G}♣{C_HOLLY_R}•{C_HOLLY_G}♣{RESET}"
        )
        lines.append(header)

        # Row 1: Top window frame
        lines.append(f"  {C_FRAME}┏{'━' * PANE_W}┳{'━' * PANE_W}┓{RESET}")

        # Rows 2..7: Upper panes (0 and 1)
        for y in range(PANE_H):
            lines.append(self._render_pane_row(0, 1, y))

        # Row 8: Middle mullion
        lines.append(f"  {C_FRAME}┣{'━' * PANE_W}╋{'━' * PANE_W}┫{RESET}")

        # Rows 9..14: Lower panes (2 and 3)
        for y in range(PANE_H):
            lines.append(self._render_pane_row(2, 3, y))

        # Row 15: Bottom window frame
        lines.append(f"  {C_FRAME}┗{'━' * PANE_W}┻{'━' * PANE_W}┛{RESET}")

        # Row 16: Windowsill with a warm candle glow
        flame = "✦" if self.tick % 2 == 0 else "✶"
        flame_col = C_FLAME if self.tick % 3 != 0 else C_FLAME_HI
        sill = (
            f" {C_SILL}{'▀' * 26}"
            f"{C_FRAME_HI}[{C_FROST_SPARK}15{C_FRAME_HI}]"
            f"{C_SILL}{'▀' * 19}"
            f"{flame_col}{flame}{C_CANDLE}│{C_SILL}{'▀' * 8}{RESET}"
        )
        lines.append(sill)

        # Row 17: Status bar
        avg_cov = int(round(sum(p.coverage() for p in self.panes) / 4.0 * 100))
        status = (
            f"  {C_FROST_MID}❄{RESET} {C_TEXT_DIM}Outside: -6°C · "
            f"Frost cover: {avg_cov:3d}%   [Ctrl+C to quit]{RESET}"
        )
        lines.append(status)

        return lines


def render_once(seed: int = 2026) -> str:
    """Build and return the single --once frame as a string."""
    scene = FrostWindowScene(seed=seed)
    scene.advance_to_showcase()
    return "\n".join(scene.render())


def run_animation(fps: float = 8.0) -> int:
    """Run the live terminal animation until Ctrl+C / SIGTERM."""
    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    scene = FrostWindowScene()
    delay = 1.0 / fps

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while running:
            frame = "\n".join(scene.render())
            sys.stdout.write(f"\x1b[H{frame}")
            sys.stdout.flush()
            scene.step()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Advent Window #15: A window where frost patterns grow."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished frosted window picture and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(render_once())
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
