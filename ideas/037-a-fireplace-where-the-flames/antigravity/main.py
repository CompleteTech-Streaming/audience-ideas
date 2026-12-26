#!/usr/bin/env python3
"""Cozy terminal fireplace where flames slowly spell 'Merry Christmas'."""

from __future__ import annotations

import argparse
import math
import random
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
FIRE_WIDTH = 52
FIRE_HEIGHT = 10

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# 256-color ANSI codes
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
HOME = "\x1b[H"
CLEAR = "\x1b[2J\x1b[H"

# 3-row block/flame glyphs
FONT: dict[str, tuple[str, str, str]] = {
    "M": ("█▄ ▄█", "█ ▀ █", "▀   ▀"),
    "E": ("█▀▀", "█▀ ", "▀▀▀"),
    "R": ("█▀▄", "█▀▄", "▀ ▀"),
    "Y": ("█ █", "▀█▀", " ▀ "),
    "C": ("█▀▀", "█  ", "▀▀▀"),
    "H": ("█ █", "█▀█", "▀ ▀"),
    "I": ("▀█▀", " █ ", "▀▀▀"),
    "S": ("█▀▀", "▀▀█", "▀▀▀"),
    "T": ("▀█▀", " █ ", " ▀ "),
    "A": ("▄▀▄", "█▀█", "▀ ▀"),
}

# Fire intensity -> (char, 256-color fg)
FIRE_PALETTE: list[tuple[str, int]] = [
    (" ", 16),
    ("·", 52),
    (".", 88),
    (":", 124),
    ("~", 160),
    ("^", 196),
    ("*", 202),
    ("░", 208),
    ("▒", 214),
    ("▓", 220),
    ("█", 226),
    ("█", 229),
]


def fg(code: int) -> str:
    """Return ANSI 256-color foreground escape sequence."""
    return f"\x1b[38;5;{code}m"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def _layout_word(word: str, top_row: int) -> tuple[list[tuple[int, int, str, int]], list[tuple[int, int, int]]]:
    """Return (glyph_cells, halo_cells) for a word centered in FIRE_WIDTH."""
    glyphs = [FONT[ch] for ch in word]
    total_w = sum(len(g[0]) for g in glyphs) + max(0, len(glyphs) - 1)
    start_x = (FIRE_WIDTH - total_w) // 2
    cells: list[tuple[int, int, str, int]] = []
    halo: list[tuple[int, int, int]] = []
    x = start_x
    for idx, glyph in enumerate(glyphs):
        w = len(glyph[0])
        for dy in range(3):
            row_str = glyph[dy]
            for dx, ch in enumerate(row_str):
                if ch != " ":
                    cells.append((top_row + dy, x + dx, ch, idx))
                else:
                    halo.append((top_row + dy, x + dx, idx))
            if idx < len(glyphs) - 1:
                halo.append((top_row + dy, x + w, idx))
        x += w + 1
    return cells, halo


def build_letter_targets() -> tuple[list[tuple[int, int, str, int]], int]:
    """Build ordered letter cells for 'MERRY' and 'CHRISTMAS'.

    Returns (cells, total_letters) where each cell is (row, col, char, global_letter_idx).
    """
    merry_cells, _ = _layout_word("MERRY", top_row=1)
    xmas_cells, _ = _layout_word("CHRISTMAS", top_row=5)
    offset = len("MERRY")
    combined = merry_cells + [
        (r, c, ch, idx + offset) for (r, c, ch, idx) in xmas_cells
    ]
    return combined, offset + len("CHRISTMAS")


def _build_halo_cells() -> list[tuple[int, int, int]]:
    """Build interior/gap cells for active letters so glyphs stand out cleanly."""
    _, merry_halo = _layout_word("MERRY", top_row=1)
    _, xmas_halo = _layout_word("CHRISTMAS", top_row=5)
    offset = len("MERRY")
    return merry_halo + [(r, c, idx + offset) for (r, c, idx) in xmas_halo]


def create_fire_buffer() -> list[list[float]]:
    """Create a 2D heat buffer of size FIRE_HEIGHT x FIRE_WIDTH."""
    return [[0.0 for _ in range(FIRE_WIDTH)] for _ in range(FIRE_HEIGHT)]


