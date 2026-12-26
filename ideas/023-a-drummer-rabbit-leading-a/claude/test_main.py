import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(main.__file__))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def text_of(canvas):
    return ["".join(char for char, _ in row) for row in canvas]


def test_sprite_masks_line_up_and_use_known_colours():
    for name, _, rows, step_one, step_two, foot in main.PARADE:
        assert len({len(art) for art, _ in rows}) == 1, name
        for art, mask in rows:
            assert len(art) == len(mask), name
            assert set(mask) <= set(main.INK) | {" "}, name
        assert step_one != step_two and foot in main.INK, name


def test_marchers_keep_apart_and_on_screen():
    end = 0
    for name, x, rows, step_one, step_two, _ in main.PARADE:
        assert x >= end, name
        end = x + max(len(rows[0][0].rstrip()), len(step_one), len(step_two))
    assert end <= main.WIDTH


def test_every_frame_fits_and_uses_single_width_cells():
    for tick in range(600):
        canvas = main.frame(tick)
        assert len(canvas) == main.HEIGHT
        for row in canvas:
            assert len(row) == main.WIDTH
            assert all(len(char) == 1 and color in main.INK for char, color in row)


def test_rabbit_leads_and_the_parade_moves():
    columns = {entry[0]: entry[1] for entry in main.PARADE}
    assert max(columns, key=columns.get) == "rabbit"
    assert text_of(main.frame(0)) != text_of(main.frame(3))


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and not done.stderr
    assert "\x1b[38;5;" in done.stdout
    lines = ANSI.sub("", done.stdout).rstrip("\n").split("\n")
    assert len(lines) == main.HEIGHT
    assert max(map(len, lines)) <= main.WIDTH


def test_interrupt_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


def test_real_ctrl_c_exits_cleanly():
    child = subprocess.Popen([sys.executable, SCRIPT],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        child.stdout.read(200)
        time.sleep(0.2)
        child.send_signal(signal.SIGINT)
        out, err = child.communicate(timeout=5)
    finally:
        child.kill()
    assert child.returncode == 0 and not err
    assert b"\x1b[?25h" in out


def test_drum_does_not_cover_the_rabbit():
    _, x, rows, step_one, step_two, _ = main.PARADE[-1]
    widest = max(len(row.rstrip()) for row in [step_one, step_two] + [art for art, _ in rows])
    assert x + widest <= 51  # the drum's left edge
