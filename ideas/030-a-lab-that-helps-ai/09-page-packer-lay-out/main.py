"""Page packer: lay out plain text as four tidy pages on one 1920x1080 frame
and locate the page and quadrant holding a given word.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import sys
import time

FRAME_WIDTH = 1920
FRAME_HEIGHT = 1080
QUADRANT_WIDTH = FRAME_WIDTH // 2
QUADRANT_HEIGHT = FRAME_HEIGHT // 2

MARGIN_X = 48
MARGIN_Y = 60
GLYPH_W = 32
GLYPH_H = 76

DEFAULT_LINE_WIDTH = 26
DEFAULT_LINES_PER_PAGE = 5
MAX_COLS = 60
MAX_ROWS = 18

QUADRANTS: tuple[tuple[int, str, str, int, int, int, int], ...] = (
    (1, "TL", "Top-Left", 0, 0, QUADRANT_WIDTH, QUADRANT_HEIGHT),
    (2, "TR", "Top-Right", QUADRANT_WIDTH, 0, FRAME_WIDTH, QUADRANT_HEIGHT),
    (3, "BL", "Bottom-Left", 0, QUADRANT_HEIGHT, QUADRANT_WIDTH, FRAME_HEIGHT),
    (4, "BR", "Bottom-Right", QUADRANT_WIDTH, QUADRANT_HEIGHT, FRAME_WIDTH, FRAME_HEIGHT),
)

SAMPLE_TEXT = (
    "Snow falls softly outside the winter video lab. "
    "Four tidy pages pack plain text into one crisp HD frame. "
    "A warm lantern glows beside the index desk as frames stream by. "
    "Each quadrant holds five clean lines for fast visual lookup. "
    "When a query arrives, the beacon highlights the exact page. "
    "Even a hidden cipher or bright aurora word is found at once. "
    "Every pixel coordinate maps back to its 960x540 tile. "
    "Models read all four pages in a single glance."
)

SAMPLE_QUERIES: tuple[str, ...] = ("lantern", "quadrant", "beacon", "aurora", "frame")

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
MAGENTA = "\x1b[35m"
WHITE = "\x1b[97m"
GRAY = "\x1b[90m"
BG_BLUE = "\x1b[44m"
HIGHLIGHT = "\x1b[1;30;103m"


@dataclass(frozen=True)
class Page:
    page_num: int
    quadrant: str
    quadrant_name: str
    bounds: tuple[int, int, int, int]
    lines: tuple[str, ...]
    overflow: bool = False


@dataclass(frozen=True)
class WordMatch:
    word: str
    page_num: int
    quadrant: str
    quadrant_name: str
    bounds: tuple[int, int, int, int]
    line_idx: int
    col_idx: int
    pixel_x: int
    pixel_y: int


def visible_len(text: str) -> int:
    """Return the printable character count after stripping ANSI escapes."""
    return len(ANSI_RE.sub("", text))


def wrap_text(text: str, width: int = DEFAULT_LINE_WIDTH) -> list[str]:
    """Wrap plain text into lines of at most `width` characters."""
    if width <= 0:
        raise ValueError("width must be positive")
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current = ""
    for word in words:
        while len(word) > width:
            if current:
                lines.append(current)
                current = ""
            lines.append(word[:width])
            word = word[width:]
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current = f"{current} {word}"
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def pack_pages(
    text: str,
    lines_per_page: int = DEFAULT_LINES_PER_PAGE,
    line_width: int = DEFAULT_LINE_WIDTH,
) -> list[Page]:
    """Pack plain text into four tidy pages mapped to 1920x1080 quadrants."""
    if lines_per_page <= 0:
        raise ValueError("lines_per_page must be positive")
    wrapped = wrap_text(text, width=line_width)
    capacity = lines_per_page * len(QUADRANTS)
    overflow = len(wrapped) > capacity

    pages: list[Page] = []
    for idx, (page_num, code, name, x0, y0, x1, y1) in enumerate(QUADRANTS):
        start = idx * lines_per_page
        end = start + lines_per_page
        chunk = tuple(wrapped[start:end])
        pages.append(
            Page(
                page_num=page_num,
                quadrant=code,
                quadrant_name=name,
                bounds=(x0, y0, x1, y1),
                lines=chunk,
                overflow=overflow and idx == len(QUADRANTS) - 1,
            )
        )
    return pages


def _word_pattern(word: str) -> re.Pattern[str]:
    escaped = re.escape(word.strip())
    return re.compile(rf"(?<!\w){escaped}(?!\w)", re.IGNORECASE)


def find_word(pages: list[Page], word: str) -> WordMatch | None:
    """Find the first page and 1920x1080 quadrant containing `word`."""
    cleaned = word.strip()
    if not cleaned:
        return None
    pattern = _word_pattern(cleaned)
    for page in pages:
        x0, y0, _, _ = page.bounds
        for line_idx, line in enumerate(page.lines):
            m = pattern.search(line)
            if m:
                col_idx = m.start()
                pixel_x = x0 + MARGIN_X + col_idx * GLYPH_W
                pixel_y = y0 + MARGIN_Y + line_idx * GLYPH_H
                return WordMatch(
                    word=m.group(0),
                    page_num=page.page_num,
                    quadrant=page.quadrant,
                    quadrant_name=page.quadrant_name,
                    bounds=page.bounds,
                    line_idx=line_idx,
                    col_idx=col_idx,
                    pixel_x=pixel_x,
                    pixel_y=pixel_y,
                )
    return None


def _format_page_line(
    raw_line: str,
    width: int,
    highlight_span: tuple[int, int] | None,
    dim_text: bool,
) -> str:
    padded = raw_line.ljust(width)[:width]
    if highlight_span is None:
        tone = GRAY if dim_text else WHITE
        return f"{tone}{padded}{RESET}"
    start, end = highlight_span
    before = padded[:start]
    target = padded[start:end]
    after = padded[end:]
    return f"{WHITE}{before}{HIGHLIGHT}{target}{RESET}{WHITE}{after}{RESET}"


def _render_page_box(
    page: Page,
    match: WordMatch | None,
    revealed_lines: int | None = None,
    line_width: int = DEFAULT_LINE_WIDTH,
) -> list[str]:
    is_hit = match is not None and match.page_num == page.page_num
    dim_text = match is not None and not is_hit
    border_color = BRIGHT_GREEN if is_hit else (CYAN if match is None else GRAY)

    x0, y0, _, _ = page.bounds
    header_label = f" P{page.page_num} {page.quadrant} ({x0},{y0}) "
    if is_hit:
        header_label = f" *P{page.page_num} {page.quadrant} ({x0},{y0}) "
    inner_w = line_width + 2
    fill_len = max(0, inner_w - 1 - len(header_label))
    top = f"{border_color}┌─{header_label}{'─' * fill_len}┐{RESET}"
    bottom = f"{border_color}└{'─' * inner_w}┘{RESET}"

    rows = [top]
    max_show = DEFAULT_LINES_PER_PAGE if revealed_lines is None else max(0, revealed_lines)
    for line_idx in range(DEFAULT_LINES_PER_PAGE):
        raw = page.lines[line_idx] if line_idx < len(page.lines) and line_idx < max_show else ""
        span = None
        if is_hit and match is not None and match.line_idx == line_idx:
            span = (match.col_idx, match.col_idx + len(match.word))
        content = _format_page_line(raw, line_width, span, dim_text)
        rows.append(f"{border_color}│{RESET} {content} {border_color}│{RESET}")
    rows.append(bottom)
    return rows


def render_frame(
    pages: list[Page],
    query: str,
    match: WordMatch | None,
    revealed_per_page: tuple[int, int, int, int] | None = None,
    status_tag: str = "READY",
) -> list[str]:
    """Render a 60x17 ANSI-coloured view of the 4-page 1920x1080 frame."""
    counts = revealed_per_page or (
        DEFAULT_LINES_PER_PAGE,
        DEFAULT_LINES_PER_PAGE,
        DEFAULT_LINES_PER_PAGE,
        DEFAULT_LINES_PER_PAGE,
    )

    title_left = f" PAGE PACKER {FRAME_WIDTH}x{FRAME_HEIGHT}"
    title_right = f"[{status_tag}] "
    gap = max(1, MAX_COLS - len(title_left) - len(title_right))
    banner = f"{BOLD}{WHITE}{BG_BLUE}{title_left}{' ' * gap}{title_right}{RESET}"

    boxes = [
        _render_page_box(pages[i], match, revealed_lines=counts[i])
        for i in range(4)
    ]

    lines = [banner]
    for row_idx in range(len(boxes[0])):
        lines.append(f"{boxes[0][row_idx]}{boxes[1][row_idx]}")
    for row_idx in range(len(boxes[2])):
        lines.append(f"{boxes[2][row_idx]}{boxes[3][row_idx]}")

    if match is not None:
        x0, y0, x1, y1 = match.bounds
        result_line = (
            f"{BRIGHT_YELLOW}FIND \"{query}\"{RESET} -> "
            f"{BRIGHT_GREEN}P{match.page_num} {match.quadrant}{RESET} "
            f"{CYAN}L{match.line_idx + 1}:C{match.col_idx + 1}{RESET} "
            f"{GRAY}@ ({match.pixel_x},{match.pixel_y}) [{x0},{y0}..{x1},{y1}]{RESET}"
        )
    elif query.strip():
        result_line = (
            f"{BRIGHT_YELLOW}FIND \"{query}\"{RESET} -> "
            f"{MAGENTA}Scanning 4 quadrants on 1920x1080...{RESET}"
        )
    else:
        result_line = f"{CYAN}Packing plain text into 4 tidy 960x540 quadrants...{RESET}"

    if visible_len(result_line) > MAX_COLS:
        # Trim gracefully while preserving key coordinates.
        result_line = (
            f"{BRIGHT_YELLOW}FIND \"{query}\"{RESET} -> "
            f"{BRIGHT_GREEN}P{match.page_num} {match.quadrant}{RESET} "
            f"@ ({match.pixel_x},{match.pixel_y})"
            if match is not None
            else result_line[:MAX_COLS]
        )

    packed_lines = sum(min(c, len(p.lines)) for c, p in zip(counts, pages))
    footer = (
        f"{DIM}4x(960x540) | {packed_lines}/20 lines | "
        f"Query: {query or '-'} | Ctrl+C quit{RESET}"
    )

    lines.append(result_line)
    lines.append(footer)
    return lines


def run_once(text: str = SAMPLE_TEXT, query: str = "lantern") -> str:
    """Build and return the finished 60x17 ANSI picture as a string."""
    pages = pack_pages(text)
    match = find_word(pages, query)
    lines = render_frame(pages, query, match, status_tag="PACKED")
    return "\n".join(lines)


def run_animation(text: str = SAMPLE_TEXT, queries: tuple[str, ...] = SAMPLE_QUERIES) -> None:
    """Run the 60x18 terminal animation until Ctrl+C."""
    pages = pack_pages(text)
    hide_cursor = "\x1b[?25l"
    show_cursor = "\x1b[?25h"
    clear_home = "\x1b[2J\x1b[H"
    home = "\x1b[H"

    sys.stdout.write(hide_cursor + clear_home)
    sys.stdout.flush()
    try:
        while True:
            # Phase 1: Pack lines tidily into each quadrant
            for step in range(1, 21):
                counts = (
                    min(5, step),
                    min(5, max(0, step - 5)),
                    min(5, max(0, step - 10)),
                    min(5, max(0, step - 15)),
                )
                frame = render_frame(
                    pages,
                    query="",
                    match=None,
                    revealed_per_page=counts,
                    status_tag="PACKING",
                )
                sys.stdout.write(home + "\n".join(frame) + "\x1b[J")
                sys.stdout.flush()
                time.sleep(0.08)

            # Phase 2: Scan and highlight each query word
            for query in queries:
                scan_frame = render_frame(pages, query=query, match=None, status_tag="SCAN")
                sys.stdout.write(home + "\n".join(scan_frame) + "\x1b[J")
                sys.stdout.flush()
                time.sleep(0.45)

                match = find_word(pages, query)
                hit_frame = render_frame(pages, query=query, match=match, status_tag="FOUND")
                sys.stdout.write(home + "\n".join(hit_frame) + "\x1b[J")
                sys.stdout.flush()
                time.sleep(1.35)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"{RESET}{show_cursor}\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Pack plain text into 4 tidy pages on a 1920x1080 frame and locate words."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished colour picture (at most 60x18) and exit.",
    )
    parser.add_argument(
        "--query",
        default="lantern",
        help="Word to locate in the packed pages (used with --once).",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(run_once(query=args.query))
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
