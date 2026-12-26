import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("post_office", PATH)
post_office = importlib.util.module_from_spec(spec)
spec.loader.exec_module(post_office)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(picture):
    return ANSI.sub("", picture)


def test_frames_fit_and_keep_walls():
    for frame in range(66):
        lines = plain(post_office.picture(frame)).splitlines()
        assert len(lines) == 18
        assert all(len(line) == 58 for line in lines)
        assert all(line[0] == "│" and line[-1] == "│" for line in [lines[1], *lines[3:17]])


def test_parcels_move_and_wrap():
    assert plain(post_office.picture(0)) != plain(post_office.picture(1))
    assert post_office.picture(0) == post_office.picture(66)


def test_canvas_clips_negative_and_outside_coordinates():
    canvas = post_office.Canvas()
    canvas.text(-2, 0, "ABCDE", clip=(1, 3))
    canvas.text(0, -1, "BAD")
    canvas.text(100, 0, "BAD")
    assert plain(canvas.render()).splitlines()[0][:4] == " DE "


def test_once_exits_with_colour_and_complete_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "THE LITTLE POST OFFICE" in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr
