#!/usr/bin/env python3
"""Picture Quality Meter: synthetic images, lossy 4x4 WHT+zlib codec, PSNR & RD curve."""

from __future__ import annotations

import argparse
import math
import signal
import sys
import time
import zlib
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
IMG_SIZE = 16
QUALITY_LEVELS = (10, 22, 35, 50, 65, 80, 95)

# ANSI escape helpers
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
MAGENTA = "\x1b[35m"
RED = "\x1b[31m"
WHITE = "\x1b[97m"
GRAY = "\x1b[90m"


@dataclass(frozen=True)
class RateDistortionPoint:
    """Measured compression result for one image at one quality level."""

    quality: int
    size_bytes: int
    psnr_db: float
    mse: float
    recon: list[list[int]]


def make_gradient(size: int = IMG_SIZE) -> list[list[int]]:
    """Smooth diagonal luminance ramp."""
    denom = max(1, 2 * (size - 1))
    return [
        [int(255 * (x + y) / denom) for x in range(size)]
        for y in range(size)
    ]


def make_rings(size: int = IMG_SIZE) -> list[list[int]]:
    """Concentric circular wave pattern."""
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0
    img: list[list[int]] = []
    for y in range(size):
        row: list[int] = []
        for x in range(size):
            r = math.hypot(x - cx, y - cy)
            val = 127.5 + 127.5 * math.cos(r * 1.15)
            row.append(max(0, min(255, int(round(val)))))
        img.append(row)
    return img


