import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def text(grid):
    return ["".join(cell[0] for cell in row) for row in grid]


def test_frame_is_always_the_same_size():
    for i in range(0, 400, 7):
        grid = main.frame(i / 10)
        assert len(grid) == main.H
        assert all(len(row) == main.W for row in grid)
        assert all(len(cell[0]) == 1 for row in grid for cell in row)


def test_train_enters_leaves_and_comes_back():
    positions = [main.train_x(i / main.SPEED + 0.01) for i in range(main.CYCLE + 1)]
    assert positions[0] == -main.TRAIN_W
    assert max(positions) >= main.W
    assert positions[-1] == positions[0]


def test_once_moment_shows_the_whole_train():
    left = main.train_x(main.ONCE_T)
    assert 0 <= left and left + main.TRAIN_W <= main.W


def test_drawing_off_the_edge_is_ignored():
    grid = main.frame(0)
    before = text(grid)
    for x, y in ((-1, 0), (main.W, 0), (0, -1), (0, main.H)):
        main.put(grid, x, y, "X", 1)
    assert text(grid) == before


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;5;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)


def test_ctrl_c_restores_the_terminal():
    def interrupt(_):
        raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, sleep=interrupt)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_real_interrupt_ends_cleanly():
    proc = subprocess.Popen([sys.executable, str(HERE / "main.py")],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    proc.stdout.read(100)  # the animation has started
    time.sleep(0.2)
    proc.send_signal(signal.SIGINT)
    out, err = proc.communicate(timeout=5)
    assert proc.returncode == 0 and err == b""
    assert out.endswith(b"\x1b[?1049l")
