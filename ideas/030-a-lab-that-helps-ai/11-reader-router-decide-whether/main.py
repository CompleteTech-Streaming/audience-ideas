"""Reader router: classify a page as prose, code, table, or hex and route it."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import signal
import sys
import time
from typing import Sequence

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_CYAN = "\x1b[36m"
FG_GREEN = "\x1b[32m"
FG_YELLOW = "\x1b[33m"
FG_MAGENTA = "\x1b[35m"
FG_BLUE = "\x1b[34m"
FG_WHITE = "\x1b[37m"
FG_BRIGHT_CYAN = "\x1b[96m"
FG_BRIGHT_GREEN = "\x1b[92m"
FG_BRIGHT_YELLOW = "\x1b[93m"
FG_BRIGHT_MAGENTA = "\x1b[95m"
FG_BRIGHT_WHITE = "\x1b[97m"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
HEX_OFFSET_RE = re.compile(r"^\s*(?:0x)?[0-9a-fA-F]{4,8}:?\s+")
HEX_BYTE_RE = re.compile(r"\b[0-9a-fA-F]{2}\b")
TABLE_SEP_RE = re.compile(r"^\s*[+|]?[-=:+|\s]{4,}[+|]?\s*$")
CODE_KW_RE = re.compile(
    r"\b(def|class|import|from|return|if|elif|else|for|while|fn|let|const|var|func|struct)\b"
)
PROSE_END_RE = re.compile(r"[.!?][\"')\]]?$")


@dataclass(frozen=True)
class ClassificationResult:
    """Result of classifying a page's text lines."""

    page_type: str
    confidence: int
    scores: dict[str, int]
    reason: str


@dataclass(frozen=True)
class ReaderChoice:
    """Chosen text reader and explanation for a page type."""

    page_type: str
    reader_name: str
    mode: str
    color: str
    summary: str
    detail: str


@dataclass(frozen=True)
class SamplePage:
    """Sample page shown in the lab animation."""

    title: str
    source: str
    lines: tuple[str, ...]


READER_CATALOG: dict[str, ReaderChoice] = {
    "prose": ReaderChoice(
        page_type="prose",
        reader_name="FlowReader",
        mode="reflow",
        color=FG_BRIGHT_GREEN,
        summary="Reflows paragraphs and keeps sentence boundaries.",
        detail="Natural words & punctuation -> FlowReader joins wrapped lines.",
    ),
    "code": ReaderChoice(
        page_type="code",
        reader_name="AstReader",
        mode="indent+tokens",
        color=FG_BRIGHT_CYAN,
        summary="Preserves indentation, symbols, and code blocks.",
        detail="Keywords, braces & indent -> AstReader keeps block structure.",
    ),
    "table": ReaderChoice(
        page_type="table",
        reader_name="GridReader",
        mode="row+col",
        color=FG_BRIGHT_YELLOW,
        summary="Aligns columns and binds headers to cell values.",
        detail="Pipes & column dividers -> GridReader extracts row/col cells.",
    ),
    "hex": ReaderChoice(
        page_type="hex",
        reader_name="ByteReader",
        mode="offset+bytes",
        color=FG_BRIGHT_MAGENTA,
        summary="Parses address offsets, byte pairs, and ASCII.",
        detail="Hex offsets & byte pairs -> ByteReader decodes raw memory.",
    ),
}

SAMPLE_PAGES: tuple[SamplePage, ...] = (
    SamplePage(
        title="Lecture Slide",
        source="frame_0142.png",
        lines=(
            "Video frames often mix",
            "text styles on screen.",
            "Before AI reads words,",
            "it checks the layout.",
            "Prose flows smoothly.",
        ),
    ),
    SamplePage(
        title="Editor Pane",
        source="frame_0289.png",
        lines=(
            "def route_page(lines):",
            "  kind = classify(lines)",
            "  if kind == 'code':",
            "    return AstReader()",
            "  return FlowReader()",
        ),
    ),
    SamplePage(
        title="Metrics Sheet",
        source="frame_0415.png",
        lines=(
            "| Type  | Reader   | Acc|",
            "|-------|----------|----|",
            "| prose | FlowRead | 97%|",
            "| code  | AstRead  | 95%|",
            "| table | GridRead | 96%|",
        ),
    ),
    SamplePage(
        title="Memory Dump",
        source="frame_0530.png",
        lines=(
            "0000: 41 49 20 4c |AI L|",
            "0004: 61 62 20 56 |ab V|",
            "0008: 69 64 65 6f |ideo|",
            "000c: 20 52 6f 75 | Rou|",
            "0010: 74 65 72 21 |ter!|",
        ),
    ),
)


