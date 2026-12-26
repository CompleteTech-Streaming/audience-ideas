"""Tests for the Crop Planner terminal program."""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys

import pytest

from main import compute_crop, pixel_to_grid, render_frame

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_exact_even_box_unchanged() -> None:
    res = compute_crop(100, 200, 900, 800, frame_w=1920, frame_h=1080)
    assert (res.left, res.top, res.right, res.bottom) == (100, 200, 1020, 280)
    assert (res.out_w, res.out_h) == (800, 600)
    assert not res.clamped
    assert not res.snapped


def test_odd_coordinates_snap_to_even_and_stay_inside() -> None:
    res = compute_crop(101, 55, 703, 419, frame_w=1920, frame_h=1080)
    for val in (res.top, res.bottom, res.left, res.right, res.out_w, res.out_h):
        assert val >= 0
        assert val % 2 == 0
    assert res.x1 <= 101 and res.x2 >= 703
    assert res.y1 <= 55 and res.y2 >= 419
    assert res.out_w >= 2 and res.out_h >= 2
    assert res.snapped
    assert not res.clamped


def test_out_of_bounds_box_is_clamped_and_even() -> None:
    res = compute_crop(-55, -13, 2105, 1201, frame_w=1920, frame_h=1080)
    assert res.clamped
    assert (res.left, res.top, res.right, res.bottom) == (0, 0, 0, 0)
    assert (res.out_w, res.out_h) == (1920, 1080)


def test_inverted_box_is_normalized() -> None:
    res = compute_crop(900, 800, 100, 200, frame_w=1920, frame_h=1080)
    assert (res.left, res.top, res.right, res.bottom) == (100, 200, 1020, 280)
    assert (res.out_w, res.out_h) == (800, 600)


def test_zero_size_and_outside_box_keep_minimum_even_span() -> None:
    for box in [(500, 500, 500, 500), (2500, 2500, 2600, 2600), (-100, -100, -10, -10)]:
        res = compute_crop(*box, frame_w=1920, frame_h=1080)
        assert res.out_w >= 2
        assert res.out_h >= 2
        assert 0 <= res.x1 < res.x2 <= 1920
        assert 0 <= res.y1 < res.y2 <= 1080
        assert all(v % 2 == 0 for v in (res.top, res.bottom, res.left, res.right))


def test_invalid_frame_dimensions_raise() -> None:
    with pytest.raises(ValueError):
        compute_crop(0, 0, 1, 1, frame_w=1, frame_h=1080)
    with pytest.raises(ValueError):
        compute_crop(0, 0, 1, 1, frame_w=1920, frame_h=0)


def test_pixel_to_grid_stays_within_canvas() -> None:
    crop = compute_crop(1918, 1078, 1920, 1080, frame_w=1920, frame_h=1080)
    gx1, gy1, gx2, gy2 = pixel_to_grid(crop, 1920, 1080, grid_w=36, grid_h=11)
    assert 0 <= gx1 < gx2 <= 35
    assert 0 <= gy1 < gy2 <= 10
    assert gx2 - gx1 >= 2
    assert gy2 - gy1 >= 2


def test_render_frame_fits_60x18() -> None:
    out = render_frame((261, 155, 1143, 763), scene_name="Drone Focus", use_color=False)
    lines = out.splitlines()
    assert len(lines) <= 18
    assert all(len(line) == 60 for line in lines)


def test_cli_once_prints_colored_picture_within_60x18() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    assert "\x1b[" in proc.stdout
    plain_lines = _strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= 18
    assert all(len(line) <= 60 for line in plain_lines)
    joined = "\n".join(plain_lines)
    assert "CROP PLANNER" in joined
    assert "ALL EVEN" in joined
