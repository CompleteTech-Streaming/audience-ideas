"""Seek simulator: visualize how many frames a decoder must read to reach one frame."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18
INNER_WIDTH = WIDTH - 2
GOP_SIZES = (1, 4, 30, 250)
MAX_FRAME = 255
DEFAULT_TARGET = 247
DEMO_TARGETS = (247, 145, 89, 211, 37)

# ANSI escape codes
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
GREEN = "\x1b[92m"
YELLOW = "\x1b[93m"
ORANGE = "\x1b[33m"
RED = "\x1b[91m"
MAGENTA = "\x1b[95m"
WHITE = "\x1b[97m"
GRAY = "\x1b[90m"

HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CURSOR_HOME = "\x1b[H"
CLEAR_SCREEN = "\x1b[2J\x1b[H"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


@dataclass(frozen=True)
class SeekPlan:
    """Result of planning a seek to a target frame for a given keyframe interval."""

    gop: int
    target: int
    keyframe: int
    frames_to_read: int

    @property
    def delta_frames(self) -> int:
        return self.frames_to_read - 1


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return the visible character width of text without ANSI codes."""
    return len(strip_ansi(text))


def pad_ansi(text: str, width: int) -> str:
    """Pad text on the right with spaces to reach visible width."""
    diff = width - visible_len(text)
    if diff > 0:
        return text + (" " * diff)
    return text