def step_fire(
    buf: list[list[float]],
    rng: random.Random,
    t: float,
    letter_cells: list[tuple[int, int, str, int]],
    revealed_letters: float,
) -> None:
    """Advance the procedural fire simulation by one frame."""
    # Heat source along the log bed (bottom row)
    bottom = FIRE_HEIGHT - 1
    for x in range(FIRE_WIDTH):
        edge_fade = 1.0 - abs((x - (FIRE_WIDTH - 1) / 2.0) / (FIRE_WIDTH / 2.0)) ** 2.2
        wave = 0.5 + 0.5 * math.sin(t * 4.0 + x * 0.35)
        buf[bottom][x] = max(0.0, min(1.0, (0.58 + 0.32 * wave + rng.uniform(-0.12, 0.12)) * (0.35 + 0.65 * edge_fade)))

    # Propagate heat upward with slight horizontal drift and cooling
    for y in range(FIRE_HEIGHT - 1):
        for x in range(FIRE_WIDTH):
            src_x = max(0, min(FIRE_WIDTH - 1, x + rng.choice((-1, 0, 0, 1))))
            below = buf[y + 1][src_x]
            below_left = buf[y + 1][max(0, x - 1)]
            below_right = buf[y + 1][min(FIRE_WIDTH - 1, x + 1)]
            avg = (below * 2.2 + below_left * 0.9 + below_right * 0.9) / 4.0
            cooling = rng.uniform(0.04, 0.13)
            buf[y][x] = max(0.0, min(1.0, avg - cooling))

    # Add subtle heat around currently active letters so flames lick around them
    for r, c, _ch, idx in letter_cells:
        if idx < revealed_letters:
            glow = min(1.0, revealed_letters - idx)
            if 0 <= r < FIRE_HEIGHT and 0 <= c < FIRE_WIDTH:
                buf[r][c] = max(buf[r][c], 0.65 * glow)


