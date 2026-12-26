"""Tests for Six geese sitting on nests as eggs hatch."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import main

SCENE_DIR = Path(__file__).resolve().parent
MAIN_PY = SCENE_DIR / "main.py"


def test_once_cli_runs_fast_and_fits_60x18() -> None:
    """Running `main.py --once` exits 0 within 2s and outputs <= 60x18 with ANSI color."""
    result = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "\x1b[" in result.stdout, "Expected ANSI colour codes in --once output"

    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= 18, f"Expected at most 18 lines, got {len(lines)}"
    for idx, line in enumerate(lines):
        plain = main.strip_ansi(line)
        assert len(plain) <= 60, f"Line {idx} exceeds 60 cols ({len(plain)}): {plain!r}"


def test_render_frame_dimensions_across_full_cycle() -> None:
    """Every frame in the animation cycle fits within 60x18 and contains 6 nests."""
    for tick in range(0, 125, 5):
        frame = main.render_frame(tick)
        lines = frame.splitlines()
        assert len(lines) == main.HEIGHT == 18
        for idx, line in enumerate(lines):
            plain = main.strip_ansi(line)
            assert len(plain) <= main.WIDTH == 60, f"tick={tick} line={idx} len={len(plain)}"
        plain_all = main.strip_ansi(frame)
        assert plain_all.count("`═══════════'") == 6  # 6 woven nests


def test_compute_nest_state_progresses_through_all_stages() -> None:
    """Each goose progresses from sitting -> wobble -> crack -> hatching -> hatched."""
    seen_stages = {main.compute_nest_state(tick, 0).stage for tick in range(120)}
    assert seen_stages == {
        main.STAGE_SITTING,
        main.STAGE_WOBBLE,
        main.STAGE_CRACK,
        main.STAGE_HATCHING,
        main.STAGE_HATCHED,
    }


def test_canvas_clips_out_of_bounds_safely() -> None:
    """Drawing outside Canvas bounds must not raise or expand dimensions."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-5, 0, "X", main.RED)
    canvas.put(100, 100, "Y", main.RED)
    canvas.draw_text(8, 2, "HELLO", main.WHITE)
    lines = canvas.render_lines()
    assert len(lines) == 4
    assert all(len(main.strip_ansi(line)) == 10 for line in lines)
    assert main.strip_ansi(lines[2]).endswith("HE")


def test_run_once_writes_to_custom_stream() -> None:
    """run_once writes a complete frame ending in a newline."""
    buf = io.StringIO()
    main.run_once(stream=buf)
    output = buf.getvalue()
    assert output.endswith("\n")
    assert "Day 6: Six Geese a-Laying" in main.strip_ansi(output)


def test_run_animation_handles_keyboard_interrupt(monkeypatch) -> None:
    """Animation loop exits cleanly without traceback on Ctrl+C."""
    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)

    def raise_interrupt(_seconds: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", raise_interrupt)
    main.run_animation(fps=10.0)
    assert buf.getvalue().endswith(main.RESET)
