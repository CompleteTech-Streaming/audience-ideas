"""Tests for Eight maids milking cows in rhythm."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_once_cli_dimensions_color_and_speed() -> None:
    """--once prints a <=60x18 colored picture and exits 0 within 2 seconds."""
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
        assert len(main.strip_ansi(line)) <= 60

    plain = main.strip_ansi(proc.stdout)
    for idx in range(1, 9):
        assert f"[{idx}]" in plain


def test_render_frame_exact_dimensions_all_patterns() -> None:
    """Every frame across Sync, Wave, and Tutti bars is exactly 60x18."""
    for tick in range(48):
        frame = main.render_frame(tick)
        lines = frame.splitlines()
        assert len(lines) == 18, f"tick={tick} had {len(lines)} lines"
        for row_idx, line in enumerate(lines):
            vis_len = len(main.strip_ansi(line))
            assert vis_len == 60, f"tick={tick} row={row_idx} width={vis_len}"


def test_rhythm_patterns() -> None:
    """Verify Sync, Wave, and Tutti milking schedules."""
    # Sync (bar 0, tick 0..7): even maids on beat 1 (tick 0), odd on beat 2 (tick 2)
    assert [main.is_maid_active(i, 0) for i in range(8)] == [
        True, False, True, False, True, False, True, False
    ]
    assert [main.is_maid_active(i, 1) for i in range(8)] == [False] * 8
    assert [main.is_maid_active(i, 2) for i in range(8)] == [
        False, True, False, True, False, True, False, True
    ]

    # Wave (bar 2, tick 16..23): one maid per tick
    for step in range(8):
        active = [i for i in range(8) if main.is_maid_active(i, 16 + step)]
        assert active == [step]

    # Tutti (bar 4, tick 32..39): all 8 on ticks 32 and 36
    assert all(main.is_maid_active(i, 32) for i in range(8))
    assert not any(main.is_maid_active(i, 33) for i in range(8))
    assert all(main.is_maid_active(i, 36) for i in range(8))


def test_pail_levels_and_wrapping() -> None:
    """Pail levels stay in 1..8 and completed pails increment monotonically."""
    prev_total = 0
    for tick in range(60):
        levels, total = main.compute_state(tick)
        assert len(levels) == 8
        assert all(1 <= lvl <= 8 for lvl in levels)
        assert total >= prev_total
        prev_total = total
    assert prev_total > 0


def test_ctrl_c_clean_exit() -> None:
    """KeyboardInterrupt exits cleanly and restores terminal cursor."""
    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf), mock.patch(
        "main.time.sleep", side_effect=KeyboardInterrupt
    ):
        rc = main.main([])

    out = buf.getvalue()
    assert rc == 0
    assert main.HIDE_CURSOR in out
    assert out.endswith(main.RESET + main.SHOW_CURSOR + "\n")
