"""Tests for the speculative decoding race visualizer."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import time

import main as app

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_visible_len_strips_ansi() -> None:
    colored = f"{app.GREEN}hello{app.RESET} {app.RED}world{app.RESET}"
    assert app.visible_len(colored) == 11


def test_truncate_visible_respects_max_len() -> None:
    colored = f"{app.CYAN}abcdefghij{app.RESET}"
    trimmed = app.truncate_visible(colored, 5)
    assert app.visible_len(trimmed) == 5
    assert trimmed.endswith(app.RESET)


def test_evaluate_round_partial_accept() -> None:
    accepted, rejected_idx, corrected, emitted = app.evaluate_round(
        ("a", "b", "c", "d"),
        ("a", "b", "x", "y"),
    )
    assert accepted == 2
    assert rejected_idx == 2
    assert corrected == "x"
    assert emitted == ["a", "b", "x"]


def test_evaluate_round_first_token_rejected() -> None:
    accepted, rejected_idx, corrected, emitted = app.evaluate_round(
        ("wrong", "b", "c"),
        ("right", "b", "c"),
    )
    assert accepted == 0
    assert rejected_idx == 0
    assert corrected == "right"
    assert emitted == ["right"]


def test_evaluate_round_all_accepted() -> None:
    accepted, rejected_idx, corrected, emitted = app.evaluate_round(
        ("a", "b", "c"),
        ("a", "b", "c"),
    )
    assert accepted == 3
    assert rejected_idx is None
    assert corrected == "+"
    assert emitted == ["a", "b", "c"]


def test_advance_round_updates_metrics_and_wraps_clips() -> None:
    state = app.SimulationState()
    total_rounds = sum(len(c.rounds) for c in app.CLIPS)
    for _ in range(total_rounds + 1):
        app.advance_round(state)
    assert state.std_tokens == total_rounds + 1
    assert state.spec_tokens >= state.std_tokens
    assert state.speedup >= 1.0
    assert 0.0 <= state.acceptance_rate <= 100.0
    assert len(state.speedup_history) <= 18


def test_render_frame_dimensions_in_both_phases() -> None:
    state = app.SimulationState()
    state.current_draft = ("one", "two", "three", "four")
    state.phase = "draft"
    state.draft_revealed = 2
    draft_lines = app.render_frame(state)
    assert len(draft_lines) == app.HEIGHT
    for line in draft_lines:
        assert app.visible_len(line) == app.WIDTH

    app.advance_round(state)
    verify_lines = app.render_frame(state)
    assert len(verify_lines) == app.HEIGHT
    for line in verify_lines:
        assert app.visible_len(line) == app.WIDTH


def test_main_once_cli() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert app.visible_len(line) <= 60
