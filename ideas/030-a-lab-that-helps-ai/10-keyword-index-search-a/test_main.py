"""Tests for the AI Video Lab Keyword Index terminal scene."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import time

import main

MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def _strip_ansi(text: str) -> str:
    return main.ANSI_RE.sub("", text)


def test_search_index_finds_expected_page_frame_and_quadrant() -> None:
    res = main.search_index("snow globe")
    assert res is not None
    assert res.page.page_id == "P2"
    assert res.entry.frame_id == 14
    assert res.entry.quadrant == "Q2"
    assert res.pages_checked == 2


def test_search_index_normalizes_whitespace_and_case() -> None:
    res = main.search_index("  RED   Mug ")
    assert res is not None
    assert res.page.page_id == "P1"
    assert res.entry.frame_id == 2
    assert res.entry.quadrant == "Q1"


def test_search_index_handles_missing_and_empty_queries() -> None:
    assert main.search_index("") is None
    assert main.search_index("   ") is None
    assert main.search_index("nonexistent object") is None


def test_index_pages_invariants() -> None:
    seen_keywords: set[str] = set()
    for page in main.INDEX_PAGES:
        low_s, high_s = page.frame_range.split("-")
        low, high = int(low_s), int(high_s)
        assert 1 <= low < high <= main.TOTAL_FRAMES
        for entry in page.entries:
            assert entry.keyword not in seen_keywords
            seen_keywords.add(entry.keyword)
            assert low <= entry.frame_id <= high
            assert entry.quadrant in main.QUADRANT_ORDER
            assert len(entry.art) == 3
            assert all(len(row) <= 8 for row in entry.art)


def test_render_frame_fits_60x18_for_all_states() -> None:
    cases = [
        ("red mug", 0, True),       # Q1
        ("snow globe", 1, True),    # Q2
        ("toy train", 2, True),     # Q3
        ("open book", 3, True),     # Q4
        ("snow globe", 0, False),   # scanning
        ("missing item", 0, True),  # no match
    ]
    for query, scan_idx, found in cases:
        lines = main.render_frame(query=query, scan_index=scan_idx, found=found)
        assert len(lines) <= main.HEIGHT
        for line in lines:
            assert main.visible_len(line) <= main.WIDTH


def test_render_frame_opens_only_one_quadrant_on_hit() -> None:
    lines = main.render_frame(query="snow globe", scan_index=1, found=True)
    plain = "\n".join(_strip_ansi(line) for line in lines)
    assert plain.count("closed") == 3
    assert "Only Q2 (TR)" in plain
    assert "3 sealed" in plain
    assert "Other 31 frames: unopened" in plain


def test_once_cli_runs_fast_in_color_and_fits_60x18() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\033[" in proc.stdout

    output_lines = proc.stdout.splitlines()
    assert 1 <= len(output_lines) <= 18
    for line in output_lines:
        assert len(_strip_ansi(line)) <= 60

    plain = _strip_ansi(proc.stdout)
    assert "KEYWORD INDEX" in plain
    assert "MATCH:" in plain
    assert plain.count("closed") == 3
