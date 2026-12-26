"""Fair race: compare two AI video methods in alternating order.

Runs repeated rounds with alternating execution order (A->B, then B->A),
computes paired timing differences and noise (2 * standard error), and
refuses to declare a winner when the timing is too noisy.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import random
import re
import signal
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18

# ANSI color codes (standard 16-color palette for broad terminal compatibility)
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
BLUE = "\x1b[34m"
BRIGHT_BLUE = "\x1b[94m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
RED = "\x1b[31m"
BRIGHT_RED = "\x1b[91m"
MAGENTA = "\x1b[35m"
WHITE = "\x1b[97m"
GRAY = "\x1b[90m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

METHOD_A = "FlowScan"
METHOD_B = "ClipGrid"


@dataclass(frozen=True)
class RoundResult:
    """Timing outcome for one alternating-order race round."""

    round_num: int
    order: str  # "A -> B" or "B -> A"
    time_a_ms: float
    time_b_ms: float

    @property
    def diff_ms(self) -> float:
        """Paired difference (B - A): positive means A was faster."""
        return self.time_b_ms - self.time_a_ms


@dataclass(frozen=True)
class RaceEvaluation:
    """Statistical summary and verdict for a completed or partial race."""

    rounds: int
    mean_a_ms: float
    mean_b_ms: float
    mean_diff_ms: float  # mean(B - A)
    noise_margin_ms: float  # 2 * SE of paired differences
    winner: str | None  # "A", "B", or None when too noisy
    reason: str


def visible_len(text: str) -> int:
    """Return display length of text excluding ANSI escape sequences."""
    return len(ANSI_RE.sub("", text))


def pad_ansi(text: str, width: int) -> str:
    """Pad or truncate text (preserving ANSI codes if fitting) to exact width."""
    vlen = visible_len(text)
    if vlen < width:
        return text + " " * (width - vlen)
    if vlen == width:
        return text
    # Truncate visible characters while keeping reset at end
    out: list[str] = []
    count = 0
    i = 0
    while i < len(text) and count < width:
        if text[i] == "\x1b":
            m = ANSI_RE.match(text, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                continue
        out.append(text[i])
        count += 1
        i += 1
    out.append(RESET)
    return "".join(out)


def round_order(round_num: int) -> str:
    """Return alternating execution order for 1-based round_num."""
    if round_num < 1:
        raise ValueError("round_num must be >= 1")
    return "A -> B" if round_num % 2 == 1 else "B -> A"


def evaluate_race(results: Sequence[RoundResult]) -> RaceEvaluation:
    """Evaluate race results and refuse a winner if timing is too noisy.

    Uses paired differences d_i = time_b_ms - time_a_ms across rounds.
    A winner is declared only when |mean(d)| > 2 * SE(d) and rounds >= 2.
    """
    n = len(results)
    if n == 0:
        return RaceEvaluation(
            rounds=0,
            mean_a_ms=0.0,
            mean_b_ms=0.0,
            mean_diff_ms=0.0,
            noise_margin_ms=0.0,
            winner=None,
            reason="waiting for rounds",
        )

    mean_a = sum(r.time_a_ms for r in results) / n
    mean_b = sum(r.time_b_ms for r in results) / n
    diffs = [r.diff_ms for r in results]
    mean_diff = sum(diffs) / n

    if n < 2:
        return RaceEvaluation(
            rounds=n,
            mean_a_ms=mean_a,
            mean_b_ms=mean_b,
            mean_diff_ms=mean_diff,
            noise_margin_ms=0.0,
            winner=None,
            reason="need >= 2 alternating rounds",
        )

    variance = sum((d - mean_diff) ** 2 for d in diffs) / (n - 1)
    stdev = math.sqrt(variance)
    se = stdev / math.sqrt(n)
    margin = 2.0 * se

    if abs(mean_diff) <= margin or math.isclose(mean_diff, 0.0, abs_tol=1e-9):
        return RaceEvaluation(
            rounds=n,
            mean_a_ms=mean_a,
            mean_b_ms=mean_b,
            mean_diff_ms=mean_diff,
            noise_margin_ms=margin,
            winner=None,
            reason="|diff| <= 2*SE (timing too noisy)",
        )

    winner = "A" if mean_diff > 0 else "B"
    return RaceEvaluation(
        rounds=n,
        mean_a_ms=mean_a,
        mean_b_ms=mean_b,
        mean_diff_ms=mean_diff,
        noise_margin_ms=margin,
        winner=winner,
        reason=f"|diff| > 2*SE (clear {abs(mean_diff):.1f} ms lead)",
    )


def generate_round_timing(
    round_num: int,
    rng: random.Random,
    *,
    noisy: bool = True,
) -> RoundResult:
    """Generate made-up video-lab timings for one alternating-order round.

    When noisy=True, includes realistic jitter + warm-up/cache order effect
    so the lead swings back and forth and a fair race refuses a winner.
    When noisy=False, Method B has a consistent speed advantage.
    """
    order = round_order(round_num)
    if noisy:
        # First method in the pair pays a cold-cache penalty, plus random jitter
        cold_penalty_a = 4.5 if order == "A -> B" else 0.0
        cold_penalty_b = 4.5 if order == "B -> A" else 0.0
        time_a = 40.5 + cold_penalty_a + rng.uniform(-2.2, 2.8)
        time_b = 40.0 + cold_penalty_b + rng.uniform(-2.2, 2.8)
    else:
        cold_penalty_a = 0.8 if order == "A -> B" else 0.0
        cold_penalty_b = 0.8 if order == "B -> A" else 0.0
        time_a = 44.5 + cold_penalty_a + rng.uniform(-1.0, 1.0)
        time_b = 37.5 + cold_penalty_b + rng.uniform(-1.0, 1.0)

    return RoundResult(
        round_num=round_num,
        order=order,
        time_a_ms=round(max(10.0, time_a), 1),
        time_b_ms=round(max(10.0, time_b), 1),
    )


def default_noisy_race(total_rounds: int = 6) -> list[RoundResult]:
    """Return a deterministic 6-round noisy race for --once output."""
    rng = random.Random(20261226)
    return [
        generate_round_timing(i, rng, noisy=True)
        for i in range(1, total_rounds + 1)
    ]


def _bar(ms: float, max_ms: float = 55.0, width: int = 9) -> str:
    """Render a compact horizontal bar for timing in ms."""
    ratio = min(1.0, max(0.0, ms / max_ms))
    filled = max(1, round(ratio * width))
    return "█" * filled + "░" * (width - filled)


def _ci_meter(mean_diff: float, margin: float, width: int = 19) -> str:
    """Render a centered confidence-interval meter for diff +/- margin.

    Center '|' is 0 ms. If the error band overlaps 0, highlight in yellow/red.
    """
    scale = 12.0  # +/- 12 ms full span
    mid = width // 2

    def to_idx(val: float) -> int:
        pos = mid + round((val / scale) * mid)
        return max(0, min(width - 1, pos))

    lo_idx = to_idx(mean_diff - margin)
    hi_idx = to_idx(mean_diff + margin)
    pt_idx = to_idx(mean_diff)

    chars = ["─"] * width
    for i in range(lo_idx, hi_idx + 1):
        chars[i] = "="
    chars[mid] = "|"
    chars[pt_idx] = "●"

    overlaps_zero = lo_idx <= mid <= hi_idx
    color = BRIGHT_YELLOW if overlaps_zero else BRIGHT_GREEN
    return f"{GRAY}[{RESET}{color}{''.join(chars)}{RESET}{GRAY}]{RESET}"


def _box_line(inner: str, border_color: str = CYAN) -> str:
    """Wrap 58 visible chars of inner content with left/right box borders."""
    padded = pad_ansi(inner, WIDTH - 2)
    return f"{border_color}│{RESET}{padded}{border_color}│{RESET}"


def render_frame(
    results: Sequence[RoundResult],
    total_rounds: int = 6,
    *,
    active_round: int | None = None,
    active_stage: int = 0,
    scenario_label: str = "A/B",
) -> list[str]:
    """Render the complete 60x18 terminal UI as a list of 18 lines."""
    ev = evaluate_race(results)
    lines: list[str] = []

    # Row 1: Top border with title and round counter
    shown_round = active_round if active_round is not None else len(results)
    badge = f"[Round {shown_round}/{total_rounds} · {scenario_label}]"
    title = " VIDEO LAB: FAIR RACE "
    dash_count = WIDTH - 2 - 1 - len(title) - len(badge) - 1
    lines.append(
        f"{CYAN}┌─{BOLD}{WHITE}{title}{RESET}{CYAN}{'─' * max(1, dash_count)}"
        f"{BOLD}{CYAN}{badge}{RESET}{CYAN}─┐{RESET}"
    )

    # Row 2: Method legend
    row2 = (
        f" {BRIGHT_BLUE}■ A:{RESET} {WHITE}{METHOD_A:<9}{RESET}"
        f"  {GRAY}vs{RESET}  "
        f"{BRIGHT_YELLOW}■ B:{RESET} {WHITE}{METHOD_B:<9}{RESET}"
        f"  {GRAY}(alternating order){RESET}"
    )
    lines.append(_box_line(row2))

    # Row 3: Separator
    lines.append(f"{CYAN}├{'─' * (WIDTH - 2)}┤{RESET}")

    # Row 4: Table header
    hdr = f" {GRAY}ORD   RUN   A(ms)  B(ms)   DIFF   TRACK (shorter=faster){RESET}"
    lines.append(_box_line(hdr))

    # Rows 5..10: Up to 6 rounds
    by_round = {r.round_num: r for r in results}
    for rnum in range(1, total_rounds + 1):
        order = round_order(rnum)
        order_col = (
            f"{BRIGHT_BLUE}A{GRAY}->{BRIGHT_YELLOW}B{RESET}"
            if order == "A -> B"
            else f"{BRIGHT_YELLOW}B{GRAY}->{BRIGHT_BLUE}A{RESET}"
        )
        if rnum in by_round:
            res = by_round[rnum]
            diff_str = f"{res.diff_ms:+5.1f}"
            if abs(res.diff_ms) < 1.0:
                diff_col = f"{GRAY}{diff_str}{RESET}"
            elif res.diff_ms > 0:
                diff_col = f"{BRIGHT_BLUE}{diff_str}{RESET}"
            else:
                diff_col = f"{BRIGHT_YELLOW}{diff_str}{RESET}"

            bar_a = f"{BRIGHT_BLUE}{_bar(res.time_a_ms)}{RESET}"
            bar_b = f"{BRIGHT_YELLOW}{_bar(res.time_b_ms)}{RESET}"
            row = (
                f" {order_col}  #{rnum}  {WHITE}{res.time_a_ms:5.1f}{RESET}"
                f"  {WHITE}{res.time_b_ms:5.1f}{RESET}  {diff_col}"
                f"  A{bar_a} B{bar_b}"
            )
        elif active_round == rnum:
            spinner = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴")[active_stage % 6]
            row = (
                f" {order_col}  #{rnum}  {CYAN}{spinner} measuring video clips...{RESET}"
            )
        else:
            row = f" {order_col}  #{rnum}   {GRAY}--.-   --.-   --.-   ········· ·········{RESET}"
        lines.append(_box_line(row))

    # Row 11: Separator
    lines.append(f"{CYAN}├{'─' * (WIDTH - 2)}┤{RESET}")

    # Row 12: Means & noise margin
    if ev.rounds > 0:
        row12 = (
            f" {BRIGHT_BLUE}Mean A:{RESET} {WHITE}{ev.mean_a_ms:4.1f}ms{RESET}"
            f"  {BRIGHT_YELLOW}Mean B:{RESET} {WHITE}{ev.mean_b_ms:4.1f}ms{RESET}"
            f"  {MAGENTA}Noise(2*SE):{RESET} {WHITE}±{ev.noise_margin_ms:3.1f}ms{RESET}"
        )
    else:
        row12 = f" {GRAY}Mean A:  --.-ms  Mean B:  --.-ms  Noise(2*SE): ±-.--ms{RESET}"
    lines.append(_box_line(row12))

    # Row 13: Diff & Confidence Interval Meter
    if ev.rounds >= 2:
        meter = _ci_meter(ev.mean_diff_ms, ev.noise_margin_ms)
        tag = (
            f"{BRIGHT_RED}NOISY!{RESET}"
            if ev.winner is None
            else f"{BRIGHT_GREEN}CLEAR!{RESET}"
        )
        row13 = (
            f" {WHITE}Diff B-A:{RESET} {ev.mean_diff_ms:+5.1f}ms  {meter}  {tag}"
        )
    else:
        row13 = f" {GRAY}Diff B-A:  --.-ms  [─────────|─────────]  WAIT...{RESET}"
    lines.append(_box_line(row13))

    # Row 14: Separator
    lines.append(f"{CYAN}├{'─' * (WIDTH - 2)}┤{RESET}")

    # Rows 15-16: Verdict banner
    if len(results) < total_rounds:
        row15 = f" {CYAN}STATUS: Running alternating trials...{RESET}"
        row16 = f" {GRAY}  Swapping A->B and B->A cancels warm-up cache bias.{RESET}"
    elif ev.winner is None:
        row15 = (
            f" {BOLD}{BRIGHT_RED}VERDICT: NO WINNER{RESET}"
            f" {RED}— {ev.reason}{RESET}"
        )
        row16 = (
            f" {YELLOW}  Lead flipped with order! Refuse winner & re-test.{RESET}"
        )
    else:
        win_name = METHOD_A if ev.winner == "A" else METHOD_B
        win_color = BRIGHT_BLUE if ev.winner == "A" else BRIGHT_YELLOW
        row15 = (
            f" {BOLD}{BRIGHT_GREEN}VERDICT: {win_color}{ev.winner} ({win_name}){BRIGHT_GREEN}"
            f" WINS{RESET} {GREEN}by {abs(ev.mean_diff_ms):.1f} ms{RESET}"
        )
        row16 = (
            f" {GREEN}  Consistent across both A->B and B->A orders.{RESET}"
        )
    lines.append(_box_line(row15))
    lines.append(_box_line(row16))

    # Row 17: Footer
    footer = f" {GRAY}[Ctrl+C] Quit · Alternating order cancels warm-up bias{RESET}"
    lines.append(_box_line(footer))

    # Row 18: Bottom border
    lines.append(f"{CYAN}└{'─' * (WIDTH - 2)}┘{RESET}")

    assert len(lines) == HEIGHT, f"Expected {HEIGHT} lines, got {len(lines)}"
    return lines


def run_once() -> None:
    """Print one finished 60x18 picture in colour and exit."""
    results = default_noisy_race()
    frame = render_frame(results, total_rounds=6, scenario_label="Noisy")
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()


def run_animation() -> int:
    """Run continuous alternating-race animation until Ctrl+C."""
    stop = False

    def handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_sigint)
    rng = random.Random()
    scenarios = [
        ("Noisy", True),
        ("Clean", False),
    ]
    scenario_idx = 0

    # Hide cursor and clear screen
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while not stop:
            label, is_noisy = scenarios[scenario_idx % len(scenarios)]
            results: list[RoundResult] = []
            for rnum in range(1, 7):
                if stop:
                    break
                for stage in range(4):
                    if stop:
                        break
                    frame = render_frame(
                        results,
                        total_rounds=6,
                        active_round=rnum,
                        active_stage=stage,
                        scenario_label=label,
                    )
                    sys.stdout.write("\x1b[H" + "\n".join(frame))
                    sys.stdout.flush()
                    time.sleep(0.14)
                if stop:
                    break
                results.append(generate_round_timing(rnum, rng, noisy=is_noisy))
                frame = render_frame(
                    results,
                    total_rounds=6,
                    scenario_label=label,
                )
                sys.stdout.write("\x1b[H" + "\n".join(frame))
                sys.stdout.flush()
                time.sleep(0.35)

            # Pause on final verdict so viewer can read it
            for _ in range(25):
                if stop:
                    break
                time.sleep(0.1)
            scenario_idx += 1
    except KeyboardInterrupt:
        pass
    finally:
        # Restore cursor and move to a clean line
        sys.stdout.write("\x1b[?25h" + RESET + "\n")
        sys.stdout.flush()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for Fair Race CLI."""
    parser = argparse.ArgumentParser(
        description="Fair race: compare two AI video methods in alternating order."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
