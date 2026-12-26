import io
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
TIMES = [i * main.CYCLE_SECONDS / 200 for i in range(200)]


def test_ornaments_stay_on_screen():
    for t in TIMES:
        for i in range(main.BALLS):
            x, y, _ = main.ornament_position(i, t)
            assert 1 <= x <= main.WIDTH - 2
            assert 1 <= y < main.HEIGHT - 1


def test_each_hand_holds_at_most_one():
    for t in TIMES:
        held = [main.ornament_position(i, t + 0.001)[2] for i in range(main.BALLS)]
        for side in ("left", "right"):
            assert held.count(side) <= 1


def test_ornaments_move_without_jumping():
    step = main.CYCLE_SECONDS / 200
    for t in TIMES:
        for i in range(main.BALLS):
            x1, y1, _ = main.ornament_position(i, t)
            x2, y2, _ = main.ornament_position(i, t + step)
            assert abs(x2 - x1) <= 2 and abs(y2 - y1) <= 2


def test_frame_fits_the_terminal():
    for t in TIMES:
        lines = ANSI.sub("", main.render(main.frame(t))).split("\n")
        assert len(lines) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in lines)


def test_once_prints_one_colour_picture():
    script = Path(__file__).with_name("main.py")
    done = subprocess.run([sys.executable, str(script), "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;5;" in done.stdout
    assert len(done.stdout.rstrip("\n").split("\n")) == main.HEIGHT


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")
