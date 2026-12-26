import importlib.util
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("moose_scene", HERE / "main.py")
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_change():
    frames = [scene.frame(i) for i in range(6)]
    assert len(set(frames)) >= 3
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "THE TORCH IS ON ITS WAY!" in frame
        assert "\x1b[" in frame


def test_once_finishes_with_one_colour_picture():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert result.stdout == scene.frame() + "\n"
    assert result.stderr == ""


def test_interrupt_restores_cursor(capsys):
    with patch.object(scene.time, "sleep", side_effect=KeyboardInterrupt):
        scene.main([])
    output = capsys.readouterr().out
    assert "\033[?25l" in output
    assert output.endswith(scene.RESET + "\033[?25h\n")
