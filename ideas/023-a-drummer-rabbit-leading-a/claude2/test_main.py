import importlib.util
import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = str(HERE / "main.py")
spec = importlib.util.spec_from_file_location("parade_main", SCRIPT)
parade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parade)

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


@pytest.mark.parametrize("t", [0, 1, 7, 8, 59, 240, 100_003])
def test_every_frame_fits_60_by_18(t):
    lines = parade.to_ansi(parade.render(t))
    assert len(lines) == 18
    assert all(len(ANSI.sub("", line)) == 60 for line in lines)


def test_sprite_colours_line_up_and_parade_does_not_collide():
    right_edge = 0
    for frames, left in parade.PARADE:
        widths = {len(picture) for rows in frames for picture, _ in rows}
        assert len(widths) == 1
        for rows in frames:
            for picture, colours in rows:
                assert len(colours) == len(picture)
                assert all(c == " " or c in parade.INK for c in colours)
        assert left >= right_edge
        right_edge = left + widths.pop()
    assert right_edge <= parade.WIDTH


def test_rabbit_leads_and_drums():
    assert parade.PARADE[-1][0] is parade.RABBIT
    assert parade.RABBIT[0] != parade.RABBIT[1]
    assert parade.render(0) != parade.render(2)


def test_drawing_off_the_canvas_is_ignored():
    canvas = parade.blank()
    for x, y in ((-1, 0), (0, -1), (60, 0), (0, 18)):
        parade.put(canvas, x, y, "X", 1)
    assert canvas == parade.blank()


def test_ctrl_c_in_the_loop_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(parade.time, "sleep", interrupt)
    out = io.StringIO()
    parade.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;5;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) == 18 and max(map(len, lines)) <= 60


def test_real_interrupt_ends_cleanly():
    proc = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        proc.stdout.read(20)  # the animation has started
        time.sleep(0.2)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=3)
    finally:
        proc.kill()
    assert proc.returncode == 0 and err == b""
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
