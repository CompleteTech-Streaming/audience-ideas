"""Speculative decoding race visualizer for the AI video understanding lab."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import re
import sys
import time

WIDTH = 60
HEIGHT = 18
INNER_WIDTH = WIDTH - 2

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
CYAN = "\x1b[36m"
WHITE = "\x1b[97m"

SPARK_CHARS = "▁▂▃▄▅▆▇█"


@dataclass(frozen=True)
class RoundScript:
    """One speculative decoding round: draft guesses vs big model truth."""

    draft: tuple[str, ...]
    truth: tuple[str, ...]


@dataclass(frozen=True)
class VideoClip:
    """A video captioning clip with scripted draft/verify rounds."""

    title: str
    prompt: str
    rounds: tuple[RoundScript, ...]


CLIPS: tuple[VideoClip, ...] = (
    VideoClip(
        title="Snowy Pine",
        prompt="A red panda climbs a snowy pine",
        rounds=(
            RoundScript(("and", "shakes", "white", "snow"), ("and", "shakes", "white", "frost")),
            RoundScript(("from", "its", "fluffy", "tail"), ("from", "its", "fluffy", "tail")),
            RoundScript(("while", "a", "blue", "jay"), ("while", "a", "small", "owl")),
            RoundScript(("watches", "from", "the", "branch"), ("watches", "from", "above", "quietly")),
        ),
    ),
    VideoClip(
        title="Toy Train",
        prompt="A tiny wooden train rolls past",
        rounds=(
            RoundScript(("three", "glowing", "paper", "boats"), ("three", "glowing", "lanterns", "beside")),
            RoundScript(("a", "quiet", "frozen", "pond"), ("a", "quiet", "mirror", "pond")),
            RoundScript(("carrying", "warm", "cocoa", "mugs"), ("carrying", "warm", "cocoa", "cups")),
            RoundScript(("to", "the", "station", "bell"), ("to", "the", "station", "platform")),
        ),
    ),
    VideoClip(
        title="Video Lab",
        prompt="Two small robots sort bright",
        rounds=(
            RoundScript(("blue", "film", "reels", "into"), ("blue", "video", "reels", "into")),
            RoundScript(("neat", "metal", "storage", "trays"), ("neat", "metal", "trays", "before")),
            RoundScript(("tagging", "each", "happy", "scene"), ("tagging", "each", "short", "scene")),
            RoundScript(("for", "faster", "search", "today"), ("for", "faster", "search", "later")),
        ),
    ),
)


@dataclass
class SimulationState:
    """Mutable state of the speculative decoding race."""

    clip_index: int = 0
    round_index: int = 0
    phase: str = "verify"  # "draft" or "verify"
    draft_revealed: int = 4
    std_tokens: int = 0
    spec_tokens: int = 0
    total_drafted: int = 0
    total_accepted: int = 0
    accepted_in_round: int = 0
    rejected_index: int | None = None
    corrected_token: str | None = None
    current_draft: tuple[str, ...] = ()
    current_truth: tuple[str, ...] = ()
    generated_tokens: list[str] = field(default_factory=list)
    speedup_history: list[float] = field(default_factory=list)

    @property
    def clip(self) -> VideoClip:
        """Return the active video clip."""
        return CLIPS[self.clip_index % len(CLIPS)]

    @property
    def speedup(self) -> float:
        """Return current speculative speedup ratio."""
        if self.std_tokens <= 0:
            return 1.0
        return self.spec_tokens / self.std_tokens

    @property
    def acceptance_rate(self) -> float:
        """Return percentage of draft tokens accepted."""
        if self.total_drafted <= 0:
            return 100.0
        return 100.0 * self.total_accepted / self.total_drafted


def visible_len(text: str) -> int:
    """Return display length of text excluding ANSI escape codes."""
    return len(ANSI_RE.sub("", text))


def truncate_visible(text: str, max_len: int) -> str:
    """Truncate text containing ANSI codes to at most max_len visible chars."""
    if visible_len(text) <= max_len:
        return text
    out: list[str] = []
    vis = 0
    i = 0
    while i < len(text) and vis < max_len:
        match = ANSI_RE.match(text, i)
        if match:
            out.append(match.group(0))
            i = match.end()
        else:
            out.append(text[i])
            vis += 1
            i += 1
    out.append(RESET)
    return "".join(out)


def box_line(content: str) -> str:
    """Wrap content in side borders, padded or truncated to exact WIDTH."""
    trimmed = truncate_visible(content, INNER_WIDTH)
    pad = INNER_WIDTH - visible_len(trimmed)
    return f"{CYAN}│{RESET}{trimmed}{' ' * pad}{CYAN}│{RESET}"


def divider_line() -> str:
    """Return a horizontal box divider."""
    return f"{CYAN}├{'─' * INNER_WIDTH}┤{RESET}"


def evaluate_round(draft: tuple[str, ...], truth: tuple[str, ...]) -> tuple[int, int | None, str, list[str]]:
    """Compare draft tokens against big-model truth.

    Returns (accepted_count, rejected_idx, corrected_token, emitted_tokens).
    """
    emitted: list[str] = []
    for idx, (d_tok, t_tok) in enumerate(zip(draft, truth)):
        if d_tok == t_tok:
            emitted.append(d_tok)
        else:
            emitted.append(t_tok)
            return idx, idx, t_tok, emitted
    # All draft tokens matched; big model also emits a bonus next token.
    bonus = truth[-1] if len(truth) > len(draft) else "+"
    if bonus != "+":
        emitted.append(bonus)
    return len(draft), None, bonus, emitted


def advance_round(state: SimulationState) -> None:
    """Advance simulation by one full draft+verify round."""
    clip = state.clip
    if state.round_index >= len(clip.rounds):
        state.clip_index = (state.clip_index + 1) % len(CLIPS)
        state.round_index = 0
        state.generated_tokens.clear()
        clip = state.clip

    rnd = clip.rounds[state.round_index]
    accepted, rejected_idx, corrected, emitted = evaluate_round(rnd.draft, rnd.truth)

    state.current_draft = rnd.draft
    state.current_truth = rnd.truth
    state.phase = "verify"
    state.draft_revealed = len(rnd.draft)
    state.accepted_in_round = accepted
    state.rejected_index = rejected_idx
    state.corrected_token = corrected

    state.std_tokens += 1
    state.spec_tokens += len(emitted)
    state.total_drafted += len(rnd.draft)
    state.total_accepted += accepted
    state.generated_tokens.extend(emitted)
    state.speedup_history.append(state.speedup)
    if len(state.speedup_history) > 18:
        state.speedup_history = state.speedup_history[-18:]

    state.round_index += 1


def format_sparkline(history: list[float]) -> str:
    """Render speedup history as a compact Unicode sparkline."""
    if not history:
        return f"{DIM}▁{RESET}"
    lo = 1.0
    hi = max(max(history), 2.5)
    span = max(hi - lo, 0.5)
    chars: list[str] = []
    for val in history:
        norm = max(0.0, min(1.0, (val - lo) / span))
        idx = int(round(norm * (len(SPARK_CHARS) - 1)))
        color = GREEN if val >= 2.0 else (YELLOW if val >= 1.4 else RED)
        chars.append(f"{color}{SPARK_CHARS[idx]}{RESET}")
    return "".join(chars)


def format_bar(value: int, maximum: int, width: int, color: str) -> str:
    """Render a fixed-width progress bar."""
    ratio = max(0.0, min(1.0, value / max(1, maximum)))
    filled = int(round(ratio * width))
    empty = width - filled
    return f"{color}{'█' * filled}{DIM}{'░' * empty}{RESET}"


def render_draft_tokens(state: SimulationState) -> str:
    """Format the draft model's guessed tokens."""
    parts: list[str] = []
    for i, tok in enumerate(state.current_draft):
        if i < state.draft_revealed:
            parts.append(f"{YELLOW}[{tok}]{RESET}")
        else:
            parts.append(f"{DIM}[...]{RESET}")
    return "  " + " ".join(parts)


