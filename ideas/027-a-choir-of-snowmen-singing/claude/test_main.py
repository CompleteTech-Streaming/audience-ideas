import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def text(grid):
    return ["".join(cell[0] for cell in row) for row in grid]


def test_picture_always_fits():
    for step in range(600):
        grid = main.render(step * 0.17)
        assert len(grid) == 18
        assert all(len(row) == 60 for row in grid)
        assert all(len(cell[0]) == 1 for row in grid for cell in row)


def test_song_visits_every_line_and_loops():
    total = sum(len(line.split()) + 1 for line in main.SONG)
    seen = {main.beat_at(i * main.BEAT + 0.01)[0] for i in range(total)}
    assert seen == set(range(len(main.SONG)))
    assert main.beat_at(total * main.BEAT + 0.01) == (0, 0)


def test_whole_lyric_is_shown():
    start = 0
    for line in main.SONG:
        shown = text(main.render(start * main.BEAT + 0.01))[-1]
        assert line.replace("- ", "") in shown
        start += len(line.split()) + 1


def test_mouths_move_and_rest_on_the_breath():
    assert len({main.mouth_at(i * 0.31, 0) for i in range(8)}) > 1
    breath = len(main.SONG[0].split()) * main.BEAT + 0.01
    assert main.mouth_at(breath, 0) == "‿"


def test_once_prints_a_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"], timeout=2,
                          capture_output=True, text=True, check=True)
    lines = done.stdout.rstrip("\n").split("\n")
    assert "\x1b[38;5;" in done.stdout
    assert len(lines) == 18
    assert all(len(ANSI.sub("", line)) == 60 for line in lines)


def test_ctrl_c_restores_the_terminal():
    child = subprocess.Popen([sys.executable, SCRIPT], text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    child.stdout.read(20)  # wait until it is drawing
    time.sleep(0.3)
    child.send_signal(signal.SIGINT)
    out, err = child.communicate(timeout=3)
    assert child.returncode == 0 and err == ""
    assert out.endswith("\x1b[?25h\x1b[?1049l")


def test_animation_never_scrolls(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, "sleep", stop)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().count("\n") == 17
