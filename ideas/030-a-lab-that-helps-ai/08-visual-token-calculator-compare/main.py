#!/usr/bin/env python3
"""Visual token calculator: compare page tokens as text vs as an image."""

from __future__ import annotations

import argparse
import math
import re
import sys
import time
from dataclasses import dataclass

MAX_COLS = 60
MAX_ROWS = 18

# ANSI color codes
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
BRIGHT_CYAN = "\033[96m"
YELLOW = "\033[33m"
BRIGHT_YELLOW = "\033[93m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[92m"
MAGENTA = "\033[35m"
BRIGHT_MAGENTA = "\033[95m"
BLUE = "\033[34m"
WHITE = "\033[97m"
GRAY = "\033[90m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Animation presets: (width, height, patch_size, words, label)
PRESETS: list[tuple[int, int, int, int, str]] = [
    (1024, 1280, 16, 450, "Std Page"),
    (1024, 1280, 32, 450, "Coarse 32px"),
    (1024, 1280, 14, 450, "Fine 14px"),
    (768, 1024, 16, 450, "Compact"),
    (512, 640, 28, 450, "Low-Res"),
]


@dataclass(frozen=True)
class TokenEstimate:
    """Estimated token counts for a page as text and as an image."""

    width: int
    height: int
    patch_size: int
    words: int
    grid_cols: int
    grid_rows: int
    image_tokens: int
    text_tokens: int
    ratio: float


def strip_ansi(text: str) -> str:
    """Return text with ANSI escape sequences removed."""
    return ANSI_RE.sub("", text)


def parse_image_size(value: str) -> tuple[int, int]:
    """Parse an image size string like '1024x1280' into (width, height)."""
    cleaned = value.strip().lower().replace("×", "x")
    parts = cleaned.split("x")
    if len(parts) != 2:
        raise ValueError(f"Invalid image size '{value}': expected WIDTHxHEIGHT")
    try:
        width = int(parts[0])
        height = int(parts[1])
    except ValueError as exc:
        raise ValueError(f"Invalid image size '{value}': dimensions must be integers") from exc
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image size '{value}': dimensions must be positive")
    return width, height


def estimate_tokens(
    width: int,
    height: int,
    patch_size: int,
    words: int = 450,
) -> TokenEstimate:
    """Calculate clearly labelled token estimates for text vs image."""
    if width <= 0 or height <= 0:
        raise ValueError("Image width and height must be positive")
    if patch_size <= 0:
        raise ValueError("Patch size must be positive")
    if words <= 0:
        raise ValueError("Word count must be positive")

    grid_cols = math.ceil(width / patch_size)
    grid_rows = math.ceil(height / patch_size)
    image_tokens = grid_cols * grid_rows
    # Rule-of-thumb estimate: ~1.33 tokens per word (~4 chars/token)
    text_tokens = max(1, round(words * 4 / 3))
    ratio = image_tokens / text_tokens

    return TokenEstimate(
        width=width,
        height=height,
        patch_size=patch_size,
        words=words,
        grid_cols=grid_cols,
        grid_rows=grid_rows,
        image_tokens=image_tokens,
        text_tokens=text_tokens,
        ratio=ratio,
    )


def _pad_cell(visible_text: str, width: int, colored_text: str | None = None) -> str:
    """Pad a cell to exact visible width, preserving optional ANSI colors."""
    plain = strip_ansi(visible_text)
    if len(plain) > width:
        plain = plain[:width]
        return plain
    pad = " " * (width - len(plain))
    if colored_text is not None:
        return f"{colored_text}{pad}"
    return f"{plain}{pad}"


