"""One in, many out: decode a video once and split into three sizes."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
CLIP_FRAMES = 24

DECODE_COST = 100
SCALE_COSTS = (2, 10, 8)  # 1080p copy, 720p downscale, 360p downscale
SIZES = ("1080p", " 720p", " 360p")

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
RED = "\x1b[31m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
WHITE = "\x1b[97m"


@dataclass(frozen=True)
class SimState:
    """Snapshot of both pipelines at a given frame."""

    frame: int
    total_frames: int
    clip: int
    old_decodes: int
    old_work: int
    new_decodes: int
    new_scales: int
    new_work: int

    @property
    def saved_work(self) -> int:
        return self.old_work - self.new_work

    @property
    def saved_pct(self) -> int:
        if self.old_work <= 0:
            return 0
        return round((self.saved_work / self.old_work) * 100)


def step_state(frame: int, total_frames: int = CLIP_FRAMES, clip: int = 1) -> SimState:
    """Compute deterministic work counts for a given frame in a clip."""
    if total_frames <= 0:
        raise ValueError("total_frames must be positive")
    if frame < 0 or frame > total_frames:
        raise ValueError(f"frame must be between 0 and {total_frames}")

    old_decodes = frame * len(SIZES)
    old_work = old_decodes * DECODE_COST

    new_decodes = frame
    new_scales = frame * len(SIZES)
    new_work = frame * (DECODE_COST + sum(SCALE_COSTS))

    return SimState(
        frame=frame,
        total_frames=total_frames,
        clip=clip,
        old_decodes=old_decodes,
        old_work=old_work,
        new_decodes=new_decodes,
        new_scales=new_scales,
        new_work=new_work,
    )


def visible_len(text: str) -> int:
    """Return display length of text excluding ANSI escape sequences."""
    return len(ANSI_RE.sub("", text))


def _c(code: str, text: str, use_color: bool) -> str:
    return f"{code}{text}{RESET}" if use_color else text


def _bar(ratio: float, width: int, fill: str, empty: str) -> str:
    clamped = max(0.0, min(1.0, ratio))
    filled = round(clamped * width)
    return (fill * filled) + (empty * (width - filled))


def _pad_line(line: str, width: int = WIDTH) -> str:
    vis = visible_len(line)
    if vis < width:
        return line + (" " * (width - vis))
    return line


def render_frame(state: SimState, use_color: bool = True) -> list[str]:
    """Render a 60x18 picture comparing 3x decode vs 1x decode + split."""
    f = state.frame
    tot = state.total_frames
    pct_done = f / tot

    # Animated packet glyphs along pipes
    pulse_chars = ("●", "◆", "○", "◈")
    p_old = pulse_chars[f % len(pulse_chars)] if f > 0 else "─"
    p_new = pulse_chars[(f + 1) % len(pulse_chars)] if f > 0 else "─"

    # Output frame previews grow/animate with progress
    out_bars = (
        _bar(pct_done, 6, "▓", "░"),
        _bar(pct_done, 4, "▓", "░"),
        _bar(pct_done, 2, "▓", "░"),
    )

    lines: list[str] = []

    # Row 1: Header
    title = _c(BOLD + CYAN, "◈ AI VIDEO LAB", use_color) + _c(
        WHITE, " · ONE IN, MANY OUT", use_color
    )
    counter = _c(DIM, f"Clip {state.clip} ", use_color) + _c(
        BOLD + WHITE, f"[{f:02d}/{tot:02d}]", use_color
    )
    gap = WIDTH - visible_len(title) - visible_len(counter) - 2
    lines.append(_pad_line(f" {title}{' ' * max(1, gap)}{counter} "))

    # Row 2: Old way header
    old_hdr = _c(BOLD + RED, "── 3x DECODE (OLD WAY) ", use_color)
    old_stat = _c(RED, f" Work: {state.old_work:,d} ops ──", use_color)
    fill_2 = "─" * max(1, WIDTH - visible_len(old_hdr) - visible_len(old_stat) - 2)
    lines.append(_pad_line(f" {old_hdr}{_c(DIM, fill_2, use_color)}{old_stat} "))

    # Rows 3-5: 3 separate decoders
    src = _c(YELLOW, "[▶MP4]", use_color)
    for idx, size in enumerate(SIZES):
        dec = _c(RED, f"[DECODE {size}]", use_color)
        pipe = _c(YELLOW, f"─{p_old}▶", use_color)
        stream = _c(RED, f"═{p_old}═▶", use_color)
        out = _c(WHITE, f"[{size}]", use_color)
        thumb = _c(RED, out_bars[idx], use_color)
        row = f" {src} {pipe} {dec} {stream} {out} {thumb}"
        lines.append(_pad_line(row))

    # Row 6: Old CPU bar
    cpu_old = _bar(1.0 if f > 0 else 0.0, 12, "█", "░")
    row6 = (
        f"            {_c(RED, '▲ 3x heavy decode!', use_color)}  "
        f"CPU: {_c(RED, cpu_old, use_color)} {_c(BOLD + RED, '100%', use_color)}"
    )
    lines.append(_pad_line(row6))

    # Row 7: Spacer
    lines.append(_pad_line(""))

    # Row 8: New way header
    new_hdr = _c(BOLD + GREEN, "── 1x DECODE + SPLIT (SMART) ", use_color)
    new_stat = _c(GREEN, f" Work: {state.new_work:,d} ops ──", use_color)
    fill_8 = "─" * max(1, WIDTH - visible_len(new_hdr) - visible_len(new_stat) - 2)
    lines.append(_pad_line(f" {new_hdr}{_c(DIM, fill_8, use_color)}{new_stat} "))

    # Rows 9-11: 1 decoder feeding 3 lightweight scalers
    split_colors = (GREEN, CYAN, BLUE)
    dec_once = _c(BOLD + GREEN, "[DECODE]", use_color)
    pad_left = " " * (visible_len(src) + visible_len(dec_once) + 5)

    for idx, size in enumerate(SIZES):
        sc_col = split_colors[idx]
        if idx == 0:
            prefix = f" {pad_left}╭─{p_new}▶ "
        elif idx == 1:
            prefix = f" {src} ─{p_new}▶ {dec_once}┼─{p_new}▶ "
        else:
            prefix = f" {pad_left}╰─{p_new}▶ "
        scaler = _c(sc_col, "[SCALE]", use_color)
        arrow = _c(sc_col, "─▶", use_color)
        out = _c(WHITE, f"[{size}]", use_color)
        thumb = _c(sc_col, out_bars[idx], use_color)
        lines.append(_pad_line(f"{prefix}{scaler} {arrow} {out} {thumb}"))

    # Row 12: New CPU bar
    cpu_new = _bar(0.40 if f > 0 else 0.0, 12, "█", "░")
    row12 = (
        f"            {_c(GREEN, '▲ 1x decode + split', use_color)} "
        f"CPU: {_c(GREEN, cpu_new, use_color)} {_c(BOLD + GREEN, ' 40%', use_color)}"
    )
    lines.append(_pad_line(row12))

    # Row 13: Divider
    lines.append(_pad_line(" " + _c(DIM, "─" * (WIDTH - 2), use_color) + " "))

    # Row 14: Work summary header
    lines.append(_pad_line(f" {_c(BOLD + WHITE, f'WORK COUNTED ({f} frames):', use_color)}"))

    # Row 15: Old work bar
    max_work = max(1, tot * len(SIZES) * DECODE_COST)
    bar_old = _bar(state.old_work / max_work, 26, "█", "░")
    lines.append(
        _pad_line(
            f"  3x Decode : {_c(RED, bar_old, use_color)} "
            f"{_c(BOLD + RED, f'{state.old_work:5,d} ops', use_color)}"
        )
    )

    # Row 16: New work bar
    bar_new = _bar(state.new_work / max_work, 26, "█", "░")
    pct_str = f"(-{state.saved_pct}%)" if state.old_work else "(  0%)"
    lines.append(
        _pad_line(
            f"  1x + Split: {_c(GREEN, bar_new, use_color)} "
            f"{_c(BOLD + GREEN, f'{state.new_work:5,d} ops', use_color)} "
            f"{_c(CYAN, pct_str, use_color)}"
        )
    )

    # Row 17: Savings summary
    ratio = (state.old_work / state.new_work) if state.new_work else 0.0
    summary = (
        f"  {_c(BOLD + YELLOW, f'Saved {state.saved_work:,d} ops!', use_color)} "
        f"Same 3 sizes, {_c(BOLD + CYAN, f'{ratio:.1f}x', use_color)} less work."
    )
    lines.append(_pad_line(summary))

    # Row 18: Footer
    footer = (
        f" {_c(DIM, '[Ctrl+C] quit', use_color)} · "
        f"Decodes: {_c(RED, str(state.old_decodes), use_color)} vs "
        f"{_c(GREEN, str(state.new_decodes), use_color)} · "
        f"Scales: {state.new_scales}"
    )
    lines.append(_pad_line(footer))

    return lines[:HEIGHT]


def run_once(use_color: bool = True) -> None:
    """Print one finished picture and exit."""
    state = step_state(CLIP_FRAMES, total_frames=CLIP_FRAMES, clip=1)
    frame_lines = render_frame(state, use_color=use_color)
    sys.stdout.write("\n".join(frame_lines) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 8.0) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    delay = 1.0 / max(1.0, fps)
    clip = 1

    try:
        sys.stdout.write("\x1b[?25l\x1b[2J\x1b[H")
        sys.stdout.flush()
        while not stop:
            for frame in range(0, CLIP_FRAMES + 1):
                if stop:
                    break
                state = step_state(frame, total_frames=CLIP_FRAMES, clip=clip)
                lines = render_frame(state, use_color=True)
                sys.stdout.write("\x1b[H" + "\n".join(lines))
                sys.stdout.flush()
                time.sleep(delay * (6 if frame == CLIP_FRAMES else 1))
            clip += 1
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="One in, many out: compare 3x video decode vs 1x decode + 3x split."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color output.",
    )
    args = parser.parse_args(argv)

    if args.once:
        run_once(use_color=not args.no_color)
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
