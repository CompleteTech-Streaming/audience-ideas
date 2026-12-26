import re
import subprocess
import sys
import time
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(line):
    return ANSI.sub("", line)


def test_bear_rows_are_all_the_same_width():
    assert len({len(line) for line in main.BEAR}) == 1


def test_frame_is_60_by_18():
    for t in (0.0, 3.3, 9.9):
        rows = main.frame(t)
        assert len(rows) == main.HEIGHT
        for row in rows:
            assert len(visible(row)) == main.WIDTH


def test_progress_stays_between_zero_and_one():
    for i in range(500):
        assert 0.0 <= main.progress(i * 0.1) <= 1.0
    assert main.progress(0.0) == 0.0
    assert main.progress(main.PAINT_SECONDS) == 1.0


def test_sky_is_not_painted_before_the_brush_reaches_it():
    row0 = visible(main.frame(0.0)[0])
    for x in range(5, main.WIDTH):
        assert row0[x] not in main.AURORA_CHARS


def test_brush_is_lifted_once_painting_is_done():
    assert main.brush_visible(1.0)
    assert not main.brush_visible(main.PAINT_SECONDS + 0.5)


def test_colours_are_in_the_256_colour_palette():
    for row in main.frame(2.0):
        for code in re.findall(r"38;5;(\d+)", row):
            assert 0 <= int(code) <= 255


def test_bear_eyes_are_drawn():
    rows = [visible(r) for r in main.frame(main.PAINT_SECONDS + 1.0)]
    eye_row = rows[main.BEAR_Y + 2]
    assert eye_row[main.BEAR_X + 3] == "o"
    assert eye_row[main.BEAR_X + 7] == "o"


def test_once_prints_one_finished_picture(capsys):
    assert main.main(["--once"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(visible(line)) <= main.WIDTH for line in lines)
    assert any("\x1b[38;5;" in line for line in lines)


def test_once_as_a_script_ends_quickly():
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert time.monotonic() - start < 2.0
    assert result.returncode == 0
    assert len(result.stdout.splitlines()) == main.HEIGHT


def test_ctrl_c_ends_the_animation_cleanly(capsys, monkeypatch):
    calls = {"n": 0}

    def fake_sleep(_seconds):
        calls["n"] += 1
        if calls["n"] == 3:
            raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", fake_sleep)
    assert main.main([]) == 0
    assert calls["n"] == 3
    assert "\x1b[?25h" in capsys.readouterr().out  # cursor is shown again
