"""Tests for Fair Race terminal scene."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from main import (
    ANSI_RE,
    HEIGHT,
    WIDTH,
    RoundResult,
    default_noisy_race,
    evaluate_race,
    render_frame,
    round_order,
    visible_len,
)

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_round_order_alternates() -> None:
    assert [round_order(i) for i in range(1, 7)] == [
        "A -> B",
        "B -> A",
        "A -> B",
        "B -> A",
        "A -> B",
        "B -> A",
    ]


def test_round_order_rejects_non_positive() -> None:
    with pytest.raises(ValueError):
        round_order(0)
    with pytest.raises(ValueError):
        round_order(-2)


def test_evaluate_race_empty_and_single_round_refuse_winner() -> None:
    empty = evaluate_race([])
    assert empty.winner is None
    assert empty.rounds == 0

    single = evaluate_race([RoundResult(1, "A -> B", 40.0, 45.0)])
    assert single.winner is None
    assert single.rounds == 1


def test_evaluate_race_refuses_noisy_timing() -> None:
    results = default_noisy_race(6)
    ev = evaluate_race(results)
    assert ev.rounds == 6
    assert ev.winner is None
    assert abs(ev.mean_diff_ms) <= ev.noise_margin_ms


def test_evaluate_race_refuses_exact_tie() -> None:
    tied = [
        RoundResult(i, round_order(i), 42.0, 42.0)
        for i in range(1, 7)
    ]
    ev = evaluate_race(tied)
    assert ev.winner is None


def test_evaluate_race_detects_clear_winner_a_or_b() -> None:
    a_wins = [
        RoundResult(i, round_order(i), 35.0 + (i % 2) * 0.4, 43.0)
        for i in range(1, 7)
    ]
    ev_a = evaluate_race(a_wins)
    assert ev_a.winner == "A"
    assert ev_a.mean_diff_ms > ev_a.noise_margin_ms

    b_wins = [
        RoundResult(i, round_order(i), 44.0, 36.0 + (i % 2) * 0.4)
        for i in range(1, 7)
    ]
    ev_b = evaluate_race(b_wins)
    assert ev_b.winner == "B"
    assert abs(ev_b.mean_diff_ms) > ev_b.noise_margin_ms


@pytest.mark.parametrize(
    "results,active_round",
    [
        ([], 1),
        (default_noisy_race(3), 4),
        (default_noisy_race(6), None),
        (
            [RoundResult(i, round_order(i), 45.0, 36.0) for i in range(1, 7)],
            None,
        ),
    ],
)
def test_render_frame_fits_60x18(
    results: list[RoundResult], active_round: int | None
) -> None:
    lines = render_frame(results, total_rounds=6, active_round=active_round)
    assert len(lines) == HEIGHT
    for line in lines:
        assert visible_len(line) == WIDTH


def test_cli_once_prints_colored_60x18_and_exits_fast() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    output_lines = proc.stdout.splitlines()
    assert len(output_lines) == HEIGHT
    for line in output_lines:
        assert visible_len(line) <= WIDTH
    assert "\x1b[" in proc.stdout
    plain = ANSI_RE.sub("", proc.stdout)
    assert "NO WINNER" in plain
    assert "A->B" in plain
    assert "B->A" in plain
