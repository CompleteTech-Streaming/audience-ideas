#!/usr/bin/env python3
"""A lantern festival on a frozen lake — 60x18 terminal animation."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_SCREEN_ON = "\x1b[?1049h"
ALT_SCREEN_OFF = "\x1b[?1049l"
CLEAR_HOME = "\x1b[H\x1b[2J"

# 256-color palette
C_SKY_STAR_DIM = 60
C_SKY_STAR_BRIGHT = 195
C_MOON = 229
C_MOUNTAIN = 24
C_MOUNTAIN_SNOW = 153
C_PINE = 29
C_PINE_SNOW = 159
C_SHORE_SNOW = 195
C_STALL_WOOD = 130
C_ICE_BASE = 39
C_ICE_CRACK = 117
C_ICE_SPARKLE = 159
C_PIER_WOOD = 94
C_PIER_POST = 137
C_SNOWFLAKE = 255
C_SKATER_COAT_A = 197
C_SKATER_COAT_B = 45
C_SKATER_HAT = 221
C_SKATE_TRAIL = 153
C_BANNER_BG = 17
C_BANNER_FG = 223

LANTERN_PALETTES = (
    (220, 229, 214),  # warm gold
    (214, 223, 208),  # amber
    (208, 221, 202),  # tangerine
    (203, 222, 196),  # coral red
)

STAR_COORDS = (
    (3, 0, 0), (11, 1, 3), (18, 0, 5), (26, 2, 2), (34, 0, 7),
    (41, 1, 1), (48, 2, 4), (7, 3, 6), (22, 3, 2), (37, 3, 8),
    (15, 2, 9), (44, 0, 3), (57, 3, 5), (30, 1, 6),
)


@dataclass(frozen=True)
class SkyLantern:
    """Represents a floating sky lantern with deterministic drift."""

    base_x: float
    start_y: float
    speed_y: float
    sway_amp: float
    sway_freq: float
    phase: float
    size: int  # 0=tiny, 1=medium, 2=large
    palette_idx: int


DEFAULT_LANTERNS: tuple[SkyLantern, ...] = (
    SkyLantern(12.0, 7.2, 0.14, 1.4, 0.18, 0.2, 2, 0),
    SkyLantern(28.0, 5.5, 0.11, 1.1, 0.15, 1.7, 2, 1),
    SkyLantern(43.0, 6.8, 0.13, 1.3, 0.20, 3.1, 2, 2),
    SkyLantern(20.0, 3.2, 0.09, 0.9, 0.14, 0.9, 1, 3),
    SkyLantern(36.0, 2.4, 0.08, 0.8, 0.16, 2.4, 1, 0),
    SkyLantern(50.0, 4.1, 0.10, 1.0, 0.17, 4.2, 1, 1),
    SkyLantern(7.0, 4.6, 0.08, 0.7, 0.12, 5.0, 0, 2),
    SkyLantern(32.0, 1.2, 0.07, 0.6, 0.13, 1.1, 0, 3),
)


class Canvas:
    """Fixed-size 60x18 character and ANSI color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.fg: list[list[int | None]] = [[None] * width for _ in range(height)]
        self.bg: list[list[int | None]] = [[None] * width for _ in range(height)]

    def put(
        self,
        x: int,
        y: int,
        ch: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        """Write a single character cell if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            if fg is not None:
                self.fg[y][x] = fg
            if bg is not None:
                self.bg[y][x] = bg

    def put_text(
        self,
        x: int,
        y: int,
        text: str,
        fg: int | None = None,
        bg: int | None = None,
    ) -> None:
        """Write a horizontal string clipped to canvas bounds."""
        for offset, ch in enumerate(text):
            self.put(x + offset, y, ch, fg=fg, bg=bg)

    def render_lines(self) -> list[str]:
        """Render the buffer into ANSI-colored lines (at most WIDTH visible chars)."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_fg: int | None = None
            cur_bg: int | None = None
            for x in range(self.width):
                ch = self.chars[y][x]
                fg = self.fg[y][x]
                bg = self.bg[y][x]
                if fg != cur_fg or bg != cur_bg:
                    codes: list[str] = []
                    if fg is None and bg is None:
                        codes.append("0")
                    else:
                        if fg != cur_fg:
                            codes.append(f"38;5;{fg}" if fg is not None else "39")
                        if bg != cur_bg:
                            codes.append(f"48;5;{bg}" if bg is not None else "49")
                    parts.append(f"\x1b[{';'.join(codes)}m")
                    cur_fg = fg
                    cur_bg = bg
                parts.append(ch)
            parts.append(RESET)
            lines.append("".join(parts))
        return lines

    def render(self) -> str:
        """Render the full frame as a newline-joined string."""
        return "\n".join(self.render_lines())


def draw_sky_and_moon(canvas: Canvas, tick: int) -> None:
    """Draw twinkling stars and a glowing crescent moon in the night sky."""
    for y in range(8):
        for x in range(WIDTH):
            canvas.put(x, y, " ", bg=17)

    for sx, sy, phase in STAR_COORDS:
        twinkle = (tick + phase * 3) % 16
        if twinkle in (0, 1):
            ch, col = "✦", C_SKY_STAR_BRIGHT
        elif twinkle in (2, 3, 14, 15):
            ch, col = "*", C_SKY_STAR_BRIGHT
        else:
            ch, col = "·", C_SKY_STAR_DIM
        canvas.put(sx, sy, ch, fg=col)

    # Crescent moon in top-right sky
    canvas.put_text(54, 0, "╭─", fg=C_MOON)
    canvas.put_text(53, 1, "(  ", fg=C_MOON)
    canvas.put_text(54, 2, "╰─", fg=C_MOON)


def draw_mountains_and_shore(canvas: Canvas, tick: int) -> None:
    """Draw distant snowy mountains and the festive far shoreline."""
    # Mountain silhouette across rows 6-7
    peaks = (
        (0, "    /\\         /\\                                /\\         "),
        (1, "   /  \\   /\\  /  \\    /\\                  /\\    /  \\   /\\   "),
    )
    for row_offset, text in peaks:
        y = 6 + row_offset
        for x, ch in enumerate(text[:WIDTH]):
            if ch != " ":
                col = C_MOUNTAIN_SNOW if row_offset == 0 else C_MOUNTAIN
                canvas.put(x, y, ch, fg=col)

    # Far shoreline (row 8): snowbank, pine trees, and festival lantern pavilion
    for x in range(WIDTH):
        canvas.put(x, 8, "▄", fg=C_SHORE_SNOW, bg=17)

    tree_positions = (2, 7, 13, 45, 51, 56)
    for tx in tree_positions:
        canvas.put_text(tx - 1, 7, " ▲ ", fg=C_PINE_SNOW)
        canvas.put_text(tx - 1, 8, "▲█▲", fg=C_PINE)

    # Cozy festival lantern pavilion near center (cols 23..37)
    canvas.put_text(23, 7, "╱───────────╲", fg=C_STALL_WOOD)
    canvas.put_text(23, 8, "│           │", fg=C_STALL_WOOD)
    arch_lanterns = (25, 28, 31, 34)
    for idx, lx in enumerate(arch_lanterns):
        pal = LANTERN_PALETTES[(idx + (tick // 12)) % len(LANTERN_PALETTES)]
        ch = "◈" if (tick + idx) % 6 < 4 else "◉"
        canvas.put(lx, 8, ch, fg=pal[0])


def draw_lake_base(canvas: Canvas, tick: int) -> None:
    """Draw the frozen lake surface (rows 9..16) with subtle ice cracks."""
    for y in range(9, 17):
        for x in range(WIDTH):
            canvas.put(x, y, " ", fg=C_ICE_BASE, bg=18)

    # Horizon ice edge
    for x in range(WIDTH):
        canvas.put(x, 9, "─", fg=C_ICE_BASE)

    # Subtle ice cracks
    cracks = (
        (14, 11, "╲──"),
        (17, 12, "╲"),
        (39, 10, "╱─"),
        (37, 11, "╱"),
        (25, 14, "──╱"),
        (48, 13, "╲─"),
    )
    for cx, cy, pattern in cracks:
        canvas.put_text(cx, cy, pattern, fg=C_ICE_CRACK)

    # Frost sparkles
    sparkles = ((19, 10), (33, 12), (44, 14), (11, 15), (53, 11), (28, 15))
    for idx, (sx, sy) in enumerate(sparkles):
        if (tick + idx * 5) % 14 < 5:
            ch = "✧" if (tick + idx) % 3 == 0 else "·"
            canvas.put(sx, sy, ch, fg=C_ICE_SPARKLE)

    # Floating ice lanterns on the lake surface
    for ix, iy, pal_idx in ((10, 15, 0), (52, 15, 2)):
        pal = LANTERN_PALETTES[pal_idx]
        glow = "◈" if (tick + ix) % 6 < 4 else "✦"
        canvas.put_text(ix - 1, iy, "─", fg=C_ICE_CRACK)
        canvas.put(ix, iy, glow, fg=pal[0])
        canvas.put(ix + 1, iy, "─", fg=C_ICE_CRACK)


def draw_pier(canvas: Canvas, tick: int) -> None:
    """Draw a small wooden pier on the left edge with a warm lantern post."""
    canvas.put_text(0, 12, "═══════╤", fg=C_PIER_WOOD)
    canvas.put_text(0, 13, "───────┘", fg=C_PIER_WOOD)
    # Lantern post on the pier
    canvas.put(6, 10, "╭", fg=C_PIER_POST)
    canvas.put(7, 10, "─", fg=C_PIER_POST)
    canvas.put(6, 11, "│", fg=C_PIER_POST)
    glow = 220 if (tick // 3) % 2 == 0 else 214
    canvas.put(7, 11, "◈", fg=glow)


def lantern_position(lantern: SkyLantern, tick: int) -> tuple[int, int]:
    """Compute wrapped (x, y) coordinates for a rising sky lantern."""
    span = 8.5
    raw_y = lantern.start_y - tick * lantern.speed_y
    y = int(round((raw_y % span) - 0.5))
    x = int(round(lantern.base_x + math.sin(tick * lantern.sway_freq + lantern.phase) * lantern.sway_amp))
    return x, y


def draw_sky_lanterns_and_reflections(
    canvas: Canvas,
    tick: int,
    lanterns: tuple[SkyLantern, ...] = DEFAULT_LANTERNS,
) -> None:
    """Draw rising sky lanterns and their shimmering reflections on the ice."""
    for idx, lantern in enumerate(lanterns):
        lx, ly = lantern_position(lantern, tick)
        c_outer, c_core, c_dim = LANTERN_PALETTES[lantern.palette_idx]

        # Draw reflection on the frozen lake (rows 10..15)
        ref_y = 10 + max(0, min(4, (7 - ly) // 2))
        shimmer = (tick + idx * 2) % 4
        if lantern.size == 2:
            mid = "▒" if shimmer < 2 else "░"
            canvas.put_text(lx - 1, ref_y, f"░{mid}░", fg=c_dim)
            if ref_y + 1 <= 15:
                tail = "·:·" if shimmer % 2 == 0 else " · "
                canvas.put_text(lx - 1, ref_y + 1, tail, fg=c_dim)
        elif lantern.size == 1:
            ref_ch = "▒" if shimmer < 2 else "░"
            canvas.put(lx, ref_y, ref_ch, fg=c_dim)
            if ref_y + 1 <= 15:
                tail_ch = ":" if shimmer % 2 == 0 else "·"
                canvas.put(lx, ref_y + 1, tail_ch, fg=c_dim)

        # Draw the sky lantern itself (only in sky rows 0..7)
        if lantern.size == 2:
            if 0 <= ly - 1 <= 7:
                canvas.put_text(lx - 1, ly - 1, "╭─╮", fg=c_outer)
            if 0 <= ly <= 7:
                canvas.put(lx - 1, ly, "│", fg=c_outer)
                core_ch = "✦" if (tick + idx) % 5 < 3 else "*"
                canvas.put(lx, ly, core_ch, fg=c_core)
                canvas.put(lx + 1, ly, "│", fg=c_outer)
            if 0 <= ly + 1 <= 7:
                canvas.put_text(lx - 1, ly + 1, "╰┬╯", fg=c_dim)
        elif lantern.size == 1:
            if 0 <= ly <= 7:
                canvas.put(lx - 1, ly, "╭", fg=c_outer)
                canvas.put(lx, ly, "•", fg=c_core)
                canvas.put(lx + 1, ly, "╮", fg=c_outer)
            if 0 <= ly + 1 <= 7:
                canvas.put(lx, ly + 1, "┴", fg=c_dim)
        else:
            if 0 <= ly <= 7:
                canvas.put(lx, ly, "♦" if (tick + idx) % 4 < 2 else "•", fg=c_core)


def draw_skaters(canvas: Canvas, tick: int) -> None:
    """Draw bundled-up ice skaters gliding across the frozen lake."""
    # Skater 1: glides smoothly back and forth on row 13-14
    sx1 = int(round(29 + 14 * math.sin(tick * 0.08)))
    dir1 = 1 if math.cos(tick * 0.08) >= 0 else -1
    canvas.put(sx1, 13, "o", fg=C_SKATER_HAT)
    canvas.put(sx1, 14, "▲", fg=C_SKATER_COAT_A)
    canvas.put(sx1 + dir1, 14, "◈", fg=220)  # handheld lantern
    canvas.put_text(sx1 - dir1 * 2, 14, "~", fg=C_SKATE_TRAIL)

    # Skater 2: glides on row 11-12 in opposite phase
    sx2 = int(round(32 - 13 * math.sin(tick * 0.06 + 1.2)))
    dir2 = -1 if math.cos(tick * 0.06 + 1.2) >= 0 else 1
    canvas.put(sx2, 11, "o", fg=C_SKATER_HAT)
    canvas.put(sx2, 12, "▲", fg=C_SKATER_COAT_B)
    canvas.put(sx2 + dir2, 12, "•", fg=214)
    canvas.put(sx2 - dir2 * 2, 12, "~", fg=C_SKATE_TRAIL)


def draw_snow(canvas: Canvas, tick: int) -> None:
    """Draw gentle falling snowflakes across the scene."""
    for idx in range(14):
        sx = (idx * 11 + tick // 2) % WIDTH
        sy = (idx * 5 + tick // 3) % (HEIGHT - 1)
        if canvas.chars[sy][sx] == " ":
            ch = "*" if idx % 4 == 0 else "·"
            canvas.put(sx, sy, ch, fg=C_SNOWFLAKE)


def draw_footer(canvas: Canvas) -> None:
    """Draw foreground snowbank and festival banner on row 17."""
    banner = " ❄  Winter Lantern Festival on the Frozen Lake  [Ctrl+C] ❄ "
    padded = banner[:WIDTH].center(WIDTH)
    for x, ch in enumerate(padded):
        fg = C_SNOWFLAKE if ch == "❄" else C_BANNER_FG
        canvas.put(x, HEIGHT - 1, ch, fg=fg, bg=C_BANNER_BG)


def render_frame(tick: int = 24) -> str:
    """Compose and render a single 60x18 ANSI frame for the given tick."""
    canvas = Canvas(WIDTH, HEIGHT)
    draw_sky_and_moon(canvas, tick)
    draw_mountains_and_shore(canvas, tick)
    draw_lake_base(canvas, tick)
    draw_pier(canvas, tick)
    draw_sky_lanterns_and_reflections(canvas, tick)
    draw_snow(canvas, tick)
    draw_skaters(canvas, tick)
    draw_footer(canvas)
    return canvas.render()


def run_animation(fps: float = 11.0, max_frames: int | None = None) -> int:
    """Run the terminal animation until Ctrl+C (or max_frames)."""
    interval = 1.0 / max(1.0, fps)
    tick = 24
    interrupted = False

    def _handle_sigint(signum: int, frame: object) -> None:
        nonlocal interrupted
        interrupted = True
        raise KeyboardInterrupt

    prev_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    try:
        sys.stdout.write(ALT_SCREEN_ON + HIDE_CURSOR + CLEAR_HOME)
        sys.stdout.flush()
        count = 0
        while not interrupted:
            frame_str = render_frame(tick)
            sys.stdout.write("\x1b[H" + frame_str)
            sys.stdout.flush()
            tick += 1
            count += 1
            if max_frames is not None and count >= max_frames:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + ALT_SCREEN_OFF)
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A lantern festival on a frozen lake (60x18 terminal animation)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    parser.add_argument(
        "--frame",
        type=int,
        default=24,
        help="Frame index to render with --once (default: 24).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI execution."""
    args = parse_args(argv)
    if args.once:
        print(render_frame(args.frame))
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
