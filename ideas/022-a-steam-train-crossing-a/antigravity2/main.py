"""A steam train crossing a bridge in a snowstorm."""

from __future__ import annotations

import argparse
import random
import shutil
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
BRIDGE_Y = 10

# ANSI 256-color helpers
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
HOME_CURSOR = "\033[H"


def fg(code: int) -> str:
    """Return an ANSI 256-color foreground escape sequence."""
    return f"\033[38;5;{code}m"


# Palette
C_NIGHT = fg(17)       # deep night blue
C_CLOUD = fg(24)       # muted storm slate
C_PINE = fg(22)        # dark winter pine
C_SNOW_DIM = fg(110)   # distant icy snow
C_SNOW_MID = fg(153)   # mid snow
C_SNOW_BRIGHT = fg(231)  # bright white snow
C_BRIDGE = fg(244)     # stone viaduct
C_BRIDGE_DARK = fg(239)  # bridge shadow / arches
C_RAIL = fg(250)       # steel rails
C_RIVER = fg(25)       # dark winter river
C_ICE = fg(117)        # icy water highlight
C_LOCO = fg(236)       # charcoal locomotive body
C_LOCO_TRIM = fg(160)  # crimson trim / cowcatcher
C_GOLD = fg(220)       # warm headlight / brass
C_WINDOW = fg(222)     # warm glowing coach window
C_COACH = fg(52)       # deep burgundy coach
C_COACH_ROOF = fg(242) # snow-dusted roof
C_WHEEL = fg(248)      # steel wheels
C_STEAM_BRIGHT = fg(255)
C_STEAM_MID = fg(250)
C_STEAM_DIM = fg(243)
C_BEAM = fg(228)       # headlight beam tint

# Train art (rows 6..9, resting on BRIDGE_Y = 10)
# Facing RIGHT -> total width = 39 columns (0..38)
TRAIN_ART = [
    " ▄█████▄  ▄█████▄                ▄██▄  ",  # y = 6 (rooftops, smokestack)
    "▐█▓█▓█▓█▌▐█▓█▓█▓█▌ ▄▄▄▄▄  ▄█▓█▄▄█████▄ ",  # y = 7 (coaches, tender, cab+boiler)
    "▐███████▌▐███████▌▐█████▌▐███████████◉▌",  # y = 8 (bodies, boiler + headlight)
    " ▀O▀▀▀O▀──▀O▀▀▀O▀──▀O▀O▀──▀O▀▀O▀▀O▀▀▀▄▀",  # y = 9 (wheels + cowcatcher)
]

# Color mask for TRAIN_ART:
# 'C' = coach, 'R' = roof, 'W' = warm window, 'L' = loco, 'T' = crimson trim,
# 'G' = gold/brass/headlight, 'H' = wheel, 'B' = coupler/shadow, ' ' = transparent
TRAIN_MASK = [
    " RRRRRRR  RRRRRRR                LLLL  ",
    "CRWRWRWRCCRWRWRWRCCLLLLLCCLLWLLLLLLLLL ",
    "CCCCCCCCCCCCCCCCCCLLLLLLLTTTTTTTTTTTTGT",
    " CHHHHHCBBCHHHHHCBBCHCHCBCHHHHHHHHCCCTT",
]


@dataclass
class Flake:
    """A single snowflake in the storm."""

    x: float
    y: float
    vx: float
    vy: float
    layer: int  # 0 = far, 1 = mid, 2 = near
    char: str


@dataclass
class Puff:
    """A steam puff emitted from the locomotive smokestack."""

    x: float
    y: float
    vx: float
    vy: float
    age: float
    max_age: float