def make_checker(size: int = IMG_SIZE) -> list[list[int]]:
    """High-contrast 2x2 checkerboard with soft vignette."""
    img: list[list[int]] = []
    for y in range(size):
        row: list[int] = []
        for x in range(size):
            block = ((x // 2) + (y // 2)) % 2
            row.append(235 if block == 0 else 25)
        img.append(row)
    return img


def make_noise(size: int = IMG_SIZE) -> list[list[int]]:
    """Deterministic pseudo-random texture (LCG, no global RNG state)."""
    state = 0x13572468
    img: list[list[int]] = []
    for _ in range(size):
        row: list[int] = []
        for _ in range(size):
            state = (1664525 * state + 1013904223) & 0xFFFFFFFF
            row.append((state >> 24) & 0xFF)
        img.append(row)
    return img


SCENES: list[tuple[str, str, list[list[int]]]] = [
    ("Gradient", GREEN, make_gradient()),
    ("Rings", CYAN, make_rings()),
    ("Checker", YELLOW, make_checker()),
    ("Noise", MAGENTA, make_noise()),
]


def _wht4(vec: list[float]) -> list[float]:
    """1D 4-point orthonormal Walsh-Hadamard transform."""
    a0, a1, a2, a3 = vec
    b0 = a0 + a1
    b1 = a0 - a1
    b2 = a2 + a3
    b3 = a2 - a3
    return [
        (b0 + b2) * 0.5,
        (b1 + b3) * 0.5,
        (b0 - b2) * 0.5,
        (b1 - b3) * 0.5,
    ]


def _wht4_2d(block: list[list[float]]) -> list[list[float]]:
    """2D 4x4 orthonormal Walsh-Hadamard transform."""
    rows = [_wht4(r) for r in block]
    cols = [[rows[r][c] for r in range(4)] for c in range(4)]
    tcols = [_wht4(col) for col in cols]
    return [[tcols[c][r] for c in range(4)] for r in range(4)]


def _quant_step(quality: int, freq_u: int, freq_v: int) -> float:
    """Compute quantization step size for a given quality (1..100) and frequency."""
    q = max(1, min(100, quality))
    if q >= 95:
        return 1.0
    # Smoothly scale step so Q=50 lands in the rate-distortion knee (~32-42 dB)
    norm = (100 - q) / 100.0
    base = 1.0 + (norm ** 2.1) * 95.0
    freq_weight = 1.0 + 0.25 * (freq_u + freq_v)
    return base * freq_weight


def compress_and_reconstruct(
    img: list[list[int]], quality: int
) -> RateDistortionPoint:
    """Compress image using 4x4 WHT + quantization + zlib, then reconstruct."""
    h = len(img)
    w = len(img[0])
    recon = [[0] * w for _ in range(h)]
    packed = bytearray()

    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            block = [
                [float(img[by + dy][bx + dx]) for dx in range(4)]
                for dy in range(4)
            ]
            coeffs = _wht4_2d(block)
            q_coeffs = [[0.0] * 4 for _ in range(4)]
            for u in range(4):
                for v in range(4):
                    step = _quant_step(quality, u, v)
                    q_val = round(coeffs[u][v] / step)
                    # Clamp to signed 16-bit for compact serialization
                    q_int = max(-32767, min(32767, int(q_val)))
                    # Zigzag / delta friendly: store 1-byte when small, else 2-byte
                    if -127 <= q_int <= 127:
                        packed.append(q_int & 0xFF)
                    else:
                        packed.append(0x80)
                        packed.extend(q_int.to_bytes(2, "big", signed=True))
                    q_coeffs[u][v] = q_int * step

            # Inverse WHT is identical to forward orthonormal WHT
            inv = _wht4_2d(q_coeffs)
            for dy in range(4):
                for dx in range(4):
                    val = int(round(inv[dy][dx]))
                    recon[by + dy][bx + dx] = max(0, min(255, val))

    compressed = zlib.compress(bytes(packed), level=6)
    size_bytes = len(compressed)
    mse = compute_mse(img, recon)
    psnr = compute_psnr(mse)
    return RateDistortionPoint(
        quality=quality,
        size_bytes=size_bytes,
        psnr_db=psnr,
        mse=mse,
        recon=recon,
    )


def compute_mse(orig: list[list[int]], recon: list[list[int]]) -> float:
    """Mean squared error between two equal-sized 2D images."""
    h = len(orig)
    w = len(orig[0])
    total = 0
    for y in range(h):
        for x in range(w):
            diff = orig[y][x] - recon[y][x]
            total += diff * diff
    return total / float(h * w)


def compute_psnr(mse: float, max_val: float = 255.0) -> float:
    """Peak Signal-to-Noise Ratio in dB (capped at 60.0 dB when MSE == 0)."""
    if mse <= 1e-12:
        return 60.0
    return 10.0 * math.log10((max_val * max_val) / mse)


def build_curves() -> dict[str, list[RateDistortionPoint]]:
    """Precompute rate-distortion curves for all scenes."""
    curves: dict[str, list[RateDistortionPoint]] = {}
    for name, _, img in SCENES:
        curves[name] = [compress_and_reconstruct(img, q) for q in QUALITY_LEVELS]
    return curves


def _gray_256(val: int) -> int:
    """Map 0..255 luminance to ANSI 256-color grayscale ramp (232..255)."""
    idx = int(round(max(0, min(255, val)) * 23 / 255))
    return 232 + idx


def _render_preview_rows(img: list[list[int]]) -> list[str]:
    """Render 16x16 image into 8 terminal rows using upper half-block (▀)."""
    rows: list[str] = []
    for y in range(0, len(img), 2):
        parts: list[str] = []
        for x in range(len(img[0])):
            fg = _gray_256(img[y][x])
            bg = _gray_256(img[y + 1][x])
            parts.append(f"\x1b[38;5;{fg};48;5;{bg}m▀")
        parts.append(RESET)
        rows.append("".join(parts))
    return rows


def _plot_curves(
    curves: dict[str, list[RateDistortionPoint]],
    active_scene: str,
    active_q_idx: int,
    plot_w: int = 30,
    plot_h: int = 9,
) -> list[str]:
    """Render the PSNR (dB) vs Compressed Size (B) plot area."""
    all_pts = [pt for pts in curves.values() for pt in pts]
    max_size = max(pt.size_bytes for pt in all_pts)
    max_size = max(max_size, 100)
    min_psnr, max_psnr = 15.0, 55.0

    # Grid stores (char, ansi_color)
    grid: list[list[tuple[str, str]]] = [
        [(" ", GRAY) for _ in range(plot_w)] for _ in range(plot_h)
    ]

    # Subtle horizontal reference lines at 25 dB and 40 dB
    for ref_db in (25.0, 40.0):
        ry = int(round((max_psnr - ref_db) / (max_psnr - min_psnr) * (plot_h - 1)))
        if 0 <= ry < plot_h:
            for x in range(plot_w):
                grid[ry][x] = ("·", GRAY)

    def to_xy(pt: RateDistortionPoint) -> tuple[int, int]:
        px = int(round((pt.size_bytes / max_size) * (plot_w - 1)))
        clamped_p = max(min_psnr, min(max_psnr, pt.psnr_db))
        py = int(round((max_psnr - clamped_p) / (max_psnr - min_psnr) * (plot_h - 1)))
        return max(0, min(plot_w - 1, px)), max(0, min(plot_h - 1, py))

    # Draw inactive scenes first, then active scene on top
    ordered_scenes = [s for s in SCENES if s[0] != active_scene] + [
        s for s in SCENES if s[0] == active_scene
    ]

    for name, color, _ in ordered_scenes:
        pts = curves[name]
        is_active = name == active_scene
        style = f"{BOLD}{color}" if is_active else f"{DIM}{color}"
        coords = [to_xy(pt) for pt in pts]

        # Connect consecutive points with Bresenham-like steps
        for i in range(len(coords) - 1):
            x0, y0 = coords[i]
            x1, y1 = coords[i + 1]
            steps = max(abs(x1 - x0), abs(y1 - y0), 1)
            for s in range(1, steps):
                ix = int(round(x0 + (x1 - x0) * s / steps))
                iy = int(round(y0 + (y1 - y0) * s / steps))
                ch = "─" if abs(y1 - y0) <= abs(x1 - x0) else "╱"
                if is_active or grid[iy][ix][0] in (" ", "·"):
                    grid[iy][ix] = (ch, style)

        # Plot sample points
        for i, (px, py) in enumerate(coords):
            if is_active and i == active_q_idx:
                grid[py][px] = ("◆", f"{BOLD}{WHITE}")
            elif is_active:
                grid[py][px] = ("●", style)
            elif grid[py][px][0] in (" ", "·"):
                grid[py][px] = ("•", style)

    # Assemble rows with Y-axis labels (4 chars: e.g. "55┤ ")
    y_labels = {0: "55", 3: "42", 6: "28", 8: "15"}
    lines: list[str] = []
    for r in range(plot_h):
        lbl = y_labels.get(r, "  ")
        tick = "┤" if r in y_labels else "│"
        row_chars = "".join(f"{col}{ch}{RESET}" for ch, col in grid[r])
        lines.append(f"{GRAY}{lbl}{tick}{RESET}{row_chars}")
    return lines


def _sweet_spot_label(pt: RateDistortionPoint) -> tuple[str, str]:
    """Return a short human-readable quality badge and color."""
    if pt.psnr_db >= 40.0 and pt.quality <= 70:
        return "Sweet spot!", GREEN
    if pt.psnr_db >= 35.0:
        return "Crisp", CYAN
    if pt.psnr_db >= 26.0:
        return "Balanced", YELLOW
    return "Blocky", RED


def render_frame(
    curves: dict[str, list[RateDistortionPoint]],
    scene_idx: int = 1,
    q_idx: int = 3,
    is_once: bool = False,
) -> str:
    """Render a complete 60x18 terminal frame."""
    scene_name, scene_color, _ = SCENES[scene_idx]
    pts = curves[scene_name]
    pt = pts[q_idx]
    max_size = max(p.size_bytes for plist in curves.values() for p in plist)

    lines: list[str] = []

    # Row 1 (60 chars): Header
    title_plain = f" PICTURE QUALITY METER ── [{scene_name}] ── Q:{pt.quality:>2}/100 "
    pad_r = max(0, WIDTH - 2 - len(title_plain) - 1)
    header = (
        f"{CYAN}┌─{RESET}{BOLD}{WHITE} PICTURE QUALITY METER {RESET}"
        f"{CYAN}── [{RESET}{BOLD}{scene_color}{scene_name}{RESET}{CYAN}] ── "
        f"{WHITE}Q:{pt.quality:>2}/100{CYAN} {'─' * pad_r}┐{RESET}"
    )
    lines.append(header)

    # Left panel: 36 inner chars; Right panel: 21 inner chars -> 1+36+1+21+1 = 60
    plot_rows = _plot_curves(curves, scene_name, q_idx, plot_w=31, plot_h=9)
    preview_rows = _render_preview_rows(pt.recon)
    badge, badge_col = _sweet_spot_label(pt)
    ratio = (IMG_SIZE * IMG_SIZE) / max(1, pt.size_bytes)

    # Row 2: Panel subheaders
    left_hdr = f" {BOLD}PSNR (dB)  Rate-Distortion Curve{RESET}   "  # 36 visible
    right_hdr = f" {BOLD}Preview (16x16){RESET}     "  # 21 visible
    lines.append(f"{CYAN}│{RESET}{left_hdr}{CYAN}│{RESET}{right_hdr}{CYAN}│{RESET}")

    # Rows 3..10 (8 rows): Plot + 16x16 preview
    for i in range(8):
        left = f" {plot_rows[i]} "  # 1 + (3+31) + 1 = 36 visible
        right = f"  {preview_rows[i]}   "  # 2 + 16 + 3 = 21 visible
        lines.append(f"{CYAN}│{RESET}{left}{CYAN}│{RESET}{right}{CYAN}│{RESET}")

    # Row 11: Plot row 9 + PSNR readout (21 visible chars in right cell)
    psnr_str = f" PSNR: {BOLD}{WHITE}{pt.psnr_db:4.1f} dB{RESET}       "
    lines.append(f"{CYAN}│{RESET} {plot_rows[8]} {CYAN}│{RESET}{psnr_str}{CYAN}│{RESET}")

    # Row 12: X-axis + Size readout (21 visible chars in right cell)
    xaxis = f"   {GRAY}└{'─' * 31}{RESET} "  # 3 + 1 + 31 + 1 = 36
    ratio_str = f"({ratio:.1f}x)"
    size_plain_tail = f"{ratio_str:<8}"  # e.g. "(15.1x) " or "(3.6x)  "
    size_str = f" Size: {BOLD}{WHITE}{pt.size_bytes:3d} B{RESET} {size_plain_tail[:8]}"
    lines.append(f"{CYAN}│{RESET}{xaxis}{CYAN}│{RESET}{size_str}{CYAN}│{RESET}")

    # Row 13: X-axis labels + MSE readout (21 visible chars in right cell)
    mid_b = max_size // 2
    x_lbl_txt = f"0B{mid_b:^25d}{max_size:>3d}B"
    x_lbl = f"    {GRAY}{x_lbl_txt[:31]:<31}{RESET} "  # 4 + 31 + 1 = 36
    mse_str = f" MSE : {WHITE}{pt.mse:6.1f}{RESET}        "
    lines.append(f"{CYAN}│{RESET}{x_lbl}{CYAN}│{RESET}{mse_str}{CYAN}│{RESET}")

    # Row 14: Curve legend (36 visible) + Badge (21 visible)
    legend = (
        f" {GREEN}●Grad {CYAN}●Ring {YELLOW}●Chck {MAGENTA}●Nois {WHITE}◆Now{RESET}       "
    )
    badge_pad = " " * max(0, 21 - 1 - len(badge))
    badge_cell = f" {BOLD}{badge_col}{badge}{RESET}{badge_pad}"
    lines.append(f"{CYAN}│{RESET}{legend}{CYAN}│{RESET}{badge_cell}{CYAN}│{RESET}")

    # Row 15: Divider
    lines.append(f"{CYAN}├{'─' * 36}┴{'─' * 21}┤{RESET}")

    # Row 16: Quality bar (58 visible chars inside borders)
    bar_w = 24
    filled = int(round(pt.quality / 100.0 * bar_w))
    bar = f"{GREEN}{'█' * filled}{GRAY}{'░' * (bar_w - filled)}{RESET}"
    q_line_txt = f" Quality: [{bar}] {WHITE}{pt.quality:>3d}%{RESET}  (256B raw)     "
    lines.append(f"{CYAN}│{RESET}{q_line_txt}{CYAN}│{RESET}")

    # Row 17: Scene strip (58 visible chars inside borders)
    scene_parts: list[str] = [" Scenes: "]
    vis_len = 9
    for idx, (s_name, s_col, _) in enumerate(SCENES):
        if idx == scene_idx:
            part = f"{BOLD}{s_col}[{s_name}]{RESET} "
            vis_len += len(s_name) + 3
        else:
            part = f"{DIM}{s_col}{s_name}{RESET} "
            vis_len += len(s_name) + 1
        scene_parts.append(part)
    scene_parts.append(" " * max(0, 58 - vis_len))
    lines.append(f"{CYAN}│{RESET}{''.join(scene_parts)}{CYAN}│{RESET}")

    # Row 18: Footer (60 visible chars total)
    mode_msg = "Snapshot (--once)" if is_once else "Cycling Q & scenes"
    # "└─ " (3) + mode_msg + " " (1) + dashes + " Ctrl+C: exit ─┘" (16) = 60
    footer_pad = max(0, 60 - 3 - len(mode_msg) - 1 - 16)
    footer = (
        f"{CYAN}└─ {GRAY}{mode_msg}{CYAN} {'─' * footer_pad} "
        f"{GRAY}Ctrl+C: exit{CYAN} ─┘{RESET}"
    )
    lines.append(footer)

    return "\n".join(lines)


def run_animation(curves: dict[str, list[RateDistortionPoint]]) -> int:
    """Animate through quality levels and scenes until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    old_handler = signal.signal(signal.SIGINT, _handle_sigint)
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()

    scene_idx = 0
    q_idx = 0
    direction = 1

    try:
        while not stop:
            frame = render_frame(curves, scene_idx=scene_idx, q_idx=q_idx, is_once=False)
            sys.stdout.write("\x1b[H" + frame + "\n")
            sys.stdout.flush()
            time.sleep(0.35)

            q_idx += direction
            if q_idx >= len(QUALITY_LEVELS):
                q_idx = len(QUALITY_LEVELS) - 2
                direction = -1
            elif q_idx < 0:
                q_idx = 0
                direction = 1
                scene_idx = (scene_idx + 1) % len(SCENES)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(f"\x1b[?25h{RESET}\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Picture quality meter: PSNR vs compressed size."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)
    curves = build_curves()

    if args.once:
        sys.stdout.write(render_frame(curves, scene_idx=1, q_idx=3, is_once=True) + "\n")
        sys.stdout.flush()
        return 0

    return run_animation(curves)


if __name__ == "__main__":
    raise SystemExit(main())
