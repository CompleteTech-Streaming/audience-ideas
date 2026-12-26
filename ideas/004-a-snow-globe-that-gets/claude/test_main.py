import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def run(globe, seconds):
    for _ in range(int(seconds / 0.05)):
        globe.step(0.05)


def resting(globe):
    return sum(f["rest"] for f in globe.flakes)


def test_shake_lifts_the_snow_and_it_settles_again():
    globe = main.Globe()
    globe.shake()
    assert resting(globe) == 0 and not any(globe.pile)
    run(globe, 1)
    assert resting(globe) == 0
    run(globe, 25)
    assert resting(globe) > main.FLAKES * 0.95
    assert any(globe.pile)
    globe.shake()
    assert resting(globe) == 0 and not any(globe.pile)


@pytest.mark.parametrize("dt", [0.01, 0.05, 0.1])
def test_flakes_stay_in_the_globe(dt):
    globe = main.Globe()
    globe.shake()
    for _ in range(int(8 / dt)):
        globe.step(dt)
        assert len(globe.flakes) == main.FLAKES
        assert all(main.inside(f["x"], f["y"], 0.4) for f in globe.flakes)
    assert max(globe.pile) <= main.PILE_MAX


def test_jiggle_stops_after_shaking():
    globe = main.Globe()
    globe.shake()
    offsets = set()
    for _ in range(20):
        globe.step(0.05)
        offsets.add(globe.offset())
    assert min(offsets) < 0 < max(offsets)
    run(globe, 2)
    assert globe.offset() == 0


def test_every_frame_fits_the_terminal():
    globe = main.Globe()
    globe.shake()
    for _ in range(60):
        globe.step(0.1)
        lines = main.render(globe)
        assert len(lines) == main.ROWS
        assert all(len(ANSI.sub("", line)) == main.COLS for line in lines)


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.sys, "stdin", io.StringIO())
    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run(
        [sys.executable, str(Path(__file__).parent / "main.py"), "--once"],
        capture_output=True, encoding="utf-8", timeout=2, check=True)
    lines = done.stdout.rstrip("\n").split("\n")
    assert len(lines) == main.ROWS
    assert "\x1b[0;38;2;" in done.stdout
    assert all(len(ANSI.sub("", line)) <= main.COLS for line in lines)