def render_verify_tokens(state: SimulationState) -> str:
    """Format the big model's verification result."""
    if state.phase == "draft":
        return f"  {DIM}waiting for draft batch...{RESET}"
    parts: list[str] = []
    for i, tok in enumerate(state.current_draft):
        if state.rejected_index is None or i < state.rejected_index:
            parts.append(f"{GREEN}{tok}✓{RESET}")
        elif i == state.rejected_index:
            parts.append(f"{RED}{tok}✗{RESET}→{CYAN}{BOLD}{state.corrected_token}{RESET}")
            break
    if state.rejected_index is None and state.corrected_token:
        parts.append(f"{CYAN}(all ok){RESET}")
    return "  " + " ".join(parts)


def render_frame(state: SimulationState) -> list[str]:
    """Render exactly HEIGHT lines, each WIDTH columns wide."""
    clip = state.clip
    speed_color = GREEN if state.speedup >= 2.0 else (YELLOW if state.speedup >= 1.4 else RED)
    speed_badge = f"[{speed_color}{BOLD}{state.speedup:.2f}x{RESET}{CYAN}]"
    title = f" VIDEO LAB: SPECULATIVE RACE "
    dash_count = max(1, INNER_WIDTH - len(title) - visible_len(speed_badge) - 2)
    top_border = f"{CYAN}┌─{BOLD}{WHITE}{title}{RESET}{CYAN}{'─' * dash_count}{speed_badge}─┐{RESET}"

    step_label = f"Rnd {max(1, state.round_index)}/{len(clip.rounds)}"
    prompt_max = INNER_WIDTH - len(step_label) - 10
    prompt_txt = clip.prompt[:prompt_max]
    line_clip = box_line(f" {BLUE}Clip:{RESET} \"{prompt_txt}\"  {DIM}{step_label}{RESET}")

    line_draft_hdr = box_line(f" {YELLOW}{BOLD}DRAFT{RESET} (small helper) guesses {len(state.current_draft)} tokens fast:")
    line_draft_tok = box_line(render_draft_tokens(state))

    line_ver_hdr = box_line(f" {MAGENTA}{BOLD}BIG  {RESET} (verifier)     checks all in 1 pass:")
    line_ver_tok = box_line(render_verify_tokens(state))

    max_bar = max(state.spec_tokens, 20)
    std_bar = format_bar(state.std_tokens, max_bar, 24, MAGENTA)
    spec_bar = format_bar(state.spec_tokens, max_bar, 24, GREEN)
    line_race_hdr = box_line(f" {BOLD}RACE PROGRESS{RESET} {DIM}(same big-model steps, more words!){RESET}")
    line_std_bar = box_line(f"  Std  {MAGENTA}1x{RESET} {std_bar}{DIM}|{RESET} {state.std_tokens:3d} tok")
    line_spec_bar = box_line(f"  Spec {GREEN}>>{RESET} {spec_bar}{DIM}|{RESET} {GREEN}{BOLD}{state.spec_tokens:3d} tok{RESET}")

    saved = max(0, state.spec_tokens - state.std_tokens)
    line_metrics = box_line(
        f" Speedup: {speed_color}{BOLD}{state.speedup:.2f}x{RESET}  "
        f"Accept: {CYAN}{state.acceptance_rate:.0f}%{RESET}  "
        f"Saved: {GREEN}{saved}{RESET} big steps"
    )
    spark = format_sparkline(state.speedup_history)
    lo_s = min(state.speedup_history) if state.speedup_history else 1.0
    hi_s = max(state.speedup_history) if state.speedup_history else 1.0
    line_spark = box_line(f" Speedup trend: {spark}  {DIM}({lo_s:.1f}x..{hi_s:.1f}x){RESET}")

    caption = " ".join(state.generated_tokens[-6:])
    line_out = box_line(f" {DIM}Out:{RESET} ...{caption}")

    line_legend = box_line(f" {GREEN}✓{RESET} accept  {RED}✗{RESET}→fix  {CYAN}Ctrl+C{RESET} quit")
    bottom_border = f"{CYAN}└{'─' * INNER_WIDTH}┘{RESET}"

    lines = [
        top_border,
        line_clip,
        divider_line(),
        line_draft_hdr,
        line_draft_tok,
        line_ver_hdr,
        line_ver_tok,
        divider_line(),
        line_race_hdr,
        line_std_bar,
        line_spec_bar,
        divider_line(),
        line_metrics,
        line_spark,
        line_out,
        divider_line(),
        line_legend,
        bottom_border,
    ]
    assert len(lines) == HEIGHT
    return lines


