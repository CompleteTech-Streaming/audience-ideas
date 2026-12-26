import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("snow_choir_claude3", HERE / "main.py")
choir = importlib.util.module_from_spec(spec)
spec.loader.exec_module(choir)
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
TIMES = [n * 0.37 for n in range(200)]


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                          capture_output=True, text=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0 and not done.stderr
    assert "\x1b[38;2;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)


def test_every_frame_fits_the_screen():
    for t in TIMES:
        grid = choir.frame(t)
        assert len(grid) == 18
        assert all(len(row) == 60 for row in grid)
        assert all(len(char) == 1 for row in grid for char, _, _ in row)


def test_snow_and_notes_stay_above_the_words():
    for t in TIMES:
        for x, y in choir.flakes(t):
            assert 0 <= x < 60 and 0 <= y < 16
        for x, y, _, _ in choir.notes(t):
            assert 0 <= x < 60 and 0 <= y < 16


def test_every_line_fits_and_reads_as_words():
    for line in choir.SONG:
        assert "".join(choir.syllables(line)) == line.replace("-", "")
        assert len(line.replace("-", "")) <= 56


def test_song_has_breaths_and_loops():
    beats = sum(len(choir.syllables(line)) + 2 for line in choir.SONG)
    states = [choir.lyric_at(n * choir.BEAT) for n in range(beats)]
    assert any(now is None for _, now in states)
    assert choir.lyric_at(beats * choir.BEAT) == states[0]


def test_mouths_close_for_breaths_only():
    for t in TIMES:
        resting = choir.lyric_at(t)[1] is None
        for singer in range(len(choir.CHOIR)):
            assert (choir.mouth_open(singer, t) == 0) == resting


def test_pixels_outside_the_canvas_are_ignored():
    pixels = choir.background(0)
    before = [row[:] for row in pixels]
    for x, y in ((-1, 0), (0, -1), (60, 0), (0, 34)):
        choir.put(pixels, x, y, choir.COAL)
    assert pixels == before


@pytest.mark.skipif(sys.platform == "win32", reason="needs POSIX signals")
def test_ctrl_c_ends_cleanly():
    child = subprocess.Popen([sys.executable, str(HERE / "main.py")],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        first = child.stdout.read(200)  # the animation is running
        child.send_signal(signal.SIGINT)
        rest, errors = child.communicate(timeout=3)
    finally:
        child.kill()
    assert child.returncode == 0 and not errors
    assert (first + rest).endswith(b"\x1b[?25h\x1b[?1049l")


def test_terminal_is_restored_if_drawing_is_interrupted(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(time, "sleep", interrupt)
    out = io.StringIO()
    choir.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")
