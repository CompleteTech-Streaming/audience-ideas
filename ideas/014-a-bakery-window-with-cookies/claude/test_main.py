import io
import os
import re
import signal
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

SCRIPT = str(Path(__file__).parent / "main.py")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


@pytest.mark.parametrize("tick", range(48))
def test_every_frame_fits(tick):
    lines = main.render(tick).plain()
    assert len(lines) == main.HEIGHT <= 18
    assert all(len(line) == main.WIDTH <= 60 for line in lines)
    assert not any(unicodedata.east_asian_width(ch) in "WF" for line in lines for ch in line)


def test_sprites_are_all_the_same_size():
    for _, _, moves in main.COOKIES:
        assert len(moves) == 4
        for sprite in moves:
            assert [len(line) for line in sprite] == [9] * 5


def test_dancers_do_not_break_the_window_or_each_other():
    assert all(b - a >= 9 for a, b in zip(main.SPOTS, main.SPOTS[1:]))
    for tick in range(48):
        lines = main.render(tick).plain()
        assert all(lines[y][3] == lines[y][56] == "┃" for y in range(5, 14))
        for name, _, _ in main.COOKIES:
            assert name in lines[12]


def test_cookies_dance():
    pictures = {"\n".join(main.render(t).plain()[6:12]) for t in range(8)}
    assert len(pictures) >= 4
    assert {main.pose(0, t)[1] for t in range(8)} == {0, 1}


def test_small_terminal_is_cropped():
    lines = main.render(0).ansi(40, 10).split("\n")
    assert len(lines) == 10
    assert all(len(ANSI.sub("", line)) == 40 for line in lines)


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", stop)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_real_ctrl_c_exits_quietly():
    process = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        os.read(process.stdout.fileno(), 100)  # wait until it is drawing
        process.send_signal(signal.SIGINT)
        _, errors = process.communicate(timeout=5)
    finally:
        process.kill()
    assert process.returncode == 0 and errors == b""


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"], capture_output=True, text=True,
                          encoding="utf-8", timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;2;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) <= 18 and max(map(len, lines)) <= 60
    assert "COOKIE BAKERY" in "".join(lines)