def build_once_state() -> SimulationState:
    """Create a representative mid-race state for --once output."""
    state = SimulationState()
    for _ in range(10):
        advance_round(state)
    return state


def run_once() -> None:
    """Print one finished frame in color and exit."""
    frame = render_frame(build_once_state())
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the live terminal race animation until Ctrl+C."""
    state = SimulationState()
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            clip = state.clip
            if state.round_index >= len(clip.rounds):
                state.clip_index = (state.clip_index + 1) % len(CLIPS)
                state.round_index = 0
                state.generated_tokens.clear()
                clip = state.clip

            rnd = clip.rounds[state.round_index]
            state.current_draft = rnd.draft
            state.current_truth = rnd.truth
            state.phase = "draft"
            state.rejected_index = None
            state.corrected_token = None

            for revealed in range(1, len(rnd.draft) + 1):
                state.draft_revealed = revealed
                sys.stdout.write("\x1b[H" + "\n".join(render_frame(state)))
                sys.stdout.flush()
                time.sleep(0.16)

            advance_round(state)
            sys.stdout.write("\x1b[H" + "\n".join(render_frame(state)))
            sys.stdout.flush()
            time.sleep(0.85)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h" + RESET + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI."""
    parser = argparse.ArgumentParser(description="Speculative decoding race visualizer.")
    parser.add_argument("--once", action="store_true", help="Print one frame and exit.")
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