def strip_ansi(text: str) -> str:
    """Remove ANSI color sequences from text."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return the visible character width of text."""
    return len(strip_ansi(text))


def fit_text(text: str, width: int) -> str:
    """Truncate or pad plain text to exactly width characters."""
    if len(text) > width:
        if width <= 1:
            return text[:width]
        return text[: width - 1] + "…"
    return text + " " * (width - len(text))


def pad_ansi(text: str, width: int) -> str:
    """Pad ANSI-colored text to width visible characters."""
    vis = visible_len(text)
    if vis >= width:
        return text
    return text + " " * (width - vis)


def classify_page(lines: Sequence[str]) -> ClassificationResult:
    """Classify a page of text lines as prose, code, table, or hex."""
    non_empty = [line.rstrip("\r\n") for line in lines if line.strip()]
    if not non_empty:
        return ClassificationResult(
            page_type="prose",
            confidence=0,
            scores={"prose": 0, "code": 0, "table": 0, "hex": 0},
            reason="Empty page defaults to prose.",
        )

    n = len(non_empty)
    hex_hits = 0
    table_hits = 0
    code_hits = 0
    prose_hits = 0

    for line in non_empty:
        stripped = line.strip()
        hex_bytes = len(HEX_BYTE_RE.findall(stripped))
        is_hex_line = False
        if HEX_OFFSET_RE.match(stripped) and hex_bytes >= 3:
            hex_hits += 2
            is_hex_line = True
        elif hex_bytes >= 6:
            hex_hits += 1
            is_hex_line = True

        is_table_line = False
        if not is_hex_line and "|" in stripped and (
            stripped.count("|") >= 2 or TABLE_SEP_RE.match(stripped)
        ):
            table_hits += 2
            is_table_line = True
        elif not is_hex_line and ("\t" in line or re.search(r"\S\s{3,}\S", stripped)):
            table_hits += 1
            is_table_line = True

        is_code_line = False
        if not is_hex_line and (
            CODE_KW_RE.search(stripped) or stripped.endswith(("{", "}", ";", "):"))
        ):
            code_hits += 2
            is_code_line = True
        elif not is_hex_line and (
            line.startswith(("  ", "\t"))
            or any(tok in stripped for tok in ("==", "!=", "->", "=>", "()", "::"))
        ):
            code_hits += 1
            is_code_line = True

        words = re.findall(r"[A-Za-z]{2,}", stripped)
        if not (is_hex_line or is_table_line or is_code_line) and len(words) >= 3:
            prose_hits += 1
            if PROSE_END_RE.search(stripped) or "," in stripped:
                prose_hits += 1

    raw = {
        "prose": prose_hits,
        "code": code_hits,
        "table": table_hits,
        "hex": hex_hits,
    }
    total = sum(raw.values())
    if total == 0:
        scores = {"prose": 55, "code": 15, "table": 15, "hex": 15}
    else:
        scores = {k: round((v / total) * 100) for k, v in raw.items()}
        diff = 100 - sum(scores.values())
        best_key = max(raw, key=lambda k: raw[k])
        scores[best_key] += diff

    order = ("hex", "table", "code", "prose")
    page_type = max(order, key=lambda k: (raw[k], scores[k]))
    confidence = scores[page_type]

    reasons = {
        "hex": "Hex offsets & byte pairs",
        "table": "Pipe borders & aligned columns",
        "code": "Keywords, indent & syntax tokens",
        "prose": "Running words & punctuation",
    }
    return ClassificationResult(
        page_type=page_type,
        confidence=confidence,
        scores=scores,
        reason=reasons[page_type],
    )


def choose_reader(page_type: str) -> ReaderChoice:
    """Select the fitting text reader for a classified page type."""
    return READER_CATALOG.get(page_type, READER_CATALOG["prose"])


def route_page(lines: Sequence[str]) -> tuple[ClassificationResult, ReaderChoice]:
    """Classify a page and return both the classification and chosen reader."""
    result = classify_page(lines)
    reader = choose_reader(result.page_type)
    return result, reader


def _bar(score: int, width: int = 12, color: str = FG_CYAN, active: bool = False) -> str:
    filled = max(0, min(width, round((score / 100) * width)))
    empty = width - filled
    bar_color = color if active else DIM + color
    return f"{bar_color}{'█' * filled}{RESET}{DIM}{'░' * empty}{RESET}"


