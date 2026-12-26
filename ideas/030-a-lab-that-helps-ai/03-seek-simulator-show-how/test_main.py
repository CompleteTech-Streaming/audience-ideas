"""Tests for the Seek Simulator terminal program."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from main import (
    GOP_SIZES,
    HEIGHT,
    WIDTH,
    compute_seek_plan,
    main,
    render_frame,
    run_once,
    strip_ansi,
    visible_len,
)

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_compute_seek_plan_values() -> None:
    """Verify keyframe and frame read counts for GOP 1, 4, 30, 250."""
    plans = {g: compute_seek_plan(247, g) for g in GOP_SIZES}

    assert plans[1].keyframe == 247
    assert plans[1].frames_to_read == 1

    assert plans[4].keyframe == 244
    assert plans[4].frames_to_read == 4

    assert plans[30].keyframe == 240
    assert plans[30].frames_to_read == 8

    assert plans[250].keyframe == 0
    assert plans[250].frames_to_read == 248


def test_compute_seek_plan_boundaries() -> None:
    """Check frame 0 and exact keyframe boundary 250."""
    for gop in GOP_SIZES:
        p0 = compute_seek_plan(0, gop)
        assert p0.keyframe == 0
        assert p0.frames_to_read == 1

    p250 = compute_seek_plan(250, 250)
    assert p250.keyframe == 250
    assert p250.frames_to_read == 1


def test_compute_seek_plan_invalid_inputs() -> None:
    """Reject negative targets and non-positive GOP sizes."""
    with pytest.raises(ValueError):
        compute_seek_plan(-1, 30)
    with pytest.raises(ValueError):
        compute_seek_plan(10, 0)


@pytest.mark.parametrize("target", [0, 31, 145, 247, 255])
def test_render_frame_fits_60_by_18(target: int) -> None:
    """Every rendered frame must fit strictly within 60 columns by 18 rows."""
    lines = render_frame(target=target)
    assert len(lines) == HEIGHT
    for line in lines:
        assert visible_len(line) == WIDTH


def test_render_frame_mid_animation_fits() -> None:
    """Mid-animation progress state also fits 60x18."""
    progress = {1: 1, 4: 2, 30: 5, 250: 120}
    lines = render_frame(target=247, progress=progress, tick=3)
    assert len(lines) == HEIGHT
    for line in lines:
        assert visible_len(line) == WIDTH


def test_main_once_and_bad_target(capsys: pytest.CaptureFixture[str]) -> None:
    """Verify --once exits 0 and out-of-range --target exits 2."""
    assert main(["--once", "--target", "247"]) == 0
    captured = capsys.readouterr()
    assert "\x1b[" in captured.out
    plain_lines = strip_ansi(captured.out).splitlines()
    assert len(plain_lines) <= HEIGHT
    assert all(len(line) <= WIDTH for line in plain_lines)

    assert main(["--once", "--target", "300"]) == 2


def test_cli_once_subprocess() -> None:
    """Run main.py --once as a subprocess and verify speed, color, and size."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in proc.stdout
    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert len(plain_lines) <= HEIGHT
    assert all(len(line) <= WIDTH for line in plain_lines)
    assert "SEEK SIMULATOR" in plain_lines[1]
    assert "248" in proc.stdout
