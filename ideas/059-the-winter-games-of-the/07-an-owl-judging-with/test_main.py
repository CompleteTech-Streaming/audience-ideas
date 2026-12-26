"""Tests for the Winter Games Owl Judge animation."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import main

SCRIPT_PATH = Path(__file__).with_name("main.py")


def test_once_cli_prints_valid_colored_frame() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert main.visible_len(line) <= main.WIDTH


def test_run_once_writes_to_stream() -> None:
    buf = io.StringIO()
    main.run_once(stream=buf)
    output = buf.getvalue()
    lines = output.rstrip("\n").split("\n")
    assert len(lines) == main.HEIGHT
    assert all(main.visible_len(line) == main.WIDTH for line in lines)
    assert "10.0" in output
    assert "Snow Hare" in output


def test_all_phases_and_expressions_fit_bounds() -> None:
    cases = [
        main.SceneState("Arctic Fox", "Figure Skating", "9.8", "watch", tick=0, look=-1, blink=False),
        main.SceneState("Arctic Fox", "Figure Skating", "9.8", "watch", tick=1, look=1, blink=True),
        main.SceneState("Snow Hare", "Ski Jump", "10.0", "think", tick=2, look=0, blink=False),
        main.SceneState("Snow Hare", "Ski Jump", "10.0", "raise", tick=3, look=0, blink=False),
        main.SceneState("Snow Hare", "Ski Jump", "10.0", "reveal", tick=4, look=0, blink=False),
        main.SceneState("Pine Marten", "Slalom", "8.7", "reveal", tick=5, look=0, blink=False),
    ]
    for state in cases:
        frame = main.build_frame(state)
        lines = frame.split("\n")
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert main.visible_len(line) == main.WIDTH


def test_reveal_distinguishes_perfect_and_normal_scores() -> None:
    perfect = main.build_frame(main.SceneState("Snow Hare", "Ski Jump", "10.0", "reveal", tick=2))
    normal = main.build_frame(main.SceneState("Pine Marten", "Slalom", "8.7", "reveal", tick=2))
    assert "HOOT!" in perfect
    assert "Hoot!" in normal
    assert "8.7" in normal


def test_frame_sequence_covers_all_contestants_and_phases() -> None:
    seq = main.frame_sequence()
    assert len(seq) > 0
    phases = {s.phase for s in seq}
    assert phases == {"watch", "think", "raise", "reveal"}
    contestants = {s.contestant for s in seq}
    assert contestants == {name for name, _, _ in main.CONTESTANTS}


def test_visible_len_strips_ansi() -> None:
    colored = f"{main.GOLD}{main.BOLD}10.0{main.RESET}"
    assert main.visible_len(colored) == 4


def test_parse_args_once_flag() -> None:
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True
