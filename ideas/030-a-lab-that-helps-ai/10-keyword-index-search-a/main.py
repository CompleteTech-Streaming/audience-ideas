"""AI Video Lab - Keyword Index terminal scene.

Demonstrates searching a small set of keyword index pages to locate and open
only the single matching frame and quadrant without decoding the rest.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
import signal
import sys
import time
from typing import Iterable

WIDTH = 60
HEIGHT = 18
TOTAL_FRAMES = 32

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
BRIGHT_CYAN = "\033[1;36m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[1;32m"
YELLOW = "\033[33m"
BRIGHT_YELLOW = "\033[1;33m"
BRIGHT_WHITE = "\033[1;37m"
GRAY = "\033[90m"
MAGENTA = "\033[35m"
RED = "\033[31m"

QUADRANT_LABELS = {
    "Q1": "Q1 (TL)",
    "Q2": "Q2 (TR)",
    "Q3": "Q3 (BL)",
    "Q4": "Q4 (BR)",
}
QUADRANT_ORDER = ("Q1", "Q2", "Q3", "Q4")


@dataclass(frozen=True)
class IndexEntry:
    """Single keyword-to-frame-quadrant mapping in an index page."""

    keyword: str
    frame_id: int
    quadrant: str
    art: tuple[str, str, str]


@dataclass(frozen=True)
class IndexPage:
    """A compact index page covering a range of video frames."""

    page_id: str
    frame_range: str
    entries: tuple[IndexEntry, ...]


@dataclass(frozen=True)
class SearchResult:
    """Outcome of searching the keyword index pages."""

    query: str
    page_index: int
    page: IndexPage
    entry: IndexEntry
    pages_checked: int
    total_pages: int


INDEX_PAGES: tuple[IndexPage, ...] = (
    IndexPage(
        page_id="P1",
        frame_range="01-08",
        entries=(
            IndexEntry("red mug", 2, "Q1", ("  .__.  ", "  |  |] ", "  `--'  ")),
            IndexEntry("desk lamp", 5, "Q3", ("  _/\\_  ", "   ||   ", "  _||_  ")),
            IndexEntry("wall clock", 7, "Q2", ("  .--.  ", " ( |' ) ", "  `--'  ")),
        ),
    ),
    IndexPage(
        page_id="P2",
        frame_range="09-16",
        entries=(
            IndexEntry("snow globe", 14, "Q2", (" * . *  ", " ( * )  ", " _/_\\_  ")),
            IndexEntry("pine tree", 11, "Q4", ("   /\\   ", "  /__\\  ", "   ||   ")),
            IndexEntry("wool scarf", 16, "Q1", ("  ====  ", "  //||  ", "    ||  ")),
        ),
    ),
    IndexPage(
        page_id="P3",
        frame_range="17-24",
        entries=(
            IndexEntry("toy train", 19, "Q3", (" _[__]o ", "|_o__o| ", "  o  o  ")),
            IndexEntry("paper plane", 22, "Q2", ("   /|   ", "  /_|__ ", "    \\   ")),
            IndexEntry("blue kite", 24, "Q1", ("   /\\   ", "   \\/   ", "   ~    ")),
        ),
    ),
    IndexPage(
        page_id="P4",
        frame_range="25-32",
        entries=(
            IndexEntry("open book", 27, "Q4", ("  ____  ", " /|  |\\ ", " \\|__|/ ")),
            IndexEntry("potted fern", 29, "Q1", ("  \\||/  ", "  [__]  ", "  \\__/  ")),
            IndexEntry("warm teapot", 31, "Q3", ("   __   ", " c(__)~ ", "  `--'  ")),
        ),
    ),
)

PLAYLIST: tuple[str, ...] = (
    "snow globe",
    "toy train",
    "red mug",
    "open book",
    "paper plane",
    "warm teapot",
)


def visible_len(text: str) -> int:
    """Return the printable character width of a string without ANSI codes."""
    return len(ANSI_RE.sub("", text))


def pad_visible(text: str, width: int) -> str:
    """Pad a string containing ANSI codes to an exact visible width."""
    vlen = visible_len(text)
    if vlen < width:
        return text + " " * (width - vlen)
    if vlen == width:
        return text
    # Trim plain characters if over width (preserving reset if ANSI present).
    plain = ANSI_RE.sub("", text)
    return plain[:width]


def search_index(
    query: str, pages: Iterable[IndexPage] = INDEX_PAGES
) -> SearchResult | None:
    """Search index pages in order and return the first matching frame/quadrant."""
    normalized = " ".join(query.strip().lower().split())
    if not normalized:
        return None
    page_list = tuple(pages)
    total_pages = len(page_list)
    for idx, page in enumerate(page_list):
        for entry in page.entries:
            if entry.keyword.lower() == normalized:
                return SearchResult(
                    query=normalized,
                    page_index=idx,
                    page=page,
                    entry=entry,
                    pages_checked=idx + 1,
                    total_pages=total_pages,
                )
    return None


def _render_left_panel(
    pages: tuple[IndexPage, ...],
    scan_index: int,
    result: SearchResult | None,
    found: bool,
) -> list[str]:
    """Render 12 rows (29 visible chars each) for the index pages panel."""
    rows: list[str] = []
    for idx, page in enumerate(pages):
        is_hit = found and result is not None and result.page_index == idx
        is_scanning = not found and idx == scan_index
        is_skipped = (found and result is not None and idx != result.page_index) or (
            not found and idx < scan_index
        )

        if is_hit:
            badge = f"{BRIGHT_GREEN}[HIT!]{RESET}"
            pid = f"{BRIGHT_GREEN}{page.page_id}{RESET}"
            rng = f"{BRIGHT_WHITE}{page.frame_range}{RESET}"
        elif is_scanning:
            badge = f"{BRIGHT_YELLOW}[scan]{RESET}"
            pid = f"{BRIGHT_YELLOW}{page.page_id}{RESET}"
            rng = f"{YELLOW}{page.frame_range}{RESET}"
        elif is_skipped:
            badge = f"{GRAY}[skip]{RESET}"
            pid = f"{GRAY}{page.page_id}{RESET}"
            rng = f"{GRAY}{page.frame_range}{RESET}"
        else:
            badge = f"{DIM}[wait]{RESET}"
            pid = f"{CYAN}{page.page_id}{RESET}"
            rng = f"{DIM}{page.frame_range}{RESET}"

        header = f" {pid} {badge} F{rng}  3 keys"
        rows.append(pad_visible(header, 29))

        if is_hit and result is not None:
            e = result.entry
            detail = (
                f" {BRIGHT_GREEN}▸{RESET}{BRIGHT_WHITE}{e.keyword}{RESET}"
                f" → {BRIGHT_CYAN}F{e.frame_id:02d}·{e.quadrant}{RESET} "
                f"{BRIGHT_GREEN}OPEN{RESET}"
            )
            rows.append(pad_visible(detail, 29))
        else:
            kw_list = " · ".join(e.keyword.split()[-1] for e in page.entries)
            color = GRAY if is_skipped else DIM
            rows.append(pad_visible(f"   {color}{kw_list}{RESET}", 29))

        if idx < len(pages) - 1:
            rows.append(" " * 29)

    # Row 12 (bottom of left panel)
    if found and result is not None:
        note = f" {DIM}Other 31 frames: unopened{RESET}"
    else:
        note = f" {DIM}Scanning index pages...{RESET}"
    rows.append(pad_visible(note, 29))
    return rows[:12]


def _quadrant_lines(
    quad_id: str,
    result: SearchResult | None,
    found: bool,
) -> list[str]:
    """Return 4 inner lines (each 10 visible chars) for one quadrant cell."""
    label = QUADRANT_LABELS[quad_id]
    is_target = found and result is not None and result.entry.quadrant == quad_id
    if is_target and result is not None:
        hdr = f" {BRIGHT_GREEN}{label}{RESET}  "
        art = result.entry.art
        return [
            pad_visible(hdr, 10),
            pad_visible(f" {BRIGHT_YELLOW}{art[0]:<8}{RESET} ", 10),
            pad_visible(f" {BRIGHT_CYAN}{art[1]:<8}{RESET} ", 10),
            pad_visible(f" {BRIGHT_WHITE}{art[2]:<8}{RESET} ", 10),
        ]
    return [
        pad_visible(f" {GRAY}{label}{RESET}  ", 10),
        pad_visible(f" {GRAY}░░░░░░░░{RESET} ", 10),
        pad_visible(f" {GRAY}░░░░░░░░{RESET} ", 10),
        pad_visible(f" {GRAY} closed {RESET} ", 10),
    ]


def _render_right_panel(
    result: SearchResult | None,
    found: bool,
) -> list[str]:
    """Render 12 rows (28 visible chars each) for the 2x2 quadrant viewer."""
    if found and result is not None:
        qlabel = QUADRANT_LABELS[result.entry.quadrant]
        title = (
            f"  {BRIGHT_GREEN}Only {qlabel}{RESET} "
            f"{DIM}· 3 sealed{RESET}"
        )
    else:
        title = f"  {YELLOW}Awaiting index hit...{RESET}"

    q1 = _quadrant_lines("Q1", result, found)
    q2 = _quadrant_lines("Q2", result, found)
    q3 = _quadrant_lines("Q3", result, found)
    q4 = _quadrant_lines("Q4", result, found)

    border_color = BRIGHT_CYAN if found else GRAY
    bc = border_color
    top = f"  {bc}┌──────────┬──────────┐{RESET}"
    mid = f"  {bc}├──────────┼──────────┤{RESET}"
    bot = f"  {bc}└──────────┴──────────┘{RESET}"

    rows = [pad_visible(title, 28), pad_visible(top, 28)]
    for i in range(4):
        rows.append(pad_visible(f"  {bc}│{RESET}{q1[i]}{bc}│{RESET}{q2[i]}{bc}│{RESET}", 28))
    rows.append(pad_visible(mid, 28))
    for i in range(4):
        rows.append(pad_visible(f"  {bc}│{RESET}{q3[i]}{bc}│{RESET}{q4[i]}{bc}│{RESET}", 28))
    rows.append(pad_visible(bot, 28))
    return rows[:12]


def render_frame(
    query: str,
    scan_index: int = 0,
    found: bool = True,
    pages: tuple[IndexPage, ...] = INDEX_PAGES,
) -> list[str]:
    """Render a complete 60x18 frame as a list of 18 lines."""
    result = search_index(query, pages)
    effective_found = found and result is not None

    if effective_found and result is not None:
        status_txt = f"{BRIGHT_GREEN}MATCH: {result.page.page_id}·F{result.entry.frame_id:02d}·{result.entry.quadrant}{RESET}"
        right_hdr = f"─ FRAME #{result.entry.frame_id:02d} · QUADRANT ─────"
    elif found and result is None:
        status_txt = f"{RED}NO MATCH IN INDEX{RESET}"
        right_hdr = "─ FRAME · NONE ─────────────"
    else:
        page_id = pages[min(scan_index, len(pages) - 1)].page_id
        status_txt = f"{BRIGHT_YELLOW}SCANNING {page_id}...{RESET}"
        right_hdr = "─ FRAME · LOCKED ───────────"

    query_display = f"{BRIGHT_WHITE}{query[:13]:<13}{RESET}"
    line1 = f"{CYAN}╭─{RESET} {BRIGHT_WHITE}AI VIDEO LAB · KEYWORD INDEX{RESET} {CYAN}───────────────────────────╮{RESET}"
    line2 = pad_visible(
        f"{CYAN}│{RESET} Query: [{query_display}]  Status: {status_txt}", WIDTH - 1
    ) + f"{CYAN}│{RESET}"
    line3 = f"{CYAN}├─ INDEX PAGES ({len(pages)}) ───────────┬{right_hdr}┤{RESET}"

    left_rows = _render_left_panel(pages, scan_index, result, effective_found)
    right_rows = _render_right_panel(result, effective_found)

    body_lines: list[str] = []
    for left, right in zip(left_rows, right_rows):
        body_lines.append(
            f"{CYAN}│{RESET}{left}{CYAN}│{RESET}{right}{CYAN}│{RESET}"
        )

    line16 = f"{CYAN}├─────────────────────────────┴────────────────────────────┤{RESET}"

    if effective_found and result is not None:
        total_quads = TOTAL_FRAMES * 4
        skipped_pct = (1.0 - 1.0 / total_quads) * 100.0
        summary = (
            f" Opened: {BRIGHT_GREEN}1/{TOTAL_FRAMES}{RESET} frames · "
            f"{BRIGHT_GREEN}1/4{RESET} quadrants · "
            f"{BRIGHT_CYAN}{skipped_pct:.1f}% skipped{RESET}"
        )
    elif found and result is None:
        summary = f" {RED}0 frames opened · query not in index{RESET}"
    else:
        summary = f" {YELLOW}Checking page {scan_index + 1}/{len(pages)} · 0 frames decoded{RESET}"

    line17 = pad_visible(f"{CYAN}│{RESET}{summary}", WIDTH - 1) + f"{CYAN}│{RESET}"
    line18 = (
        f"{CYAN}╰─{RESET} {DIM}[Ctrl+C] quit{RESET} "
        f"{CYAN}───────────────{RESET} {DIM}index-only · zero-decode{RESET} {CYAN}─╯{RESET}"
    )

    lines = [line1, line2, line3, *body_lines, line16, line17, line18]
    return [pad_visible(line, WIDTH) for line in lines[:HEIGHT]]


def run_once(query: str = "snow globe") -> None:
    """Print one finished color picture (<= 60x18) and exit."""
    lines = render_frame(query=query, scan_index=1, found=True)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def run_animation(interval: float = 0.45) -> None:
    """Run the interactive-looking index scan animation until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    sys.stdout.write("\033[?25l\033[2J\033[H")
    sys.stdout.flush()
    try:
        idx = 0
        while not stop:
            query = PLAYLIST[idx % len(PLAYLIST)]
            result = search_index(query)
            target_page = result.page_index if result is not None else len(INDEX_PAGES) - 1

            # Step through pages up to the matching page
            for step in range(target_page + 1):
                if stop:
                    break
                frame = render_frame(query=query, scan_index=step, found=False)
                sys.stdout.write("\033[H" + "\n".join(frame))
                sys.stdout.flush()
                time.sleep(interval)

            # Hold on the opened frame & quadrant
            if not stop:
                frame = render_frame(query=query, scan_index=target_page, found=True)
                sys.stdout.write("\033[H" + "\n".join(frame))
                sys.stdout.flush()
                for _ in range(5):
                    if stop:
                        break
                    time.sleep(interval)

            idx += 1
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(f"{RESET}\033[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = sys.argv[1:] if argv is None else argv
    if "--once" in args:
        run_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
