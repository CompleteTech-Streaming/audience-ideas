"""A frozen fountain that slowly thaws and flows again."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import random
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
CENTER_X = 29

# 256-color ANSI palette
C_SKY_COLD = 17
C_STAR = 250
C_SNOW = 255
C_ICE_BRIGHT = 195
C_ICE_MID = 159
C_ICE_DEEP = 81
C_STONE_LIGHT = 250
C_STONE_MID = 244
C_STONE_DARK = 239
C_WATER_FOAM = 231
C_WATER_BRIGHT = 123
C_WATER_MID = 45
C_WATER_DEEP = 27
C_SUN_CORE = 226
C_SUN_RAY = 220
C_PINE_GREEN = 28
C_PINE_SNOW = 254
C_TRUNK = 94
C_LAMP_POST = 240
C_LAMP_GLOW = 221
C_TEXT_DIM = 245
C_TEXT_BRIGHT = 255
C_BAR_ICE = 117
C_BAR_WARM = 214
C_BAR_WATER = 39


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    drift: float
    char: str


@dataclass
class Drip:
    x: int
    y: float
    target_y: int
    speed: float
    active: bool = True


class Canvas:
    """Fixed-size 60x18 character buffer with 256-color ANSI support."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[int | None]] = [[None] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: int | None = None) -> None:
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def text(self, x: int, y: int, s: str, color: int | None = None) -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def render_lines(self, use_color: bool = True) -> list[str]:
        lines: list[str] = []
        for y in range(self.height):
            if not use_color:
                lines.append("".join(self.chars[y]))
                continue
            parts: list[str] = []
            cur_color: int | None = -1  # sentinel distinct from None
            for x in range(self.width):
                col = self.colors[y][x]
                if col != cur_color:
                    if col is None:
                        parts.append("\x1b[0m")
                    else:
                        parts.append(f"\x1b[38;5;{col}m")
                    cur_color = col
                parts.append(self.chars[y][x])
            if cur_color is not None:
                parts.append("\x1b[0m")
            lines.append("".join(parts))
        return lines


