"""Tests for Door 13: A sled race between a fox and a hare."""

import subprocess
import sys
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent


def test_render_once_dimensions_and_ansi():
    """render_once returns 18 lines, each at most 60 visible chars, with ANSI color."""
    output = main.render_once()
    assert "\033[" in output, "Expected ANSI colour codes in --once output"

    lines = output.splitlines()
    assert len(lines) <= main.HEIGHT
    assert len(lines) == main.HEIGHT

    for idx, line in enumerate(lines):
        plain = main.strip_ansi(line)
        assert len(plain) <= main.WIDTH, f"Line {idx} exceeds {main.WIDTH} chars: {len(plain)}"
        assert len(plain) == main.WIDTH, f"Line {idx} should be {main.WIDTH} chars: {len(plain)}"


def test_cli_once_subprocess():
    """Running main.py --once via CLI exits 0 quickly and prints 60x18 output."""
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout
    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(main.strip_ansi(line)) <= 60


def test_build_frame_clamping_and_bounds():
    """Drawing at edge or out-of-bounds positions never exceeds 60x18."""
    for fx, hx in [(-5, 0), (0, 50), (55, 65)]:
        frame = main.build_frame(
            fox_x=fx,
            hare_x=hx,
            tick=3,
            flakes=[(0, 0, "*"), (17, 59, "."), (25, 70, "*")],
            winner="Hare" if hx >= 50 else None,
            race_num=2,
        )
        lines = frame.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(main.strip_ansi(line)) == main.WIDTH


def test_put_text_clips_safely():
    """put_text ignores out-of-bounds rows and columns without raising."""
    canvas = main.make_canvas()
    main.put_text(canvas, -1, 0, "hello")
    main.put_text(canvas, main.HEIGHT, 0, "hello")
    main.put_text(canvas, 0, -2, "abcd")
    main.put_text(canvas, 0, main.WIDTH - 2, "wxyz")
    assert canvas[0][0][0] == "c"
    assert canvas[0][1][0] == "d"
    assert canvas[0][main.WIDTH - 2][0] == "w"
    assert canvas[0][main.WIDTH - 1][0] == "x"


def test_parse_args():
    """parse_args handles default and --once flags."""
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True
