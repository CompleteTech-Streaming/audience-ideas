import io
import re
import signal
import subprocess
import sys
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_every_frame_fits_the_terminal():
    for frame in range(200):
        lines = ANSI.sub("", main.render(frame)).split("\n")
        assert len(lines) == 18
        assert all(len(line) == 60 for line in lines)


def test_sprite_rows_are_even_and_use_known_colours():
    for sprite in (*main.COOKIES, main.GINGER_OUT):
        assert {len(row) for row in sprite} == {11}
        assert set("".join(sprite)) <= set(main.INK) | {"."}


def test_cookies_stay_on_the_glass_and_apart():
    left, right, top, bottom = main.GLASS
    for frame in range(200):
        spans = []
        for index in range(len(main.COOKIES)):
            sprite, x, y, lean = main.pose(index, frame)
            assert y >= top * 2 and y + len(sprite) <= 28  # never below shelf
            spans.append((x + min(lean, 0), x + 11 + max(lean, 0)))
        assert spans[0][0] >= left and spans[-1][1] <= right
        assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))


def test_every_cookie_dances():
    for index in range(len(main.COOKIES)):
        poses = {main.pose(index, frame) for frame in range(32)}
        assert len(poses) > 4


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and not done.stderr
    assert "\x1b[38;5;" in done.stdout and "BAKERY" in done.stdout
    assert len(done.stdout.rstrip("\n").split("\n")) == 18


def test_ctrl_c_ends_cleanly_and_restores_the_terminal():
    child = subprocess.Popen([sys.executable, SCRIPT], text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        child.stdout.read(100)  # it is now animating
        child.send_signal(signal.SIGINT)
        out, err = child.communicate(timeout=5)
    finally:
        child.kill()
    assert child.returncode == 0 and not err
    assert out.endswith("\x1b[?25h\x1b[?1049l")


def test_animation_hides_the_cursor_and_never_scrolls(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", stop)
    out = io.StringIO()
    main.animate(out)
    text = out.getvalue()
    assert "\x1b[?25l" in text and text.count("\n") == 17