class SnowstormScene:
    """Manages state and rendering for the steam train snowstorm animation."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT, seed: int = 42) -> None:
        self.width = width
        self.height = height
        self.rng = random.Random(seed)
        self.tick = 0
        self.train_x = -40.0
        self.train_speed = 0.55
        self.flakes: list[Flake] = []
        self.puffs: list[Puff] = []
        self._init_flakes()

    def _init_flakes(self) -> None:
        chars_by_layer = [(".", ","), ("·", "*"), ("*", "+")]
        counts = [26, 22, 16]
        for layer, count in enumerate(counts):
            for _ in range(count):
                self.flakes.append(
                    Flake(
                        x=self.rng.uniform(0, self.width),
                        y=self.rng.uniform(0, self.height),
                        vx=-0.35 - layer * 0.25 - self.rng.uniform(0.0, 0.15),
                        vy=0.18 + layer * 0.14 + self.rng.uniform(0.0, 0.08),
                        layer=layer,
                        char=self.rng.choice(chars_by_layer[layer]),
                    )
                )

    def set_snapshot_state(self) -> None:
        """Position the train, steam, and snow for a crisp single-frame picture."""
        self.tick = 18
        # Center the 39-char train on the 60-col bridge, leaving room for headlight
        self.train_x = 10.0
        self.puffs.clear()
        stack_x = self.train_x + 34.5
        stack_y = 5.4
        # Create a rich trailing plume of steam puffs
        for i in range(18):
            age = i * 0.9
            px = stack_x - i * 1.45 + (i % 3) * 0.3
            py = stack_y - (i ** 0.72) * 0.72
            self.puffs.append(
                Puff(
                    x=px,
                    y=py,
                    vx=-0.6,
                    vy=-0.12,
                    age=age,
                    max_age=18.0,
                )
            )

    def step(self) -> None:
        """Advance the animation by one frame."""
        self.tick += 1
        self.train_x += self.train_speed
        if self.train_x > self.width + 6:
            self.train_x = -len(TRAIN_ART[0]) - 6
            self.puffs.clear()

        # Emit steam from smokestack (offset +34.5 from train_x, y=5.4)
        stack_x = self.train_x + 34.5
        if -2 <= stack_x <= self.width + 4 and self.tick % 2 == 0:
            self.puffs.append(
                Puff(
                    x=stack_x,
                    y=5.4,
                    vx=-0.65 - self.rng.uniform(0.0, 0.25),
                    vy=-0.20 - self.rng.uniform(0.0, 0.10),
                    age=0.0,
                    max_age=16.0 + self.rng.uniform(0.0, 6.0),
                )
            )

        # Update steam puffs
        alive_puffs: list[Puff] = []
        for puff in self.puffs:
            puff.x += puff.vx
            puff.y += puff.vy
            puff.vy *= 0.96
            puff.vx -= 0.015
            puff.age += 1.0
            if puff.age < puff.max_age and -4 <= puff.x < self.width + 4 and puff.y >= -1:
                alive_puffs.append(puff)
        self.puffs = alive_puffs

        # Update snowflakes
        for flake in self.flakes:
            flake.x += flake.vx
            flake.y += flake.vy
            if flake.x < 0:
                flake.x += self.width
            if flake.y >= self.height:
                flake.y -= self.height
                flake.x = self.rng.uniform(0, self.width)

    def _draw_background(self, grid: list[list[str]], colors: list[list[str]]) -> None:
        # Distant snow-covered mountain ridge on the left bank (rows 7..9)
        ridge_left = [
            (7, 2, "/\\"),
            (8, 1, "/▓▓\\"),
            (9, 0, "/▓▓▓▓\\"),
        ]
        # Low snowy bank on the far right so headlight beam shines unobstructed
        bank_right = [
            (8, 56, "/\\"),
            (9, 55, "/▓▓\\"),
        ]
        for y, x0, txt in ridge_left + bank_right:
            for dx, ch in enumerate(txt):
                x = x0 + dx
                if 0 <= x < self.width and 0 <= y < self.height:
                    grid[y][x] = ch
                    colors[y][x] = C_PINE if ch == "▓" else C_SNOW_DIM

        # Snow-dusted pine trees on the left and right embankments
        pines = [(8, 6), (9, 7), (9, 53)]
        for y, x in pines:
            if 0 <= x < self.width:
                grid[y][x] = "▲"
                colors[y][x] = C_PINE

    def _draw_bridge(self, grid: list[list[str]], colors: list[list[str]]) -> None:
        # Row 10: Bridge rails and snow-dusted deck
        if BRIDGE_Y < self.height:
            for x in range(self.width):
                grid[BRIDGE_Y][x] = "═"
                colors[BRIDGE_Y][x] = C_RAIL

        # Row 11: Top parapet with snowdrifts
        if 11 < self.height:
            for x in range(self.width):
                ch = "▀" if x % 3 == 0 else "█"
                grid[11][x] = ch
                colors[11][x] = C_SNOW_BRIGHT if x % 4 == 0 else C_BRIDGE

        # Rows 12..15: Stone viaduct with 3 clean symmetrical arches
        arch_spans = [(6, 18), (24, 36), (42, 54)]
        arch_half_widths = {12: 2, 13: 4, 14: 5, 15: 6}
        for y in range(12, min(16, self.height)):
            open_half = arch_half_widths[y]
            for x in range(self.width):
                state = "wall"
                for a_start, a_end in arch_spans:
                    if a_start <= x <= a_end:
                        mid = (a_start + a_end) // 2
                        dx = x - mid
                        if abs(dx) < open_half:
                            state = "open"
                        elif abs(dx) == open_half:
                            state = "left_edge" if dx < 0 else "right_edge"
                        break
                if state == "open":
                    continue
                if state == "left_edge":
                    grid[y][x] = "╱"
                    colors[y][x] = C_BRIDGE_DARK
                elif state == "right_edge":
                    grid[y][x] = "╲"
                    colors[y][x] = C_BRIDGE_DARK
                else:
                    grid[y][x] = "▓" if (x + y) % 2 == 0 else "█"
                    colors[y][x] = C_BRIDGE if y < 14 else C_BRIDGE_DARK

        # Rows 16..17: Icy river & snowy banks
        for y in (16, 17):
            if y >= self.height:
                continue
            for x in range(self.width):
                if x < 6 or x > 54:
                    grid[y][x] = "▓"
                    colors[y][x] = C_SNOW_DIM
                else:
                    phase = (x + self.tick // 2 + y * 3) % 7
                    if phase == 0:
                        grid[y][x] = "~"
                        colors[y][x] = C_ICE
                    elif phase == 3:
                        grid[y][x] = "≈"
                        colors[y][x] = C_RIVER
                    else:
                        grid[y][x] = "─" if y == 16 and phase == 5 else " "
                        colors[y][x] = C_RIVER

    def _draw_headlight_beam(self, grid: list[list[str]], colors: list[list[str]]) -> None:
        head_x = int(round(self.train_x)) + len(TRAIN_ART[0])
        for dist in range(1, 13):
            x = head_x + dist - 1
            if not (0 <= x < self.width):
                continue
            spread = 0 if dist < 4 else (1 if dist < 8 else 2)
            for dy in range(-spread, spread + 1):
                y = 8 + dy
                if 0 <= y < BRIDGE_Y and grid[y][x] == " ":
                    grid[y][x] = "░" if dist < 6 else "·"
                    colors[y][x] = C_BEAM

    def _draw_train(self, grid: list[list[str]], colors: list[list[str]]) -> None:
        tx = int(round(self.train_x))
        wheel_chars = ("O", "o", "@", "o")
        wheel_char = wheel_chars[(self.tick // 2) % len(wheel_chars)]

        color_map = {
            "C": C_COACH,
            "R": C_COACH_ROOF,
            "W": C_WINDOW,
            "L": C_LOCO,
            "T": C_LOCO_TRIM,
            "G": C_GOLD,
            "H": C_WHEEL,
            "B": C_BRIDGE_DARK,
        }

        for row_idx, (art_row, mask_row) in enumerate(zip(TRAIN_ART, TRAIN_MASK)):
            y = 6 + row_idx
            if not (0 <= y < self.height):
                continue
            for col_idx, ch in enumerate(art_row):
                if ch == " ":
                    continue
                x = tx + col_idx
                if not (0 <= x < self.width):
                    continue
                draw_ch = wheel_char if ch == "O" else ch
                grid[y][x] = draw_ch
                m = mask_row[col_idx] if col_idx < len(mask_row) else "L"
                colors[y][x] = color_map.get(m, C_LOCO)

    def _draw_steam(self, grid: list[list[str]], colors: list[list[str]]) -> None:
        for puff in self.puffs:
            px = int(round(puff.x))
            py = int(round(puff.y))
            ratio = puff.age / puff.max_age
            if ratio < 0.25:
                ch, col = "●", C_STEAM_BRIGHT
            elif ratio < 0.55:
                ch, col = "▒", C_STEAM_MID
            else:
                ch, col = "░", C_STEAM_DIM

            # Slight billowing radius as steam ages
            offsets = [(0, 0)]
            if ratio > 0.25:
                offsets.append((-1, 0))
            if ratio > 0.50:
                offsets.append((0, -1))

            for dx, dy in offsets:
                x, y = px + dx, py + dy
                if 0 <= x < self.width and 0 <= y < BRIDGE_Y:
                    if grid[y][x] in (" ", "░", "·"):
                        grid[y][x] = ch
                        colors[y][x] = col

    def _draw_snow(self, grid: list[list[str]], colors: list[list[str]]) -> None:
        layer_colors = [C_SNOW_DIM, C_SNOW_MID, C_SNOW_BRIGHT]
        head_x = int(round(self.train_x)) + len(TRAIN_ART[0])
        protected = set("▓◉O@o█▄▀▐▌")
        for flake in self.flakes:
            x = int(flake.x) % self.width
            y = int(flake.y) % self.height
            cell = grid[y][x]
            if flake.layer == 0 and cell != " ":
                continue
            if flake.layer == 1 and cell not in (" ", "░", "·", "~", "≈"):
                continue
            if flake.layer == 2 and cell in protected and 6 <= y <= 10:
                continue

            # Snowflakes inside the headlight cone glow warm yellow
            dist = x - head_x
            in_beam = (
                0 <= dist < 12
                and 6 <= y <= 9
                and abs(y - 8) <= (0 if dist < 3 else (1 if dist < 7 else 2))
            )
            grid[y][x] = flake.char
            colors[y][x] = C_GOLD if in_beam else layer_colors[flake.layer]

    def render_lines(self) -> list[str]:
        """Render the current scene into a list of ANSI-colored strings."""
        grid = [[" " for _ in range(self.width)] for _ in range(self.height)]
        colors = [[C_NIGHT for _ in range(self.width)] for _ in range(self.height)]

        self._draw_background(grid, colors)
        self._draw_bridge(grid, colors)
        self._draw_headlight_beam(grid, colors)
        self._draw_steam(grid, colors)
        self._draw_train(grid, colors)
        self._draw_snow(grid, colors)

        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            last_color = ""
            for x in range(self.width):
                col = colors[y][x]
                if col != last_color:
                    parts.append(col)
                    last_color = col
                parts.append(grid[y][x])
            parts.append(RESET)
            lines.append("".join(parts))
        return lines

    def render(self) -> str:
        """Render the current scene as a single newline-joined string."""
        return "\n".join(self.render_lines())


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A steam train crossing a bridge in a snowstorm."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the snowstorm train animation or print a single frame."""
    args = parse_args(argv)
    term_size = shutil.get_terminal_size((WIDTH, HEIGHT))
    width = min(WIDTH, max(20, term_size.columns))
    height = min(HEIGHT, max(12, term_size.lines))

    scene = SnowstormScene(width=width, height=height)

    if args.once:
        scene.set_snapshot_state()
        sys.stdout.write(scene.render() + "\n")
        sys.stdout.flush()
        return 0

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while True:
            sys.stdout.write(HOME_CURSOR + scene.render())
            sys.stdout.flush()
            scene.step()
            time.sleep(0.08)
    except KeyboardInterrupt:
        return 0
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    raise SystemExit(main())
