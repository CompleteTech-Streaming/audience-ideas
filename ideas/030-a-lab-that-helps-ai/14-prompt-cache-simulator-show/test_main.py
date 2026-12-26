"""Tests for the Prompt Cache Simulator."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import main


def test_classify_tokens_same_prefix_and_tail() -> None:
    baseline = ("SYS:", "Watch", "video", "clip", "find", "cats")
    candidate = ("SYS:", "Watch", "video", "clip", "spot", "dogs")
    statuses, diff_idx = main.classify_tokens(baseline, candidate)
    assert diff_idx == 4
    assert statuses == ["hit", "hit", "hit", "hit", "new", "new"]


def test_classify_tokens_early_change_breaks_rest() -> None:
    baseline = ("SYS:", "Watch", "video", "clip", "find", "cats")
    candidate = ("SYS:", "Study", "video", "clip", "spot", "dogs")
    statuses, diff_idx = main.classify_tokens(baseline, candidate)
    assert diff_idx == 1
    assert statuses == ["hit", "changed", "broken", "broken", "broken", "broken"]


def test_classify_tokens_exact_match_and_empty() -> None:
    baseline = ("A", "B", "C")
    statuses, diff_idx = main.classify_tokens(baseline, baseline)
    assert diff_idx == -1
    assert statuses == ["hit", "hit", "hit"]

    empty_statuses, empty_diff = main.classify_tokens(baseline, ())
    assert empty_diff == -1
    assert empty_statuses == []


def test_compute_reuse_stats() -> None:
    assert main.compute_reuse_stats([]) == (0, 0, 0)
    assert main.compute_reuse_stats(["hit", "hit", "new", "new"]) == (2, 2, 50)
    assert main.compute_reuse_stats(["hit", "changed", "broken", "broken"]) == (1, 3, 25)


def test_strip_ansi() -> None:
    colored = f"{main.BRIGHT_GREEN}hello{main.RESET} {main.BG_RED}world{main.RESET}"
    assert main.strip_ansi(colored) == "hello world"


def test_render_frame_dimensions_and_scenarios() -> None:
    for sc in main.SCENARIOS:
        for scan_a, scan_b in ((None, None), (0, 0), (3, 1), (len(sc.same_prefix), 2)):
            lines = main.render_frame(sc, scan_a=scan_a, scan_b=scan_b, tick=5)
            assert len(lines) == main.HEIGHT
            for line in lines:
                visible = main.strip_ansi(line)
                assert len(visible) <= main.WIDTH


def test_cli_once_runs_cleanly_and_fits_60x18() -> None:
    script = Path(__file__).with_name("main.py")
    result = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    assert "\x1b[" in result.stdout
    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(main.strip_ansi(line)) <= main.WIDTH
