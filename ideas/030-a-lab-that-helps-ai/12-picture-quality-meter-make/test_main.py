"""Tests for Picture Quality Meter."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
SCRIPT = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences."""
    return ANSI_RE.sub("", text)


def test_generators_shape_and_bounds() -> None:
    """All synthetic images are 16x16 with pixels in 0..255."""
    for gen in (
        main.make_gradient,
        main.make_rings,
        main.make_checker,
        main.make_noise,
    ):
        img = gen()
        assert len(img) == main.IMG_SIZE
        assert all(len(row) == main.IMG_SIZE for row in img)
        assert all(0 <= px <= 255 for row in img for px in row)


def test_mse_and_psnr() -> None:
    """MSE and PSNR handle identical and differing images accurately."""
    img = main.make_gradient()
    assert main.compute_mse(img, img) == 0.0
    assert main.compute_psnr(0.0) == 60.0

    # Uniform error of 1 per pixel -> MSE = 1.0 -> PSNR = 20*log10(255)
    shifted = [[max(0, px - 1) if px > 0 else 1 for px in row] for row in img]
    mse = main.compute_mse(img, shifted)
    assert mse == 1.0
    assert 48.0 < main.compute_psnr(mse) < 48.2


def test_rate_distortion_tradeoff() -> None:
    """Higher quality improves PSNR and increases compressed size."""
    curves = main.build_curves()
    assert set(curves.keys()) == {"Gradient", "Rings", "Checker", "Noise"}

    for name, pts in curves.items():
        assert len(pts) == len(main.QUALITY_LEVELS)
        low, high = pts[0], pts[-1]
        assert high.psnr_db >= low.psnr_db, f"{name} PSNR did not improve"
        assert high.size_bytes >= low.size_bytes, f"{name} size did not grow"
        assert low.size_bytes > 0


def test_render_frame_dimensions() -> None:
    """Every frame fits cleanly inside 60 columns by 18 rows."""
    curves = main.build_curves()
    for s_idx in range(len(main.SCENES)):
        for q_idx in range(len(main.QUALITY_LEVELS)):
            frame = main.render_frame(
                curves, scene_idx=s_idx, q_idx=q_idx, is_once=(q_idx == 3)
            )
            assert "\x1b[" in frame
            lines = frame.splitlines()
            assert len(lines) == main.HEIGHT
            for line_no, line in enumerate(lines, start=1):
                vis = strip_ansi(line)
                assert len(vis) == main.WIDTH, (
                    f"scene={s_idx} q={q_idx} line={line_no} len={len(vis)}: {vis!r}"
                )


def test_cli_once() -> None:
    """Running main.py --once prints one coloured 60x18 frame and exits 0."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    lines = proc.stdout.splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= main.WIDTH