def _render_mantle(tick: int) -> list[str]:
    """Render the top 4 rows (candles, holly garland, mantlepiece, brick lintel)."""
    flicker_l = ")" if (tick // 2) % 2 == 0 else "("
    flicker_r = "(" if (tick // 3) % 2 == 0 else ")"
    flame_c = fg(226) if tick % 2 == 0 else fg(214)

    # Row 0: candle flames + holly/ornaments (exact 60 visible chars)
    # Left candles cols 0..8 (flames at 3,7); middle 42 cols; right candles cols 51..59 (flames at 52,56)
    row0 = (
        f"   {flame_c}{flicker_l}   {flicker_r}{RESET} "
        f"{' ' * 10}{fg(220)}*{RESET}  {fg(34)}~{RESET}  "
        f"{fg(196)}*{RESET}  {fg(220)}(o){RESET}  {fg(196)}*{RESET}  "
        f"{fg(34)}~{RESET}  {fg(220)}*{RESET}{' ' * 11}"
        f" {flame_c}{flicker_r}   {flicker_l}{RESET}   "
    )
    # Row 1: candle bodies + pine garland (exact 60 visible chars)
    garland = "~*~*~*~*~*~*~*~*~*~*~*~*~"
    garland_colored = "".join(
        f"{fg(196)}*" if ch == "*" else f"{fg(34)}~" for ch in garland
    )
    row1 = (
        f"  {fg(230)}[█] [█]{RESET}{' ' * 8}"
        f"{garland_colored}{RESET}"
        f"{' ' * 9}{fg(230)}[█] [█]{RESET}  "
    )
    # Row 2: wooden mantlepiece (60 visible chars)
    row2 = f"{fg(130)}╔{'═' * 58}╗{RESET}"
    # Row 3: brick lintel (60 visible chars)
    bricks = "".join(f"{fg(94 if i % 2 == 0 else 52)}{'▒' if i % 2 == 0 else '▓'}" for i in range(58))
    row3 = f"{fg(130)}║{bricks}{fg(130)}║{RESET}"
    return [row0, row1, row2, row3]


def _render_hearth_bottom(tick: int) -> list[str]:
    """Render the bottom 4 rows (embers/grate, hearthstone, apron, footer)."""
    # Row 14: glowing log & grate base (60 visible chars)
    ember_chars = []
    for i in range(54):
        if 8 <= i <= 45 and i % 3 != 0:
            code = 196 if (i + tick) % 3 == 0 else (202 if (i + tick) % 2 == 0 else 214)
            ch = "▓" if (i + tick) % 4 == 0 else "░"
            ember_chars.append(f"{fg(code)}{ch}")
        else:
            ember_chars.append(f"{fg(238)}▄")
    row14 = f"{fg(130)}║{fg(94)}▓▒{''.join(ember_chars)}{fg(94)}▒▓{fg(130)}║{RESET}"

    # Row 15: hearthstone border (60 visible chars)
    row15 = f"{fg(130)}╚{'═' * 58}╝{RESET}"

    # Row 16: stone hearth apron (60 visible chars)
    row16 = f"  {fg(240)}{'░' * 56}{RESET}  "

    # Row 17: cozy footer (60 visible chars)
    footer_text = "Cozy Hearth  *  Merry Christmas  *  Ctrl+C to exit"
    pad_l = (WIDTH - len(footer_text)) // 2
    pad_r = WIDTH - len(footer_text) - pad_l
    row17 = f"{' ' * pad_l}{fg(245)}{footer_text}{RESET}{' ' * pad_r}"
    return [row14, row15, row16, row17]


def render_frame(
    buf: list[list[float]],
    letter_cells: list[tuple[int, int, str, int]],
    revealed_letters: float,
    tick: int,
) -> list[str]:
    """Render a complete 60x18 frame as a list of 18 ANSI-colored strings."""
    letter_map: dict[tuple[int, int], tuple[str, float]] = {}
    for r, c, ch, idx in letter_cells:
        if idx < revealed_letters:
            alpha = min(1.0, revealed_letters - idx)
            letter_map[(r, c)] = (ch, alpha)

    halo_set: set[tuple[int, int]] = set()
    for r, c, idx in _build_halo_cells():
        if idx < revealed_letters - 0.35:
            halo_set.add((r, c))

    lines = _render_mantle(tick)

    for y in range(FIRE_HEIGHT):
        left_wall = f"{fg(130)}║{fg(94 if y % 2 == 0 else 52)}▒▓{RESET} "
        right_wall = f" {fg(94 if y % 2 == 0 else 52)}▓▒{fg(130)}║{RESET}"
        interior: list[str] = []
        for x in range(FIRE_WIDTH):
            if (y, x) in letter_map:
                ch, alpha = letter_map[(y, x)]
                shimmer = (x + y + tick) % 5 == 0
                if alpha < 0.35:
                    color = 202
                    draw_ch = "▒"
                elif alpha < 0.7:
                    color = 214
                    draw_ch = ch
                else:
                    color = 231 if shimmer else 227
                    draw_ch = ch
                interior.append(f"{fg(color)}{draw_ch}")
            elif (y, x) in halo_set:
                interior.append(" ")
            elif y == FIRE_HEIGHT - 1 and 6 <= x <= FIRE_WIDTH - 7:
                # Split logs at the bottom of the firebox
                if x in (6, 22, 37):
                    interior.append(f"{fg(94)}(")
                elif x in (19, 34, FIRE_WIDTH - 7):
                    interior.append(f"{fg(94)})")
                elif x in (20, 21, 35, 36):
                    interior.append(f"{fg(208 if (x + tick) % 2 == 0 else 196)}▒")
                else:
                    interior.append(f"{fg(94)}═")
            else:
                heat = buf[y][x]
                idx = min(len(FIRE_PALETTE) - 1, max(0, int(heat * (len(FIRE_PALETTE) - 1))))
                ch, color = FIRE_PALETTE[idx]
                if ch == " ":
                    interior.append(" ")
                else:
                    interior.append(f"{fg(color)}{ch}")
        lines.append(f"{left_wall}{''.join(interior)}{RESET}{right_wall}")

    lines.extend(_render_hearth_bottom(tick))
    return lines


def render_once(seed: int = 42) -> list[str]:
    """Generate one finished 60x18 picture with 'MERRY CHRISTMAS' fully lit."""
    rng = random.Random(seed)
    buf = create_fire_buffer()
    letter_cells, total_letters = build_letter_targets()
    # Warm up fire buffer so flames look rich and natural
    for i in range(28):
        step_fire(buf, rng, t=i * 0.1, letter_cells=letter_cells, revealed_letters=float(total_letters))
    return render_frame(buf, letter_cells, revealed_letters=float(total_letters), tick=14)


def run_animation() -> int:
    """Run the interactive terminal fireplace animation until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_sigint)

    rng = random.Random()
    buf = create_fire_buffer()
    letter_cells, total_letters = build_letter_targets()

    sys.stdout.write(HIDE_CURSOR + CLEAR)
    sys.stdout.flush()

    start = time.monotonic()
    tick = 0
    cycle_seconds = 14.0

    try:
        while not stop:
            elapsed = time.monotonic() - start
            phase = elapsed % cycle_seconds
            # Slowly spell out letters over 0..8.4s, hold 8.4..12.5s, fade/restart
            if phase < 8.4:
                revealed = (phase / 8.4) * total_letters
            elif phase < 12.5:
                revealed = float(total_letters)
            else:
                revealed = max(0.0, total_letters * (1.0 - (phase - 12.5) / 1.5))

            step_fire(buf, rng, elapsed, letter_cells, revealed)
            frame = render_frame(buf, letter_cells, revealed, tick)

            sys.stdout.write(HOME + "\n".join(frame))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.09)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the fireplace animation."""
    parser = argparse.ArgumentParser(
        description="A cozy terminal fireplace where flames slowly spell Merry Christmas."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished color frame and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        frame = render_once()
        sys.stdout.write("\n".join(frame) + RESET + "\n")
        sys.stdout.flush()
        return 0

    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