def _build_patch_grid_lines(est: TokenEstimate, tick: int) -> list[str]:
    """Build 4 interior rows of the mini patch grid (each 23 visible chars)."""
    # Show a 23x4 visual representation of patches with an animated scan wave
    inner_w = 23
    rows: list[str] = []
    # Scale visual density indicator based on patch size
    dense = est.patch_size <= 16
    ch_even = "▓" if dense else "▒"
    ch_odd = "▒" if dense else "░"
    active_col = (tick * 2) % inner_w
    active_row = (tick // 3) % 4

    for r in range(4):
        cells: list[str] = []
        for c in range(inner_w):
            ch = ch_even if (r + c) % 2 == 0 else ch_odd
            if r == active_row and abs(c - active_col) <= 1:
                cells.append(f"{BRIGHT_YELLOW}{BOLD}█{RESET}")
            elif (r + c) % 2 == 0:
                cells.append(f"{BRIGHT_MAGENTA}{ch}{RESET}")
            else:
                cells.append(f"{CYAN}{ch}{RESET}")
        rows.append("".join(cells))
    return rows


def _bar(value: int, max_value: int, width: int, color: str) -> str:
    """Render a proportional progress bar of exact visible width."""
    if max_value <= 0:
        filled = 0
    else:
        filled = max(1, round((value / max_value) * width)) if value > 0 else 0
    filled = min(width, filled)
    empty = width - filled
    return f"{color}{'█' * filled}{GRAY}{'░' * empty}{RESET}"


def render_frame(est: TokenEstimate, tick: int = 0, label: str = "") -> list[str]:
    """Render a single 60x18 frame as a list of 18 lines."""
    # Column widths inside outer borders:
    # Total width = 60: │ (1) + left(28) + │ (1) + right(29) + │ (1) = 60
    left_w = 28
    right_w = 29
    full_w = 58  # 28 + 1 + 29

    lines: list[str] = []

    # Row 1: Top border
    lines.append(f"{CYAN}╭{'─' * full_w}╮{RESET}")

    # Row 2: Title bar
    badge = "[ESTIMATE]"
    title_plain = " ◈ AI VIDEO LAB • TOKEN CALC"
    tag = f" {label}" if label else ""
    mid_space = full_w - len(title_plain) - len(tag) - len(badge) - 1
    if mid_space < 1:
        tag = ""
        mid_space = full_w - len(title_plain) - len(badge) - 1
    title_colored = (
        f" {BRIGHT_CYAN}{BOLD}◈ AI VIDEO LAB{RESET} {WHITE}• TOKEN CALC{RESET}"
        f"{GRAY}{tag}{RESET}{' ' * mid_space}"
        f"{BRIGHT_YELLOW}{BOLD}{badge}{RESET} "
    )
    lines.append(f"{CYAN}│{RESET}{title_colored}{CYAN}│{RESET}")

    # Row 3: Split header
    lines.append(f"{CYAN}├{'─' * left_w}┬{'─' * right_w}┤{RESET}")

    # Row 4: Column headers
    l_hdr_plain = f" PAGE AS TEXT ({est.words} words)"
    l_hdr_col = f" {BRIGHT_GREEN}{BOLD}PAGE AS TEXT{RESET} {GRAY}({est.words}w){RESET}"
    l_hdr_plain_short = f" PAGE AS TEXT ({est.words}w)"
    r_hdr_plain = f" PAGE AS IMAGE ({est.width}×{est.height})"
    r_hdr_col = f" {BRIGHT_MAGENTA}{BOLD}PAGE AS IMAGE{RESET} {GRAY}({est.width}×{est.height}){RESET}"
    lines.append(
        f"{CYAN}│{RESET}{_pad_cell(l_hdr_plain_short, left_w, l_hdr_col)}"
        f"{CYAN}│{RESET}{_pad_cell(r_hdr_plain, right_w, r_hdr_col)}{CYAN}│{RESET}"
    )

    # Row 5: Mini box tops
    lines.append(
        f"{CYAN}│{RESET} {GREEN}┌{'─' * 24}┐{RESET} "
        f"{CYAN}│{RESET} {MAGENTA}┌{'─' * 25}┐{RESET} {CYAN}│{RESET}"
    )

    # Rows 6-9: Text preview vs Patch grid
    text_samples = [
        "Once upon a snowy night,",
        "an AI lab studied video ",
        "frames & printed pages. ",
        "~4 chars = 1 text token ",
    ]
    grid_rows = _build_patch_grid_lines(est, tick)
    for idx in range(4):
        txt = text_samples[idx]
        txt_col = f"{WHITE}{txt}{RESET}" if idx < 3 else f"{DIM}{GREEN}{txt}{RESET}"
        g_row = grid_rows[idx]
        lines.append(
            f"{CYAN}│{RESET} {GREEN}│{RESET}{txt_col}{GREEN}│{RESET} "
            f"{CYAN}│{RESET} {MAGENTA}│{RESET} {g_row} {MAGENTA}│{RESET} {CYAN}│{RESET}"
        )

    # Row 10: Mini box bottoms
    lines.append(
        f"{CYAN}│{RESET} {GREEN}└{'─' * 24}┘{RESET} "
        f"{CYAN}│{RESET} {MAGENTA}└{'─' * 25}┘{RESET} {CYAN}│{RESET}"
    )

    # Row 11: Metrics line 1
    l_m1_plain = f" Text:  ~{est.text_tokens:,} tokens"
    l_m1_col = f" Text:  {BRIGHT_GREEN}{BOLD}~{est.text_tokens:,}{RESET} tokens"
    r_m1_plain = f" Patch:{est.patch_size}px Grid:{est.grid_cols}×{est.grid_rows}"
    r_m1_col = (
        f" Patch:{BRIGHT_YELLOW}{est.patch_size}px{RESET} "
        f"Grid:{WHITE}{est.grid_cols}×{est.grid_rows}{RESET}"
    )
    lines.append(
        f"{CYAN}│{RESET}{_pad_cell(l_m1_plain, left_w, l_m1_col)}"
        f"{CYAN}│{RESET}{_pad_cell(r_m1_plain, right_w, r_m1_col)}{CYAN}│{RESET}"
    )

    # Row 12: Metrics line 2
    l_m2_plain = " Est: ~1.33 tok/word"
    l_m2_col = f" {GRAY}Est: ~1.33 tok/word{RESET}"
    r_m2_plain = f" Image: ~{est.image_tokens:,} tokens"
    r_m2_col = f" Image: {BRIGHT_MAGENTA}{BOLD}~{est.image_tokens:,}{RESET} tokens"
    lines.append(
        f"{CYAN}│{RESET}{_pad_cell(l_m2_plain, left_w, l_m2_col)}"
        f"{CYAN}│{RESET}{_pad_cell(r_m2_plain, right_w, r_m2_col)}{CYAN}│{RESET}"
    )

    # Row 13: Merge divider
    lines.append(f"{CYAN}├{'─' * left_w}┴{'─' * right_w}┤{RESET}")

    # Row 14: Comparison header
    comp_plain = " ESTIMATE COMPARISON (Text vs Visual Patch Tokens)"
    comp_col = f" {BRIGHT_YELLOW}{BOLD}ESTIMATE COMPARISON{RESET} {GRAY}(Text vs Visual Patch Tokens){RESET}"
    lines.append(f"{CYAN}│{RESET}{_pad_cell(comp_plain, full_w, comp_col)}{CYAN}│{RESET}")

    # Rows 15-16: Comparison bars
    max_tok = max(est.text_tokens, est.image_tokens)
    txt_stat = f"{est.text_tokens:,} tok (1.0x)"
    img_stat = f"{est.image_tokens:,} tok ({est.ratio:.1f}x)"
    stat_w = max(len(txt_stat), len(img_stat))
    txt_stat_padded = txt_stat.rjust(stat_w)
    img_stat_padded = img_stat.rjust(stat_w)
    # 1 leading space + 6 label + 1 space + bar_w + 1 space + stat_w + 1 trailing space = full_w (58)
    bar_w = max(8, full_w - 10 - stat_w)

    txt_bar = _bar(est.text_tokens, max_tok, bar_w, BRIGHT_GREEN)
    img_bar = _bar(est.image_tokens, max_tok, bar_w, BRIGHT_MAGENTA)

    r15_plain = f" TEXT   {'█' * bar_w} {txt_stat_padded}"
    r15_col = f" {BRIGHT_GREEN}TEXT  {RESET} {txt_bar} {WHITE}{txt_stat_padded}{RESET}"
    lines.append(f"{CYAN}│{RESET}{_pad_cell(r15_plain, full_w, r15_col)}{CYAN}│{RESET}")

    r16_plain = f" IMAGE  {'█' * bar_w} {img_stat_padded}"
    r16_col = f" {BRIGHT_MAGENTA}IMAGE {RESET} {img_bar} {WHITE}{img_stat_padded}{RESET}"
    lines.append(f"{CYAN}│{RESET}{_pad_cell(r16_plain, full_w, r16_col)}{CYAN}│{RESET}")

    # Row 17: Summary takeaway
    if est.ratio >= 1.0:
        note_plain = f" Image est. is {est.ratio:.1f}x text tokens at {est.patch_size}px patch."
        note_col = (
            f" {BRIGHT_CYAN}Image est. is {BRIGHT_YELLOW}{est.ratio:.1f}x{BRIGHT_CYAN} "
            f"text tokens at {est.patch_size}px patch.{RESET}"
        )
    else:
        inv = 1.0 / est.ratio if est.ratio > 0 else 0.0
        note_plain = f" Text est. is {inv:.1f}x image tokens at {est.patch_size}px patch."
        note_col = (
            f" {BRIGHT_CYAN}Text est. is {BRIGHT_YELLOW}{inv:.1f}x{BRIGHT_CYAN} "
            f"image tokens at {est.patch_size}px patch.{RESET}"
        )
    lines.append(f"{CYAN}│{RESET}{_pad_cell(note_plain, full_w, note_col)}{CYAN}│{RESET}")

    # Row 18: Bottom border
    lines.append(f"{CYAN}╰{'─' * full_w}╯{RESET}")

    return lines


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Visual token calculator: estimate page tokens as text vs image."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    parser.add_argument(
        "--patch-size",
        type=int,
        default=16,
        help="Patch size in pixels (default: 16).",
    )
    parser.add_argument(
        "--image-size",
        type=str,
        default="1024x1280",
        help="Image size as WIDTHxHEIGHT in pixels (default: 1024x1280).",
    )
    parser.add_argument(
        "--words",
        type=int,
        default=450,
        help="Estimated words on the page (default: 450).",
    )
    return parser.parse_args(argv)


