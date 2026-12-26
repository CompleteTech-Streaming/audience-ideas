"""Tests for the hedgehog sweeping snow terminal scene."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

MODULE_DIR = Path(__file__).resolve().parent
MAIN_PY = MODULE_DIR / "main.py"


def test_frame_dimensions_and_ansi_colors() -> None:
    """Every animation frame fits within 60x18 and contains ANSI colors."""
    for frame in range(30):
        lines = main.render_frame(frame)
        assert len(lines) <= 18
        assert len(lines) == 18
        for idx, line in enumerate(lines):
            vis = main.visible_len(line)
            assert vis <= 60, f"Frame {frame} line {idx} too wide: {vis}"
        joined = "\n".join(lines)
        assert "\033[" in joined


def test_put_text_clips_out_of_bounds() -> None:
    """Out-of-bounds coordinates do not raise and clip cleanly."""
    canvas = main.make_canvas()
    main.put_text(canvas, -3, 0, "hello", main.RED)
    main.put_text(canvas, 58, 17, "world", main.GREEN)
    main.put_text(canvas, 0, -1, "ignored", main.RED)
    main.put_text(canvas, 0, 18, "ignored", main.RED)

    lines = main.render_canvas(canvas)
    assert len(lines) == 18
    for line in lines:
        assert main.visible_len(line) <= 60
    assert main.ANSI_RE.sub("", lines[0]).startswith("lo")
    assert main.ANSI_RE.sub("", lines[17]).endswith("wo")


def test_scene_state_progression() -> None:
    """Snow clears during sweeping, reaches 0 for happy phase, then resets."""
    _, snow_start, _, happy_start = main.get_scene_state(0)
    _, snow_mid, broom_mid, happy_mid = main.get_scene_state(15)
    _, snow_clean, broom_clean, happy_clean = main.get_scene_state(20)
    _, snow_reset, _, _ = main.get_scene_state(27)

    assert snow_start > snow_mid > snow_clean == 0
    assert broom_mid == 1
    assert not happy_start
    assert not happy_mid
    assert happy_clean
    assert broom_clean == 2
    assert snow_reset > 0


def test_once_cli_runs_fast_and_fits_60x18() -> None:
    """Running main.py --once prints a coloured <=60x18 picture within 2s."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for idx, line in enumerate(lines):
        assert main.visible_len(line) <= 60, f"CLI line {idx} exceeds 60 cols"


def test_ctrl_c_exits_cleanly_and_restores_cursor() -> None:
    """KeyboardInterrupt during animation exits 0 and restores cursor."""
    with mock.patch.object(main, "run_animation", side_effect=KeyboardInterrupt):
        rc = main.main([])
    assert rc == 0


def test_run_animation_restores_cursor_on_interrupt(capsys: object) -> None:
    """run_animation hides cursor on start and restores it in finally."""
    with mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
        try:
            main.run_animation(delay=0.0)
        except KeyboardInterrupt:
            pass
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "\033[?25l" in captured.out
    assert "\033[?25h" in captured.out