class FountainSim:
    """Simulates a tiered park fountain thawing from ice to full flow."""

    def __init__(self, seed: int = 61, initial_thaw: float = 0.0) -> None:
        self.rng = random.Random(seed)
        self.thaw = max(0.0, min(1.0, initial_thaw))
        self.tick = 0
        self.phase_tick = 0
        self.mode = "warming"  # warming -> flowing -> cooling

        self.flakes: list[Snowflake] = [
            Snowflake(
                x=self.rng.uniform(0, WIDTH - 1),
                y=self.rng.uniform(0, HEIGHT - 3),
                speed=self.rng.uniform(0.18, 0.40),
                drift=self.rng.uniform(-0.12, 0.12),
                char=self.rng.choice(["*", "·", "."]),
            )
            for _ in range(18)
        ]

        self.icicle_xs_upper = [24, 26, 28, 30, 32, 34]
        self.icicle_xs_mid = [19, 22, 25, 33, 36, 39]
        self.drips: list[Drip] = []

    def step(self) -> None:
        self.tick += 1
        self.phase_tick += 1

        if self.mode == "warming":
            self.thaw = min(1.0, self.thaw + 0.0045)
            if self.thaw >= 1.0:
                self.mode = "flowing"
                self.phase_tick = 0
        elif self.mode == "flowing":
            if self.phase_tick >= 75:
                self.mode = "cooling"
                self.phase_tick = 0
        elif self.mode == "cooling":
            self.thaw = max(0.0, self.thaw - 0.007)
            if self.thaw <= 0.0:
                self.mode = "warming"
                self.phase_tick = 0

        # Update snowflakes
        for flake in self.flakes:
            flake.y += flake.speed
            flake.x += flake.drift + math.sin(self.tick * 0.1 + flake.y) * 0.05
            if flake.y >= HEIGHT - 2:
                flake.y = 0.0
                flake.x = self.rng.uniform(0, WIDTH - 1)
            flake.x %= WIDTH

        # Spawn melt drips from icicles during thaw
        if 0.18 <= self.thaw <= 0.72 and self.tick % 3 == 0:
            if self.rng.random() < 0.55:
                if self.rng.random() < 0.5:
                    ix = self.rng.choice(self.icicle_xs_upper)
                    self.drips.append(Drip(x=ix, y=7.0, target_y=9, speed=0.45))
                else:
                    ix = self.rng.choice(self.icicle_xs_mid)
                    self.drips.append(Drip(x=ix, y=11.0, target_y=13, speed=0.50))

        for drip in self.drips:
            drip.y += drip.speed
            if drip.y >= drip.target_y:
                drip.active = False
        self.drips = [d for d in self.drips if d.active]

    def status_label(self) -> tuple[str, int]:
        if self.thaw < 0.25:
            return "FROZEN ", C_ICE_BRIGHT
        if self.thaw < 0.55:
            return "MELTING", C_ICE_MID
        if self.thaw < 0.80:
            return "TRICKLE", C_WATER_BRIGHT
        return "FLOWING", C_WATER_MID

    def temperature_c(self) -> int:
        return round(-7 + self.thaw * 12)

    def draw(self, canvas: Canvas) -> None:
        self._draw_sky_and_sun(canvas)
        self._draw_snowflakes(canvas)
        self._draw_scenery(canvas)
        self._draw_fountain_structure(canvas)
        self._draw_ice_and_icicles(canvas)
        self._draw_water_flow(canvas)
        self._draw_drips(canvas)
        self._draw_plaza(canvas)
        self._draw_hud(canvas)

    def _draw_sky_and_sun(self, canvas: Canvas) -> None:
        # Subtle twinkling stars when cold
        if self.thaw < 0.45:
            star_coords = [(5, 1), (12, 2), (18, 0), (39, 1), (44, 2)]
            for idx, (sx, sy) in enumerate(star_coords):
                ch = "+" if (self.tick + idx) % 12 < 3 else "."
                canvas.put(sx, sy, ch, C_STAR)

        # Sun in top-right grows warmer and radiates beams as thaw rises
        sun_x, sun_y = 53, 1
        if self.thaw < 0.15:
            canvas.put(sun_x, sun_y, "o", C_STONE_LIGHT)
        elif self.thaw < 0.45:
            canvas.text(sun_x - 1, sun_y, "(O)", C_LAMP_GLOW)
            canvas.put(sun_x, sun_y + 1, "|", C_SUN_RAY)
        else:
            canvas.text(sun_x - 1, sun_y - 1, "\\|/", C_SUN_RAY)
            canvas.text(sun_x - 2, sun_y, "-(@)-", C_SUN_CORE)
            canvas.text(sun_x - 1, sun_y + 1, "/|\\", C_SUN_RAY)
            if self.thaw > 0.75 and self.tick % 6 < 3:
                canvas.put(sun_x - 3, sun_y, "·", C_SUN_RAY)
                canvas.put(sun_x + 3, sun_y, "·", C_SUN_RAY)

    def _draw_snowflakes(self, canvas: Canvas) -> None:
        if self.thaw > 0.65:
            return
        # Fewer visible snowflakes as it warms
        limit = max(2, int(len(self.flakes) * (1.0 - self.thaw / 0.68)))
        for flake in self.flakes[:limit]:
            canvas.put(int(flake.x), int(flake.y), flake.char, C_SNOW)

    def _draw_scenery(self, canvas: Canvas) -> None:
        # Left evergreen pine tree (x=1..11, y=8..14)
        snowy = self.thaw < 0.55
        tree_layers = [
            (6, 8, "^", C_PINE_SNOW if snowy else C_PINE_GREEN),
            (5, 9, "/\\", C_PINE_SNOW if snowy else C_PINE_GREEN),
            (6, 9, "^", C_PINE_GREEN),
            (4, 10, "/~~~\\", C_PINE_SNOW if snowy else C_PINE_GREEN),
            (3, 11, "/~~~~~\\", C_PINE_GREEN),
            (2, 12, "/~~~~~~~\\", C_PINE_SNOW if self.thaw < 0.35 else C_PINE_GREEN),
            (1, 13, "/~~~~~~~~~\\", C_PINE_GREEN),
        ]
        for tx, ty, s, col in tree_layers:
            if len(s) == 1:
                canvas.put(tx, ty, s, col)
            elif s == "/\\":
                canvas.text(tx, ty, "/ \\", col)
            else:
                canvas.text(tx, ty, s, col)
        canvas.text(5, 14, "| |", C_TRUNK)

        # Right park lamp post (x=52, y=9..14)
        lamp_x = 52
        canvas.text(lamp_x - 1, 9, "._.", C_LAMP_POST)
        lamp_ch = "*" if (self.tick % 8 < 4 or self.thaw > 0.5) else "o"
        canvas.text(lamp_x - 1, 10, f"({lamp_ch})", C_LAMP_GLOW)
        for ly in range(11, 14):
            canvas.put(lamp_x, ly, "│", C_LAMP_POST)
        canvas.text(lamp_x - 1, 14, "┴═┴", C_LAMP_POST)

    def _draw_fountain_structure(self, canvas: Canvas) -> None:
        cx = CENTER_X
        # Top finial / nozzle (row 4)
        canvas.text(cx - 1, 4, "▄█▄", C_STONE_LIGHT)

        # Upper basin (rows 5-6)
        canvas.text(cx - 6, 5, "╭───────────╮", C_STONE_LIGHT)
        canvas.text(cx - 6, 6, "╰═══════════╯", C_STONE_MID)

        # Upper pedestal (rows 7-8)
        canvas.text(cx - 1, 7, "║█║", C_STONE_MID)
        canvas.text(cx - 1, 8, "║█║", C_STONE_DARK)

        # Middle basin (rows 9-10)
        canvas.text(cx - 11, 9, "╭─────────────────────╮", C_STONE_LIGHT)
        canvas.text(cx - 11, 10, "╰═════════════════════╯", C_STONE_MID)

        # Lower pedestal (row 11)
        canvas.text(cx - 2, 11, "╔═█═╗", C_STONE_DARK)

        # Main ground pool (rows 12-14)
        canvas.text(cx - 16, 12, "╭───────────────────────────────╮", C_STONE_LIGHT)
        canvas.put(cx - 16, 13, "│", C_STONE_MID)
        canvas.put(cx + 16, 13, "│", C_STONE_MID)
        canvas.text(cx - 16, 14, "╰═══════════════════════════════╯", C_STONE_DARK)

    def _draw_ice_and_icicles(self, canvas: Canvas) -> None:
        if self.thaw >= 0.78:
            return

        cx = CENTER_X
        ice_col = C_ICE_BRIGHT if self.thaw < 0.35 else (C_ICE_MID if self.thaw < 0.58 else C_ICE_DEEP)

        # Frozen cap on upper nozzle & basin
        if self.thaw < 0.45:
            canvas.text(cx - 1, 3, ".*.", C_ICE_BRIGHT)
            canvas.text(cx - 5, 5, "▓▓▓▓▓▓▓▓▓▓▓", ice_col)
        elif self.thaw < 0.68:
            canvas.text(cx - 5, 5, "▒~▒~▒▒▒~▒~▒", ice_col)

        # Upper icicles hanging at row 7 (and row 8 when deeply frozen)
        if self.thaw < 0.65:
            for ix in self.icicle_xs_upper:
                if self.thaw < 0.30:
                    canvas.put(ix, 7, "║", C_ICE_BRIGHT)
                    canvas.put(ix, 8, "▼", C_ICE_MID)
                elif self.thaw < 0.50:
                    canvas.put(ix, 7, "│", ice_col)
                else:
                    canvas.put(ix, 7, "·", ice_col)

        # Middle basin ice surface (row 9)
        if self.thaw < 0.50:
            canvas.text(cx - 10, 9, "▓" * 21, ice_col)
        elif self.thaw < 0.72:
            canvas.text(cx - 10, 9, "░~▒~░~▒~░░░~▒~░~▒~░~░", ice_col)

        # Middle icicles at row 11
        if self.thaw < 0.68:
            for ix in self.icicle_xs_mid:
                if self.thaw < 0.35:
                    canvas.put(ix, 11, "▼", C_ICE_BRIGHT)
                else:
                    canvas.put(ix, 11, "·", ice_col)

        # Main pool ice sheet (row 13)
        if self.thaw < 0.40:
            sheet = "▓▒▓" * 10 + "▓"
            canvas.text(cx - 15, 13, sheet[:31], ice_col)
        elif self.thaw < 0.75:
            # Cracking ice patches
            for x in range(cx - 15, cx + 16):
                if (x + self.tick // 8) % 3 == 0:
                    canvas.put(x, 13, "░", ice_col)
                else:
                    canvas.put(x, 13, "~", C_WATER_MID)

    def _draw_water_flow(self, canvas: Canvas) -> None:
        if self.thaw < 0.38:
            return

        cx = CENTER_X
        flow = min(1.0, (self.thaw - 0.38) / 0.48)
        phase = self.tick % 4

        # 1. Central plume above nozzle (rows 1-3)
        if flow < 0.35:
            # Small sputtering trickle
            ch = ":" if phase % 2 == 0 else "."
            canvas.put(cx, 3, ch, C_WATER_BRIGHT)
        elif flow < 0.70:
            # Rising jet
            canvas.put(cx, 3, "│", C_WATER_FOAM)
            canvas.text(cx - 2, 2, "╭─│─╮" if phase % 2 == 0 else ".─^─.", C_WATER_BRIGHT)
            canvas.put(cx - 3, 3, "╱", C_WATER_MID)
            canvas.put(cx + 3, 3, "╲", C_WATER_MID)
        else:
            # Full graceful fountain plume
            top_ch = "^" if phase % 2 == 0 else "*"
            canvas.text(cx - 3, 1, f".─ {top_ch} ─.", C_WATER_FOAM)
            canvas.text(cx - 5, 2, "╱" if phase % 2 == 0 else "╭", C_WATER_BRIGHT)
            canvas.put(cx, 2, "║", C_WATER_FOAM)
            canvas.text(cx + 5, 2, "╲" if phase % 2 == 0 else "╮", C_WATER_BRIGHT)
            canvas.put(cx - 3, 2, "·", C_WATER_BRIGHT)
            canvas.put(cx + 3, 2, "·", C_WATER_BRIGHT)
            canvas.put(cx - 5, 3, "│" if phase < 2 else "┆", C_WATER_MID)
            canvas.put(cx - 2, 3, "╱", C_WATER_BRIGHT)
            canvas.put(cx, 3, "║", C_WATER_FOAM)
            canvas.put(cx + 2, 3, "╲", C_WATER_BRIGHT)
            canvas.put(cx + 5, 3, "│" if phase < 2 else "┆", C_WATER_MID)
            # Spray splashes into upper basin at row 4
            splash = "°" if phase % 2 == 0 else "·"
            canvas.put(cx - 4, 4, splash, C_WATER_BRIGHT)
            canvas.put(cx + 4, 4, splash, C_WATER_BRIGHT)
            canvas.put(cx - 2, 4, "·" if phase % 2 == 0 else " ", C_WATER_FOAM)
            canvas.put(cx + 2, 4, "·" if phase % 2 == 0 else " ", C_WATER_FOAM)

        # 2. Upper basin water & overflow curtains (rows 5, 7, 8)
        if flow > 0.25:
            for x in range(cx - 5, cx + 6):
                wave = "~" if (x + phase) % 2 == 0 else "≈"
                canvas.put(x, 5, wave, C_WATER_BRIGHT if abs(x - cx) < 3 else C_WATER_MID)

        if flow > 0.50:
            drop_l = "│" if phase % 2 == 0 else "┆"
            drop_r = "┆" if phase % 2 == 0 else "│"
            for ry in (7, 8):
                canvas.put(cx - 6, ry, drop_l, C_WATER_BRIGHT)
                canvas.put(cx + 6, ry, drop_l, C_WATER_BRIGHT)
                if flow > 0.80:
                    canvas.put(cx - 4, ry, drop_r, C_WATER_MID)
                    canvas.put(cx + 4, ry, drop_r, C_WATER_MID)

        # 3. Middle basin water & overflow curtains (rows 9, 11)
        if flow > 0.35:
            for x in range(cx - 10, cx + 11):
                wave = "~" if (x + phase) % 2 == 0 else "≈"
                col = C_WATER_FOAM if (abs(x - cx) in (5, 6) and phase % 2 == 0) else C_WATER_BRIGHT
                canvas.put(x, 9, wave, col)

        if flow > 0.60:
            for ox in (cx - 11, cx + 11):
                canvas.put(ox, 11, "│" if phase % 2 == 0 else "┆", C_WATER_BRIGHT)
            if flow > 0.85:
                for ox in (cx - 8, cx + 8):
                    canvas.put(ox, 11, "┆" if phase % 2 == 0 else "│", C_WATER_MID)

        # 4. Main pool ripples & splashes (row 13)
        if self.thaw >= 0.75:
            for x in range(cx - 15, cx + 16):
                if (x + phase) % 4 == 0:
                    ch, col = "≈", C_WATER_BRIGHT
                elif (x + phase) % 2 == 0:
                    ch, col = "~", C_WATER_MID
                else:
                    ch, col = " ", C_WATER_DEEP
                if flow > 0.75 and abs(x - cx) in (8, 11) and (self.tick + x) % 3 == 0:
                    ch, col = "°", C_WATER_FOAM
                canvas.put(x, 13, ch, col)

    def _draw_drips(self, canvas: Canvas) -> None:
        for drip in self.drips:
            canvas.put(drip.x, int(drip.y), "·", C_WATER_BRIGHT)

    def _draw_plaza(self, canvas: Canvas) -> None:
        # Row 15: snowbanks & stone plaza
        for x in range(WIDTH):
            if self.thaw < 0.45:
                ch = "▓" if x % 3 != 0 else "▒"
                canvas.put(x, 15, ch, C_SNOW)
            elif self.thaw < 0.80:
                ch = "░" if x % 2 == 0 else "─"
                col = C_SNOW if x % 2 == 0 else C_STONE_MID
                canvas.put(x, 15, ch, col)
            else:
                ch = "─" if x % 2 == 0 else "·"
                canvas.put(x, 15, ch, C_STONE_MID)

        # Row 16: cobblestone border
        for x in range(WIDTH):
            ch = "▀" if x % 2 == 0 else "▄"
            col = C_ICE_MID if self.thaw < 0.30 else C_STONE_DARK
            canvas.put(x, 16, ch, col)

    def _draw_hud(self, canvas: Canvas) -> None:
        label, col = self.status_label()
        temp = self.temperature_c()
        badge = f" {label} {temp:+d}°C "
        canvas.text(0, 0, badge, col)

        # Bottom bar (row 17)
        bar_w = 24
        filled = round(self.thaw * bar_w)
        bar_col = C_BAR_ICE if self.thaw < 0.4 else (C_BAR_WARM if self.thaw < 0.75 else C_BAR_WATER)
        pct = round(self.thaw * 100)

        canvas.text(1, 17, "Thaw [", C_TEXT_DIM)
        for i in range(bar_w):
            ch = "█" if i < filled else "░"
            canvas.put(7 + i, 17, ch, bar_col if i < filled else C_TEXT_DIM)
        canvas.text(7 + bar_w, 17, f"] {pct:3d}%   Ctrl+C to quit", C_TEXT_DIM)


def render_once(use_color: bool = True) -> str:
    """Render a single finished picture of the thawed flowing fountain."""
    sim = FountainSim(seed=61, initial_thaw=0.92)
    sim.tick = 14
    canvas = Canvas()
    sim.draw(canvas)
    return "\n".join(canvas.render_lines(use_color=use_color))


def run_animation(delay: float = 0.08) -> None:
    """Run the continuous terminal animation until Ctrl+C."""
    sim = FountainSim(seed=61, initial_thaw=0.0)
    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    prev_handler = signal.signal(signal.SIGINT, _stop)
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while running:
            canvas = Canvas()
            sim.draw(canvas)
            frame = "\x1b[H" + "\n".join(canvas.render_lines(use_color=True))
            sys.stdout.write(frame)
            sys.stdout.flush()
            sim.step()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A frozen fountain that slowly thaws and flows again."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        print(render_once(use_color=True))
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
