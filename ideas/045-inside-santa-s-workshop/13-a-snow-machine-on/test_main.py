import importlib.util
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("snow_machine", HERE / "main.py")
snow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snow)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [snow.render_frame(n) for n in range(30)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "WORKSHOP" in frame and "SNOW" in frame
        assert "\x1b[" in frame


def test_once_finishes_with_one_coloured_picture():
    result = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == snow.render_frame() + "\n"
    assert result.stderr == ""


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(snow.time, "sleep", interrupt)
    snow.main([])
    output = capsys.readouterr().out
    assert "\x1b[?25l" in output
    assert output.endswith("\x1b[0m\x1b[?25h\n")
