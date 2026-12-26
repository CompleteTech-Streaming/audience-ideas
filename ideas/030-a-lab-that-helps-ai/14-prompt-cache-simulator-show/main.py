#!/usr/bin/env python3
"""Prompt Cache Simulator for the Video AI Lab.

Demonstrates how much of a prompt is reused from the KV cache when its
beginning stays the same, and how a single changed word early in the
prompt breaks reuse for everything that follows.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI escape codes
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
RED = "\x1b[31m"
BRIGHT_RED = "\x1b[91m"
BG_RED = "\x1b[41;97;1m"
WHITE = "\x1b[97m"
GRAY = "\x1b[90m"

CLEAR_HOME = "\x1b[2J\x1b[H"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"


@dataclass(frozen=True)
class Scenario:
    """One prompt-caching comparison scenario."""

    name: str
    baseline: tuple[str, ...]
    same_prefix: tuple[str, ...]
    broken_prefix: tuple[str, ...]


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        name="Frame Q&A",
        baseline=("SYS:", "Watch", "video", "clip", "01", "and", "find", "cats"),
        same_prefix=("SYS:", "Watch", "video", "clip", "01", "and", "spot", "dogs"),
        broken_prefix=("SYS:", "Study", "video", "clip", "01", "and", "spot", "dogs"),
    ),
    Scenario(
        name="Motion Check",
        baseline=("LAB:", "Track", "red", "ball", "in", "frame", "set", "A"),
        same_prefix=("LAB:", "Track", "red", "ball", "in", "frame", "set", "B"),
        broken_prefix=("LAB:", "Track", "blue", "ball", "in", "frame", "set", "B"),
    ),
    Scenario(
        name="Scene Caption",
        baseline=("AI:", "Scan", "clip", "audio", "and", "list", "3", "events"),
        same_prefix=("AI:", "Scan", "clip", "audio", "and", "name", "2", "sounds"),
        broken_prefix=("AI:", "Read", "clip", "audio", "and", "name", "2", "sounds"),
    ),
)


def classify_tokens(
    baseline: tuple[str, ...], candidate: tuple[str, ...]
) -> tuple[list[str], int]:
    """Classify each token in candidate relative to baseline.

    Returns (statuses, first_diff_index) where each status is one of:
    - "hit": matches baseline and no earlier token differed
    - "changed": first token that differs from baseline
    - "broken": follows a changed token (cache invalidated)
    - "new": extends beyond baseline after a full prefix match (not used when equal len)
    """
    statuses: list[str] = []
    first_diff = -1
    for idx, tok in enumerate(candidate):
        if first_diff == -1:
            if idx < len(baseline) and tok == baseline[idx]:
                statuses.append("hit")
            else:
                first_diff = idx
                # If the difference is near the end after a long shared prefix,
                # treat it as normal new tail tokens unless there are tokens after it
                # that would otherwise have matched baseline.
                has_later_match = any(
                    j < len(baseline) and candidate[j] == baseline[j]
                    for j in range(idx + 1, len(candidate))
                )
                statuses.append("changed" if has_later_match else "new")
        else:
            if statuses[first_diff] == "new":
                statuses.append("new")
            else:
                statuses.append("broken")
    return statuses, first_diff


def compute_reuse_stats(statuses: list[str]) -> tuple[int, int, int]:
    """Return (hits, misses, reuse_percent)."""
    total = len(statuses)
    if total == 0:
        return 0, 0, 0
    hits = sum(1 for s in statuses if s == "hit")
    misses = total - hits
    pct = round((hits * 100) / total)
    return hits, misses, pct


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text for visible-width measurement."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "\x1b" and i + 1 < n and text[i + 1] == "[":
            j = i + 2
            while j < n and text[j] != "m":
                j += 1
            i = j + 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def box_line(content: str, inner_width: int = WIDTH - 2) -> str:
    """Wrap content in vertical box borders padded to exact visible width."""
    vis_len = len(strip_ansi(content))
    pad = max(0, inner_width - vis_len)
    return f"{GRAY}│{RESET}{content}{' ' * pad}{GRAY}│{RESET}"


def section_header(left_label: str, right_label: str = "") -> str:
    """Build a 60-col horizontal divider with optional left and right labels."""
    inner = WIDTH - 2
    left = f"─ {left_label} " if left_label else ""
    right = f" {right_label} ─" if right_label else ""
    fill_len = inner - len(strip_ansi(left)) - len(strip_ansi(right))
    if fill_len < 0:
        fill_len = 0
    return (
        f"{GRAY}├{RESET}{left}{GRAY}{'─' * fill_len}{RESET}{right}{GRAY}┤{RESET}"
    )


def format_tokens(
    tokens: tuple[str, ...],
    statuses: list[str] | None = None,
    reveal_count: int | None = None,
    base_color: str = WHITE,
) -> str:
    """Render a sequence of prompt tokens with status colors within 56 chars."""
    parts: list[str] = []
    limit = len(tokens) if reveal_count is None else min(reveal_count, len(tokens))
    for idx, tok in enumerate(tokens):
        if idx >= limit:
            parts.append(f"{GRAY}{tok}{RESET}")
            continue
        if statuses is None:
            parts.append(f"{base_color}{tok}{RESET}")
        else:
            st = statuses[idx]
            if st == "hit":
                parts.append(f"{BRIGHT_GREEN}{tok}{RESET}")
            elif st == "new":
                parts.append(f"{BRIGHT_CYAN}{tok}{RESET}")
            elif st == "changed":
                parts.append(f"{BG_RED}{tok}{RESET}")
            else:  # broken
                parts.append(f"{RED}{tok}{RESET}")
    return " ".join(parts)


def make_pointer_line(
    tokens: tuple[str, ...], diff_idx: int, active: bool
) -> str:
    """Build a pointer line pointing at the changed token."""
    if not active or diff_idx < 0 or diff_idx >= len(tokens):
        return f" {DIM}Waiting to scan...{RESET}"
    offset = 1
    for i in range(diff_idx):
        offset += len(tokens[i]) + 1
    # Place caret under the changed token
    caret_pos = offset + max(0, len(tokens[diff_idx]) // 2)
    msg = "▲ edit here breaks all tokens after it!"
    line = " " * caret_pos + msg
    if len(line) > WIDTH - 2:
        line = " " * max(0, offset) + "▲ edit breaks rest!"
    return f"{BRIGHT_RED}{line[: WIDTH - 2]}{RESET}"


def make_bar(hits: int, total: int, width: int = 24, active_color: str = BRIGHT_GREEN) -> str:
    """Render a progress bar of cached vs uncached tokens."""
    if total <= 0:
        filled = 0
    else:
        filled = round((hits * width) / total)
    filled = max(0, min(width, filled))
    empty = width - filled
    return f"{active_color}{'█' * filled}{GRAY}{'░' * empty}{RESET}"


def render_frame(
    scenario: Scenario,
    scan_a: int | None = None,
    scan_b: int | None = None,
    tick: int = 0,
) -> list[str]:
    """Render a complete 60x18 frame as a list of 18 lines."""
    statuses_a, _ = classify_tokens(scenario.baseline, scenario.same_prefix)
    statuses_b, diff_b = classify_tokens(scenario.baseline, scenario.broken_prefix)

    n_a = len(scenario.same_prefix) if scan_a is None else min(scan_a, len(scenario.same_prefix))
    n_b = len(scenario.broken_prefix) if scan_b is None else min(scan_b, len(scenario.broken_prefix))

    hits_a, misses_a, pct_a = compute_reuse_stats(statuses_a[:n_a] if n_a > 0 else [])
    if n_a < len(scenario.same_prefix) and n_a > 0:
        # Show percentage relative to full prompt during scan
        pct_a = round((hits_a * 100) / len(scenario.same_prefix))
    hits_b, misses_b, pct_b = compute_reuse_stats(statuses_b[:n_b] if n_b > 0 else [])
    if n_b < len(scenario.broken_prefix) and n_b > 0:
        pct_b = round((hits_b * 100) / len(scenario.broken_prefix))

    lat_a = 12 + misses_a * 14
    lat_b = 12 + misses_b * 14

    top_title = f"─ {BOLD}{BRIGHT_CYAN}VIDEO LAB: PROMPT CACHE{RESET} · {WHITE}{scenario.name}{RESET} "
    top_fill = (WIDTH - 2) - len(strip_ansi(top_title))
    top_border = f"{GRAY}┌{RESET}{top_title}{GRAY}{'─' * max(0, top_fill)}┐{RESET}"

    row_sub = box_line(
        f" {DIM}Same start = KV cache hit. Early edit = cache broken.{RESET}"
    )

    sep_base = section_header(f"{WHITE}BASELINE PROMPT (cached){RESET}")
    row_base = box_line(" " + format_tokens(scenario.baseline, base_color=WHITE))

    pct_a_str = f"{BRIGHT_GREEN}{pct_a:3d}% CACHED{RESET}"
    sep_a = section_header(f"{BRIGHT_CYAN}RUN A: SAME START{RESET}", pct_a_str)
    row_a_tok = box_line(" " + format_tokens(scenario.same_prefix, statuses_a, n_a))
    bar_a = make_bar(hits_a, len(scenario.same_prefix), width=22, active_color=BRIGHT_GREEN)
    row_a_bar = box_line(
        f" Reuse [{bar_a}] {BRIGHT_GREEN}{hits_a} hit{RESET} · {BRIGHT_CYAN}{misses_a} new {RESET} · {lat_a:3d}ms"
    )

    pct_b_color = BRIGHT_RED if n_b > diff_b else BRIGHT_YELLOW
    pct_b_str = f"{pct_b_color}{pct_b:3d}% CACHED{RESET}"
    sep_b = section_header(f"{BRIGHT_YELLOW}RUN B: 1 WORD CHANGED{RESET}", pct_b_str)
    row_b_tok = box_line(" " + format_tokens(scenario.broken_prefix, statuses_b, n_b))
    row_b_ptr = box_line(make_pointer_line(scenario.broken_prefix, diff_b, n_b > diff_b))
    bar_b = make_bar(hits_b, len(scenario.broken_prefix), width=22, active_color=BRIGHT_YELLOW)
    row_b_bar = box_line(
        f" Reuse [{bar_b}] {BRIGHT_GREEN}{hits_b} hit{RESET} · {BRIGHT_RED}{misses_b} miss{RESET} · {lat_b:3d}ms"
    )

    sep_sum = section_header(f"{WHITE}LAB SUMMARY{RESET}")
    lost_tokens = max(0, hits_a - hits_b)
    row_sum_a = box_line(
        f" {BRIGHT_GREEN}Run A:{RESET} Fast! Reused {hits_a}/{len(scenario.same_prefix)} tokens from prefix cache"
    )
    row_sum_b = box_line(
        f" {BRIGHT_RED}Run B:{RESET} Slow! 1 edit lost {lost_tokens} prefix hits after it"
    )
    row_tip = box_line(
        f" {BRIGHT_CYAN}Tip:{RESET} Keep changing words at the END of your prompt!"
    )

    sep_foot = f"{GRAY}├{'─' * (WIDTH - 2)}┤{RESET}"
    spinner = "|/-\\"[tick % 4] if scan_a is not None else "*"
    row_legend = box_line(
        f" {BRIGHT_GREEN}■ Hit{RESET}  {BRIGHT_CYAN}■ New{RESET}  {BRIGHT_RED}■ Broken{RESET}   [{spinner}] Ctrl+C quit"
    )
    bot_border = f"{GRAY}└{'─' * (WIDTH - 2)}┘{RESET}"

    lines = [
        top_border,
        row_sub,
        sep_base,
        row_base,
        sep_a,
        row_a_tok,
        row_a_bar,
        sep_b,
        row_b_tok,
        row_b_ptr,
        row_b_bar,
        sep_sum,
        row_sum_a,
        row_sum_b,
        row_tip,
        sep_foot,
        row_legend,
        bot_border,
    ]
    assert len(lines) == HEIGHT, f"Expected {HEIGHT} lines, got {len(lines)}"
    return lines


def print_once() -> None:
    """Print one finished frame and exit."""
    lines = render_frame(SCENARIOS[0], scan_a=None, scan_b=None, tick=0)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the looping terminal animation until Ctrl+C."""
    sys.stdout.write(HIDE_CURSOR + CLEAR_HOME)
    sys.stdout.flush()
    tick = 0
    scenario_idx = 0
    try:
        while True:
            sc = SCENARIOS[scenario_idx]
            n_toks = len(sc.same_prefix)
            # Phase 1: scan Run A token by token
            for step in range(1, n_toks + 1):
                frame = render_frame(sc, scan_a=step, scan_b=0, tick=tick)
                sys.stdout.write("\x1b[H" + "\n".join(frame))
                sys.stdout.flush()
                tick += 1
                time.sleep(0.18)
            # Phase 2: scan Run B token by token
            for step in range(1, n_toks + 1):
                frame = render_frame(sc, scan_a=n_toks, scan_b=step, tick=tick)
                sys.stdout.write("\x1b[H" + "\n".join(frame))
                sys.stdout.flush()
                tick += 1
                time.sleep(0.22)
            # Phase 3: pause on completed comparison
            for _ in range(12):
                frame = render_frame(sc, scan_a=n_toks, scan_b=n_toks, tick=tick)
                sys.stdout.write("\x1b[H" + "\n".join(frame))
                sys.stdout.flush()
                tick += 1
                time.sleep(0.20)
            scenario_idx = (scenario_idx + 1) % len(SCENARIOS)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the prompt cache simulator."""
    parser = argparse.ArgumentParser(
        description="Simulate prompt prefix caching in a 60x18 terminal."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished color frame and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        print_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