def compute_seek_plan(target: int, gop: int) -> SeekPlan:
    """Compute the nearest preceding keyframe and total frames decoded to reach target."""
    if target < 0:
        raise ValueError(f"target frame must be non-negative, got {target}")
    if gop < 1:
        raise ValueError(f"gop size must be >= 1, got {gop}")
    keyframe = (target // gop) * gop
    frames_to_read = (target - keyframe) + 1
    return SeekPlan(
        gop=gop,
        target=target,
        keyframe=keyframe,
        frames_to_read=frames_to_read,
    )


def gop_color(gop: int) -> str:
    """Return the ANSI color associated with a keyframe interval."""
    return {
        1: GREEN,
        4: BRIGHT_CYAN,
        30: YELLOW,
        250: RED,
    }.get(gop, WHITE)


def render_bar(decoded: int, total: int, max_scale: int, bar_width: int, color: str) -> str:
    """Render a proportional progress bar with sub-character precision."""
    if bar_width < 3:
        raise ValueError("bar_width must be >= 3")
    if decoded <= 0:
        return f"{GRAY}{'·' * bar_width}{RESET}"

    # 10 frames per cell when max_scale=250 and bar_width=25.
    # Use partial blocks so 1, 4, and 8 frames are visually distinct.
    exact_cells = min(float(bar_width), (decoded / max(1, max_scale)) * bar_width)
    full_cells = int(exact_cells)
    frac = exact_cells - full_cells

    done = decoded >= total
    if not done:
        filled = max(1, round(exact_cells))
        if filled >= bar_width:
            filled = bar_width - 1
        body = "▓" * max(0, filled - 1)
        rem = bar_width - filled
        return f"{color}{body}{WHITE}{BOLD}▶{RESET}{GRAY}{'·' * rem}{RESET}"

    partials = ("▏", "▎", "▍", "▌", "▋", "▊", "▉")
    if full_cells == 0:
        idx = min(len(partials) - 1, max(0, int(frac * len(partials))))
        bar_str = partials[idx]
        used = 1
    elif frac >= 0.125 and full_cells < bar_width:
        idx = min(len(partials) - 1, int(frac * len(partials)))
        bar_str = ("█" * full_cells) + partials[idx]
        used = full_cells + 1
    else:
        used = max(1, full_cells)
        bar_str = "█" * used

    rem = bar_width - used
    return f"{color}{bar_str}{RESET}{GRAY}{'·' * rem}{RESET}"


def render_timeline(target: int, width: int = 56) -> str:
    """Render a compact 0..255 video timeline showing 250-frame keyframe and target."""
    # 56 chars: "0 " + 50-char track + " 255"
    track_len = width - 6
    pos_t = min(track_len - 1, max(0, round((target / MAX_FRAME) * (track_len - 1))))
    pos_k250 = min(track_len - 1, max(0, round((((target // 250) * 250) / MAX_FRAME) * (track_len - 1))))

    chars: list[str] = []
    for i in range(track_len):
        if i == pos_t and i == pos_k250:
            chars.append(f"{GREEN}{BOLD}K{RESET}")
        elif i == pos_t:
            chars.append(f"{MAGENTA}{BOLD}T{RESET}")
        elif i == pos_k250:
            chars.append(f"{GREEN}{BOLD}K{RESET}")
        elif pos_k250 < i < pos_t:
            chars.append(f"{RED}─{RESET}")
        elif i % 6 == 0:
            chars.append(f"{GRAY}┆{RESET}")
        else:
            chars.append(f"{GRAY}·{RESET}")
    return f"{GRAY}0 {RESET}{''.join(chars)}{GRAY} {MAX_FRAME}{RESET}"


def render_frame(
    target: int,
    progress: dict[int, int] | None = None,
    tick: int = 0,
) -> list[str]:
    """Render one complete 60x18 frame as a list of 18 lines."""
    plans = [compute_seek_plan(target, gop) for gop in GOP_SIZES]
    if progress is None:
        progress = {p.gop: p.frames_to_read for p in plans}

    lines: list[str] = []
    # 1. Top border (60 chars)
    lines.append(f"{CYAN}┌{'─' * INNER_WIDTH}┐{RESET}")

    # 2. Title bar
    title_left = f" {BOLD}{BRIGHT_CYAN}SEEK SIMULATOR{RESET} {GRAY}·{RESET} {WHITE}AI Video Decoder{RESET}"
    title_right = f"{MAGENTA}{BOLD}Target: #{target:<3d}{RESET} "
    gap = INNER_WIDTH - visible_len(title_left) - visible_len(title_right)
    lines.append(f"{CYAN}│{RESET}{title_left}{' ' * max(1, gap)}{title_right}{CYAN}│{RESET}")

    # 3. Divider
    lines.append(f"{CYAN}├{'─' * INNER_WIDTH}┤{RESET}")

    # 4-5. Explanation + timeline
    explain = f" {WHITE}Seek to {MAGENTA}#{target}{WHITE}: jump to keyframe {GREEN}[K]{WHITE}, decode to {MAGENTA}[T]{WHITE}.{RESET}"
    lines.append(f"{CYAN}│{RESET}{pad_ansi(explain, INNER_WIDTH)}{CYAN}│{RESET}")
    tl = f" {render_timeline(target, INNER_WIDTH - 2)} "
    lines.append(f"{CYAN}│{RESET}{pad_ansi(tl, INNER_WIDTH)}{CYAN}│{RESET}")

    # 6-8. Table header
    # Cols: 6 | 6 | 6 | 27 | 9 -> 6+1+6+1+6+1+27+1+9 = 58 inner + 2 outer = 60
    lines.append(f"{CYAN}├──────┬──────┬──────┬───────────────────────────┬─────────┤{RESET}")
    hdr = (
        f"{CYAN}│{RESET}{BOLD}{WHITE} GOP  {RESET}"
        f"{CYAN}│{RESET}{BOLD}{WHITE} Key@ {RESET}"
        f"{CYAN}│{RESET}{BOLD}{WHITE} Read {RESET}"
        f"{CYAN}│{RESET}{BOLD}{WHITE} Frames Decoded (of 250)   {RESET}"
        f"{CYAN}│{RESET}{BOLD}{WHITE} Status  {RESET}{CYAN}│{RESET}"
    )
    lines.append(hdr)
    lines.append(f"{CYAN}├──────┼──────┼──────┼───────────────────────────┼─────────┤{RESET}")

    # 9-12. GOP rows
    spinner = "|/-\\"[tick % 4]
    for plan in plans:
        color = gop_color(plan.gop)
        decoded = min(plan.frames_to_read, max(0, progress.get(plan.gop, plan.frames_to_read)))
        done = decoded >= plan.frames_to_read

        gop_cell = f" {color}{BOLD}{plan.gop:>3d}{RESET}  "
        key_tag = f"#{plan.keyframe}"
        key_cell = f" {GREEN}{key_tag:>4s}{RESET} "
        read_cell = f" {WHITE}{BOLD}{decoded:>3d}{RESET}  "
        bar = render_bar(decoded, plan.frames_to_read, 250, 25, color)
        bar_cell = f" {bar} "

        if done:
            status_cell = f" {color}{BOLD}{plan.frames_to_read:>3d}x ✓ {RESET} "
        else:
            status_cell = f" {YELLOW}{spinner} {decoded:>3d}  {RESET} "

        row = (
            f"{CYAN}│{RESET}{gop_cell}"
            f"{CYAN}│{RESET}{key_cell}"
            f"{CYAN}│{RESET}{read_cell}"
            f"{CYAN}│{RESET}{bar_cell}"
            f"{CYAN}│{RESET}{status_cell}{CYAN}│{RESET}"
        )
        lines.append(row)

    # 13. Table bottom
    lines.append(f"{CYAN}├──────┴──────┴──────┴───────────────────────────┴─────────┤{RESET}")

    # 14-16. AI insight section
    best = plans[0].frames_to_read
    worst = plans[-1].frames_to_read
    ratio = worst // max(1, best)
    batch_worst = worst * 16

    insight_hdr = f" {BOLD}{YELLOW}AI Lab Takeaway:{RESET} {WHITE}16-frame training batch at this offset{RESET}"
    lines.append(f"{CYAN}│{RESET}{pad_ansi(insight_hdr, INNER_WIDTH)}{CYAN}│{RESET}")

    line_fast = (
        f"  {GREEN}GOP   1:{RESET} {WHITE}{best * 16:>4d} reads{RESET}  "
        f"{GREEN}▏{RESET} {GRAY}(instant random access){RESET}"
    )
    lines.append(f"{CYAN}│{RESET}{pad_ansi(line_fast, INNER_WIDTH)}{CYAN}│{RESET}")

    line_slow = (
        f"  {RED}GOP 250:{RESET} {WHITE}{batch_worst:>4d} reads{RESET}  "
        f"{RED}{'█' * 10}{RESET} {GRAY}({ratio}x decoder work!){RESET}"
    )
    lines.append(f"{CYAN}│{RESET}{pad_ansi(line_slow, INNER_WIDTH)}{CYAN}│{RESET}")

    # 17. Legend / footer
    footer = f" {GREEN}[K]{RESET}{GRAY} Keyframe  {MAGENTA}[T]{RESET}{GRAY} Target  {WHITE}[█]{RESET}{GRAY} Read  Ctrl+C quit{RESET}"
    lines.append(f"{CYAN}│{RESET}{pad_ansi(footer, INNER_WIDTH)}{CYAN}│{RESET}")

    # 18. Bottom border
    lines.append(f"{CYAN}└{'─' * INNER_WIDTH}┘{RESET}")
    return lines


def run_once(target: int = DEFAULT_TARGET) -> str:
    """Render and return the finished --once picture."""
    lines = render_frame(target=target, progress=None, tick=0)
    return "\n".join(lines)


def run_animation(step_delay: float = 0.06, hold_ticks: int = 28) -> None:
    """Run the interactive terminal animation until Ctrl+C."""
    target_idx = 0
    tick = 0

    def handle_sigint(_signum: int, _frame: object) -> None:
        raise KeyboardInterrupt

    old_handler = signal.signal(signal.SIGINT, handle_sigint)
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()

    try:
        while True:
            target = DEMO_TARGETS[target_idx % len(DEMO_TARGETS)]
            plans = {gop: compute_seek_plan(target, gop) for gop in GOP_SIZES}
            progress = {gop: 0 for gop in GOP_SIZES}

            # Animate decoders stepping from their keyframe to target
            while any(progress[g] < plans[g].frames_to_read for g in GOP_SIZES):
                for gop in GOP_SIZES:
                    total = plans[gop].frames_to_read
                    if progress[gop] < total:
                        # Step faster for large GOPs so animation stays snappy (~2s per cycle)
                        step = 1 if total <= 8 else max(2, total // 24)
                        progress[gop] = min(total, progress[gop] + step)
                frame = "\n".join(render_frame(target, progress, tick))
                sys.stdout.write(CURSOR_HOME + frame)
                sys.stdout.flush()
                tick += 1
                time.sleep(step_delay)

            # Hold finished frame so audience can compare results
            for _ in range(hold_ticks):
                frame = "\n".join(render_frame(target, progress, tick))
                sys.stdout.write(CURSOR_HOME + frame)
                sys.stdout.flush()
                tick += 1
                time.sleep(step_delay)

            target_idx += 1
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(f"{RESET}{SHOW_CURSOR}\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Seek simulator: show frames decoded per seek for GOP 1, 4, 30, 250."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 frame in colour and exit.",
    )
    parser.add_argument(
        "--target",
        type=int,
        default=DEFAULT_TARGET,
        help=f"Target frame number for --once (0-{MAX_FRAME}, default {DEFAULT_TARGET}).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the seek simulator."""
    args = parse_args(argv)
    if args.target < 0 or args.target > MAX_FRAME:
        print(f"Error: --target must be between 0 and {MAX_FRAME}", file=sys.stderr)
        return 2
    if args.once:
        print(run_once(target=args.target))
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
