import re
import signal
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

SCRIPT = str(Path(__file__).with_name("main.py"))
ESCAPE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_frames_stay_the_right_size_over_time():
    for t in (0, 0.15, 7.3, 500, 100000.5):
        grid = main.frame(t)
        assert len(grid) == main.H
        assert all(len(row) == main.W for row in grid)
        for row in grid:
            for ch, fg, bg in row:
                assert len(ch) == 1 and ch.isprintable()
                assert unicodedata.east_asian_width(ch) not in "WF"
                assert 0 <= fg <= 255 and 0 <= bg <= 255


def test_drawing_off_screen_is_ignored():
    grid = main.frame(0)
    before = [row[:] for row in grid]
    for x, y in ((-1, 0), (0, -1), (main.W, 0), (0, main.H)):
        main.put(grid, x, y, "X", 1)
    assert grid == before


def test_boats_fit_and_carry_lights():
    for mast, top, deck, half, _ in main.BOATS:
        assert 0 <= mast - half - 1 and mast + half + 1 < main.W
        assert 0 < top < deck and deck + 2 < main.H
    bulbs = [c for row in main.frame(0) for c in row if c[0] in "●+"]
    assert len(bulbs) > 40
    assert {c[1] for c in bulbs} >= set(main.LIGHTS)


def test_lights_and_snow_move():
    assert main.frame(0) != main.frame(1)
    assert main.light(0, 0)[1] != main.light(0, 0.5)[1]


def test_once_prints_one_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and not done.stderr
    assert "\x1b[38;5;" in done.stdout
    lines = ESCAPE.sub("", done.stdout).splitlines()
    assert len(lines) == main.H
    assert all(len(line) == main.W for line in lines)


def test_ctrl_c_ends_cleanly_and_restores_the_terminal():
    proc = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        first = proc.stdout.read(20)  # wait until it is drawing
        time.sleep(0.2)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=3)
    finally:
        proc.kill()
    assert first.startswith(b"\x1b[?1049h")
    assert proc.returncode == 0 and not err
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
