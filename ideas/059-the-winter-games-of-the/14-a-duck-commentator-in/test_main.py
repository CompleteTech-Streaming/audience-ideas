import importlib.util
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("duck_scene", HERE / "main.py")
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def test_frames_fit_and_change():
    frames = [scene.frame(tick) for tick in range(12)]
    assert len(set(frames)) > 2
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "DUCK COMMENTARY" in frame
        assert "\x1b[" in frame


def test_once_prints_picture_and_exits():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert result.stdout == scene.frame() + "\n"
    assert result.stderr == ""
