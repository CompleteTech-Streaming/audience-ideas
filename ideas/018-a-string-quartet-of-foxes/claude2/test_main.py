import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def plain(frame):
    return ["".join(cell[0] for cell in row) for row in main.render(frame)]


def test_every_frame_fits_the_screen():
    for frame in range(0, 700, 7):
        rows = main.render(frame)
        assert len(rows) == 18
        assert all(len(row) == 60 for row in rows)
        assert all(len(cell[0]) == 1 for row in rows for cell in row)


def test_four_players_are_on_stage():
    bottom = plain(0)[16]
    assert bottom.split().count("violin") == 2
    assert "viola" in bottom and "cello" in bottom


def test_picture_moves():
    assert plain(0) != plain(4)


def test_drawing_off_screen_is_ignored():
    grid = main.blank()
    for x, y in ((-1, 0), (60, 0), (0, -1), (0, 18)):
        main.put(grid, x, y, "x", 1)
    assert grid == main.blank()


def test_snow_never_covers_the_foxes():
    for frame in range(60):
        grid = main.blank()
        main.put(grid, 10, 5, "X", 1)
        main.snow(grid, frame)
        assert grid[5][10][0] == "X"


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;5;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) == 18
    assert max(map(len, lines)) <= 60


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", stop)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


@pytest.mark.skipif(sys.platform == "win32", reason="needs POSIX signals")
def test_real_interrupt_exits_cleanly():
    child = subprocess.Popen([sys.executable, SCRIPT],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    child.stdout.read(100)
    time.sleep(0.3)
    child.send_signal(signal.SIGINT)
    out, err = child.communicate(timeout=5)
    assert child.returncode == 0
    assert b"Traceback" not in err
    assert out.endswith(b"\x1b[?1049l")
