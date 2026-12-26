"""Tests for visual token calculator."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

import main

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_parse_image_size_valid() -> None:
    assert main.parse_image_size("1024x1280") == (1024, 1280)
    assert main.parse_image_size(" 800×600 ") == (800, 600)


@pytest.mark.parametrize("bad", ["", "1024", "1024x", "axb", "0x100", "-50x100", "10x20x30"])
def test_parse_image_size_invalid(bad: str) -> None:
    with pytest.raises(ValueError):
        main.parse_image_size(bad)


def test_estimate_tokens_exact_and_ceil() -> None:
    est = main.estimate_tokens(width=1024, height=1280, patch_size=16, words=450)
    assert est.grid_cols == 64
    assert est.grid_rows == 80
    assert est.image_tokens == 5120
    assert est.text_tokens == 600
    assert est.ratio == pytest.approx(5120 / 600)

    est_ceil = main.estimate_tokens(width=100, height=100, patch_size=16, words=300)
    assert est_ceil.grid_cols == 7
    assert est_ceil.grid_rows == 7
    assert est_ceil.image_tokens == 49
    assert est_ceil.text_tokens == 400


@pytest.mark.parametrize(
    ("width", "height", "patch_size", "words"),
    [
        (0, 100, 16, 450),
        (100, -1, 16, 450),
        (100, 100, 0, 450),
        (100, 100, -8, 450),
        (100, 100, 16, 0),
    ],
)
def test_estimate_tokens_invalid_inputs(
    width: int, height: int, patch_size: int, words: int
) -> None:
    with pytest.raises(ValueError):
        main.estimate_tokens(width=width, height=height, patch_size=patch_size, words=words)


@pytest.mark.parametrize(
    ("width", "height", "patch_size", "words"),
    [
        (1024, 1280, 16, 450),
        (4096, 4096, 8, 2000),
        (256, 256, 32, 100),
    ],
)
def test_render_frame_dimensions_and_labels(
    width: int, height: int, patch_size: int, words: int
) -> None:
    est = main.estimate_tokens(width=width, height=height, patch_size=patch_size, words=words)
    lines = main.render_frame(est, tick=3, label="Test")
    assert len(lines) <= main.MAX_ROWS
    assert len(lines) == main.MAX_ROWS

    plain_lines = [main.strip_ansi(line) for line in lines]
    assert all(len(line) <= main.MAX_COLS for line in plain_lines)
    joined = "\n".join(plain_lines)
    assert "ESTIMATE" in joined
    assert f"{patch_size}px" in joined
    assert f"{width}×{height}" in joined
    # Ensure ANSI color escapes are present
    assert any("\x1b[" in line for line in lines)


def test_cli_once_succeeds_within_bounds() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.MAX_ROWS
    assert all(len(main.strip_ansi(line)) <= main.MAX_COLS for line in lines)
    assert "\x1b[" in proc.stdout
    assert "ESTIMATE" in main.strip_ansi(proc.stdout)


def test_cli_once_custom_inputs() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--once",
            "--patch-size",
            "32",
            "--image-size",
            "512x640",
            "--words",
            "300",
        ],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    plain = main.strip_ansi(proc.stdout)
    assert "512×640" in plain
    assert "32px" in plain
    assert "320" in plain  # 16 * 20 image tokens
    assert "400" in plain  # 300 * 4 / 3 text tokens


def test_cli_invalid_inputs_return_error() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once", "--patch-size", "0"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode != 0
    assert "Error:" in proc.stderr
