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

SCRIPT = str(Path(__file__).parent / "main.py")
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def assert_fits(picture):
    lines = ANSI.sub("", picture).rstrip("\n").split("\n")
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)


def test_every_frame_of_two_runs_fits_the_screen():
    for frame in range(2 * main.CYCLE):
        assert_fits(main.render(frame))


def test_ski_rests_on_the_roof_while_sliding():
    for frame in range(main.SLIDE):
        x, ski_y, _, part = main.position(frame)
        assert part == "slide"
        assert ski_y == main.roof_y(x) - 1


def test_run_moves_right_without_teleporting():
    points = [main.position(f)[:2] for f in range(main.CYCLE)]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        assert 0 <= x1 - x0 <= 2
        assert abs(y1 - y0) <= 3


def test_squirrel_stays_on_screen():
    half = len(main.SQUIRREL[0]) // 2
    for frame in range(main.CYCLE):
        x, ski_y, tilt, _ = main.position(frame)
        assert 0 <= round(x) - half and round(x) + half < main.WIDTH
        assert ski_y - len(main.SQUIRREL) - round(half * abs(tilt)) >= 0


def test_sprite_rows_line_up_and_have_colours():
    assert len({len(row) for row in main.SQUIRREL}) == 1
    assert set("".join(main.SQUIRREL)) - {"."} <= set(main.COLOURS)


def test_once_prints_one_coloured_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;5;" in done.stdout
    assert_fits(done.stdout)


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", stop)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


def test_real_interrupt_ends_cleanly():
    child = subprocess.Popen([sys.executable, SCRIPT],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        child.stdout.read(100)
        child.send_signal(signal.SIGINT)
        _, errors = child.communicate(timeout=3)
    finally:
        child.kill()
    assert child.returncode == 0 and errors == b""
