"""Tests for the Merry Christmas fireplace animation."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
import random

import main

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_once_cli_dimensions_color_and_speed() -> None:
    """Running --once prints a <=60x18 colored picture and exits within 2s."""
    t0 = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - t0

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[38;5;" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = main.strip_ansi(line)
        assert len(visible) <= 60


def test_render_once_exact_grid() -> None:
    """render_once returns 18 rows of exact width 60 (visible)."""
    frame = main.render_once(seed=7)
    assert len(frame) == main.HEIGHT == 18
    for row in frame:
        assert len(main.strip_ansi(row)) == main.WIDTH == 60


def test_letter_targets_within_firebox() -> None:
    """All letter cells for MERRY CHRISTMAS fit inside the firebox."""
    cells, total_letters = main.build_letter_targets()
    assert total_letters == len("MERRY") + len("CHRISTMAS")
    assert len(cells) > 0
    for r, c, ch, idx in cells:
        assert 0 <= r < main.FIRE_HEIGHT
        assert 0 <= c < main.FIRE_WIDTH
        assert ch != " "
        assert 0 <= idx < total_letters


def test_step_fire_bounds() -> None:
    """step_fire keeps all heat values clamped between 0.0 and 1.0."""
    buf = main.create_fire_buffer()
    rng = random.Random(123)
    cells, total_letters = main.build_letter_targets()
    for i in range(15):
        main.step_fire(buf, rng, t=i * 0.1, letter_cells=cells, revealed_letters=float(total_letters))

    max_val = max(val for row in buf for val in row)
    min_val = min(val for row in buf for val in row)
    assert 0.0 <= min_val <= max_val <= 1.0
    assert max_val > 0.2


def test_main_once_in_process() -> None:
    """main(['--once']) writes colored output and returns 0."""
    out = io.StringIO()
    with redirect_stdout(out):
        rc = main.main(["--once"])
    assert rc == 0
    text = out.getvalue()
    assert "\x1b[0m" in text
    assert len(text.splitlines()) <= 18