def run_once(width: int, height: int, patch_size: int, words: int) -> None:
    """Print a single 60x18 frame and return."""
    est = estimate_tokens(width=width, height=height, patch_size=patch_size, words=words)
    frame = render_frame(est, tick=2)
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()


def run_animation(width: int, height: int, patch_size: int, words: int) -> None:
    """Run the terminal animation loop until Ctrl+C."""
    custom_mode = (width, height, patch_size, words) != (1024, 1280, 16, 450)
    tick = 0
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while True:
            if custom_mode:
                est = estimate_tokens(width=width, height=height, patch_size=patch_size, words=words)
                label = "Custom"
            else:
                preset_idx = (tick // 16) % len(PRESETS)
                pw, ph, pp, pwords, label = PRESETS[preset_idx]
                est = estimate_tokens(width=pw, height=ph, patch_size=pp, words=pwords)

            frame = render_frame(est, tick=tick, label=label)
            sys.stdout.write("\033[H" + "\n".join(frame))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"\033[?25h{RESET}\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    try:
        width, height = parse_image_size(args.image_size)
        # Validate inputs early before starting output
        estimate_tokens(width=width, height=height, patch_size=args.patch_size, words=args.words)
    except ValueError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 2

    if args.once:
        run_once(width=width, height=height, patch_size=args.patch_size, words=args.words)
    else:
        run_animation(width=width, height=height, patch_size=args.patch_size, words=args.words)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
