import io
import os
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
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(line):
    return ANSI.sub("", line)


@pytest.mark.parametrize("frame", [0, 1, 7, 59, 60, 12345])
def test_frame_fills_exactly_60_by_18(frame):
    lines = main.render(frame)
    assert len(lines) == 18
    assert all(len(visible(line)) == 60 for line in lines)
    assert all(line.endswith("\x1b[0m") for line in lines)


@pytest.mark.parametrize("width,rows", [(20, 5), (1, 1), (0, 0), (200, 90)])
def test_crops_to_the_terminal(width, rows):
    lines = main.render(3, width, rows)
    assert len(lines) == min(rows, 18)
    assert all(len(visible(line)) == min(width, 60) for line in lines)


def test_soldiers_stay_inside_their_slot_and_above_the_street():
    for step in range(4):
        xs, ys = zip(*main.soldier(step))
        assert min(xs) >= 0 and max(xs) < main.SPACING
        assert min(ys) >= 0 and max(ys) + 5 < main.HEIGHT


def test_legs_and_jaw_move():
    assert len({frozenset(main.soldier(s).items()) for s in range(4)}) == 4
    assert main.soldier(0)[(5, 12)] != main.soldier(1)[(5, 12)]


def test_row_marches_right_and_wraps():
    frame = 58  # the last soldier straddles the right edge
    canvas = main.scene(frame)
    gold = main.COLOURS["G"]
    for index in range(4):
        x = (index * main.SPACING + frame + 6) % main.WIDTH
        assert any(row[x] == gold for row in canvas)


def test_once_prints_one_colour_picture_quickly():
    run = subprocess.run([sys.executable, SCRIPT, "--once"],
                         capture_output=True, encoding="utf-8", timeout=2)
    assert run.returncode == 0 and run.stderr == ""
    lines = run.stdout.splitlines()
    assert len(lines) == 18 and "\x1b[38;5;" in run.stdout
    assert all(len(visible(line)) == 60 for line in lines)


def test_terminal_is_restored_after_interrupt(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


@pytest.mark.skipif(os.name != "posix", reason="needs POSIX signals")
def test_ctrl_c_ends_cleanly():
    process = subprocess.Popen([sys.executable, SCRIPT],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        process.stdout.read(100)
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=3)
    finally:
        process.kill()
    assert process.returncode == 0 and err == b""
    assert out.endswith(b"\x1b[?1049l")