def _tint_sample_line(line: str, page_type: str) -> str:
    if page_type == "code":
        return f"{FG_CYAN}{line}{RESET}"
    if page_type == "table":
        return f"{FG_YELLOW}{line}{RESET}"
    if page_type == "hex":
        return f"{FG_MAGENTA}{line}{RESET}"
    return f"{FG_GREEN}{line}{RESET}"


def render_frame(
    page: SamplePage,
    tick: int = 12,
    page_index: int = 0,
    total_pages: int = len(SAMPLE_PAGES),
) -> str:
    """Render a 60x18 frame for the given sample page and animation tick."""
    result, reader = route_page(page.lines)

    # Reveal progress during animation; tick >= 10 shows full settled state.
    reveal_lines = min(len(page.lines), max(1, (tick // 1) + 1)) if tick < 5 else len(page.lines)
    bar_scale = min(1.0, (tick + 1) / 6.0) if tick < 6 else 1.0
    pulse_pos = tick % 3

    left_w = 26
    right_w = 31

    badge = f"[{page_index + 1}/{total_pages}: {result.page_type.upper()}]"
    title_left = " READER ROUTER LAB "
    fill_top = max(1, WIDTH - 6 - len(title_left) - len(badge))
    row1 = (
        f"{FG_BRIGHT_CYAN}╭─{BOLD}{FG_BRIGHT_WHITE}{title_left}{RESET}"
        f"{FG_BRIGHT_CYAN}{'─' * fill_top} {reader.color}{BOLD}{badge}{RESET}"
        f"{FG_BRIGHT_CYAN} ─╮{RESET}"
    )

    sub_text = fit_text(f" Video OCR -> Classify -> Route  ({page.source})", WIDTH - 2)
    row2 = f"{FG_BRIGHT_CYAN}│{RESET}{DIM}{sub_text}{RESET}{FG_BRIGHT_CYAN}│{RESET}"

    row3 = f"{FG_BRIGHT_CYAN}├{'─' * left_w}┬{'─' * right_w}┤{RESET}"

    left_hdr = fit_text(f" PAGE: {page.title}", left_w)
    right_hdr = fit_text(" CLASSIFIER SCORES", right_w)
    row4 = (
        f"{FG_BRIGHT_CYAN}│{BOLD}{FG_BRIGHT_WHITE}{left_hdr}{RESET}"
        f"{FG_BRIGHT_CYAN}│{BOLD}{FG_BRIGHT_WHITE}{right_hdr}{RESET}"
        f"{FG_BRIGHT_CYAN}│{RESET}"
    )

    types_order = (
        ("prose", FG_BRIGHT_GREEN),
        ("code", FG_BRIGHT_CYAN),
        ("table", FG_BRIGHT_YELLOW),
        ("hex", FG_BRIGHT_MAGENTA),
    )

    split_rows: list[str] = []
    for idx in range(6):
        if idx < reveal_lines and idx < len(page.lines):
            raw_line = fit_text(" " + page.lines[idx], left_w)
            left_cell = _tint_sample_line(raw_line, result.page_type)
        else:
            left_cell = " " * left_w

        if idx < 4:
            kind, color = types_order[idx]
            scaled = round(result.scores[kind] * bar_scale)
            is_winner = kind == result.page_type
            marker = f"{color}▸{RESET}" if is_winner else " "
            label = f"{kind.upper():<5}"
            bar = _bar(scaled, width=12, color=color, active=is_winner)
            pct = f"{scaled:>3}%"
            right_raw = f" {marker}{label} {bar} {pct} "
            right_cell = pad_ansi(right_raw, right_w)
        elif idx == 4:
            win_text = f" Winner: {result.page_type.upper()} ({result.confidence}%)"
            right_cell = f"{reader.color}{BOLD}{fit_text(win_text, right_w)}{RESET}"
        else:
            mode_text = f" Mode:   {reader.mode}"
            right_cell = f"{DIM}{fit_text(mode_text, right_w)}{RESET}"

        split_rows.append(
            f"{FG_BRIGHT_CYAN}│{RESET}{left_cell}{FG_BRIGHT_CYAN}│{RESET}{right_cell}{FG_BRIGHT_CYAN}│{RESET}"
        )

    row11 = f"{FG_BRIGHT_CYAN}├{'─' * left_w}┴{'─' * right_w}┤{RESET}"

    w1 = f"{FG_BRIGHT_CYAN}══▶{RESET}" if pulse_pos == 0 else f"{DIM}──▶{RESET}"
    w2 = f"{FG_BRIGHT_CYAN}══▶{RESET}" if pulse_pos == 1 else f"{DIM}──▶{RESET}"
    if tick >= 10:
        w1 = f"{reader.color}──▶{RESET}"
        w2 = f"{reader.color}──▶{RESET}"

    pipe_top = f"  ╭────────╮     ╭──────────╮     ╭──────────────╮"
    pipe_mid = (
        f"  │ {FG_BRIGHT_WHITE}PAGE{RESET}   │ {w1} │ {FG_BRIGHT_WHITE}CLASSIFY{RESET} │ {w2} "
        f"│ {reader.color}{BOLD}{reader.reader_name:<12}{RESET} │"
    )
    pipe_bot = f"  ╰────────╯     ╰──────────╯     ╰──────────────╯"

    row12 = f"{FG_BRIGHT_CYAN}│{RESET}{pad_ansi(pipe_top, WIDTH - 2)}{FG_BRIGHT_CYAN}│{RESET}"
    row13 = f"{FG_BRIGHT_CYAN}│{RESET}{pad_ansi(pipe_mid, WIDTH - 2)}{FG_BRIGHT_CYAN}│{RESET}"
    row14 = f"{FG_BRIGHT_CYAN}│{RESET}{pad_ansi(pipe_bot, WIDTH - 2)}{FG_BRIGHT_CYAN}│{RESET}"

    exp_hdr = "─ WHY THIS READER "
    row15 = (
        f"{FG_BRIGHT_CYAN}├{BOLD}{FG_BRIGHT_WHITE}{exp_hdr}{RESET}"
        f"{FG_BRIGHT_CYAN}{'─' * (WIDTH - 2 - len(exp_hdr))}┤{RESET}"
    )

    line1 = fit_text(f" Signal: {result.reason} -> {reader.reader_name}", WIDTH - 2)
    line2 = fit_text(f" Why: {reader.summary}", WIDTH - 2)
    row16 = f"{FG_BRIGHT_CYAN}│{reader.color}{line1}{RESET}{FG_BRIGHT_CYAN}│{RESET}"
    row17 = f"{FG_BRIGHT_CYAN}│{FG_WHITE}{line2}{RESET}{FG_BRIGHT_CYAN}│{RESET}"

    footer_left = "─ [Ctrl+C] Quit "
    footer_right = " AI Video Lab ─"
    fill_bot = max(1, WIDTH - 2 - len(footer_left) - len(footer_right))
    row18 = (
        f"{FG_BRIGHT_CYAN}╰{DIM}{footer_left}{RESET}"
        f"{FG_BRIGHT_CYAN}{'─' * fill_bot}{DIM}{footer_right}{RESET}"
        f"{FG_BRIGHT_CYAN}╯{RESET}"
    )

    all_rows = [
        row1,
        row2,
        row3,
        row4,
        *split_rows,
        row11,
        row12,
        row13,
        row14,
        row15,
        row16,
        row17,
        row18,
    ]
    return "\n".join(all_rows)


def run_once(page_kind: str = "code") -> int:
    """Print one finished 60x18 frame and exit."""
    by_kind = {"prose": 0, "code": 1, "table": 2, "hex": 3}
    idx = by_kind.get(page_kind, 1)
    frame = render_frame(SAMPLE_PAGES[idx], tick=12, page_index=idx, total_pages=len(SAMPLE_PAGES))
    sys.stdout.write(frame + "\n")
    sys.stdout.flush()
    return 0


def run_animation(interval: float = 0.25) -> int:
    """Run the live terminal animation until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        frame_num = 0
        ticks_per_page = 14
        while not stop:
            page_idx = (frame_num // ticks_per_page) % len(SAMPLE_PAGES)
            tick = frame_num % ticks_per_page
            frame = render_frame(
                SAMPLE_PAGES[page_idx],
                tick=tick,
                page_index=page_idx,
                total_pages=len(SAMPLE_PAGES),
            )
            sys.stdout.write("\x1b[H" + frame + "\n")
            sys.stdout.flush()
            frame_num += 1
            time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for Reader Router."""
    parser = argparse.ArgumentParser(description="Reader router terminal scene.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    parser.add_argument(
        "--page",
        choices=("prose", "code", "table", "hex"),
        default="code",
        help="Sample page to show with --once (default: code).",
    )
    args = parser.parse_args(argv)
    if args.once:
        return run_once(args.page)
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
