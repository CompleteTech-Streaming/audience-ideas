import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


@pytest.mark.parametrize("t", [0, 0.33, main.ONCE_TIME, 17.5, 3600.0, 1e7])
def test_picture_is_always_60_by_18(t):
    lines = ANSI.sub("", main.to_ansi(main.render(t))).split("\n")
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)


def test_drawing_off_the_picture_is_ignored():
    grid = main.render(0)
    before = [row[:] for row in grid]
    for x, y in [(-1, 0), (60, 0), (0, -1), (0, 18)]:
        main.put(grid, x, y, "X", 1)
    assert grid == before


def test_song_visits_every_syllable_and_loops():
    beat, seen = 0.0, []
    for i, line in enumerate(main.SONG):
        for j, (_, beats) in enumerate(line):
            seen.append(main.song_position((beat + 0.01) * main.BEAT)[:2])
            assert seen[-1] == (i, j)
            beat += beats
    assert beat == main.SONG_BEATS
    assert main.song_position((beat + 0.01) * main.BEAT)[:2] == (0, 0)


def test_mouths_open_for_notes_and_close_between():
    def mouths(t):
        grid = main.render(t)
        row = grid[8 + main.MOUTH_ROW]
        return [next(c for c, _, _ in row[x + 3:x + 6] if c in "Oo-") for x in main.LEFTS]

    assert set(mouths(0.1 * main.BEAT)) <= {"O", "o"}
    assert set(mouths(0.95 * main.BEAT)) == {"-"}


def test_once_prints_one_colour_picture_quickly():
    script = Path(__file__).with_name("main.py")
    done = subprocess.run([sys.executable, str(script), "--once"],
                          capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[38;5;" in done.stdout
    assert len(done.stdout.rstrip("\n").split("\n")) == 18
    assert "jingle" in ANSI.sub("", done.stdout)


def test_ctrl_c_restores_the_terminal():
    def stop(_):
        raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, sleep=stop)
    assert out.getvalue().endswith("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
