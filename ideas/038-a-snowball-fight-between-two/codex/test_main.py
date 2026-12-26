import importlib.util
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("snowball", HERE / "main.py")
snowball = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snowball)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text):
    return ANSI.sub("", text)


def test_frames_fit_and_animate():
    frames = [snowball.picture(i) for i in range(12)]
    assert len(set(frames)) == 12
    for frame in frames:
        lines = plain(frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert "SNOW MUCH FUN!" in lines[16]
        assert frame.count("\x1b[") > 1


def test_canvas_clips_at_edges():
    canvas = snowball.Canvas()
    canvas.put(-2, 0, "abcd", "snow")
    canvas.put(59, 17, "xy", "snow")
    canvas.put(0, -1, "ignored")
    lines = plain(canvas.render()).splitlines()
    assert lines[0].startswith("cd")
    assert lines[17].endswith("x")


def test_once_exits_with_colored_picture():
    result = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "THE GREAT SNOWBALL FIGHT" in plain(result.stdout)
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr
