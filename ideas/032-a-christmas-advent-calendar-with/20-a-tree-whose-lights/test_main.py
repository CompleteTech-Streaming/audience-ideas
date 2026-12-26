import importlib.util
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("tree_scene", HERE / "main.py")
tree = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tree)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_lights_move():
    frames = [tree.picture(n) for n in range(6)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert sum(line.count("●") for line in lines) == 15
        assert "\x1b[" in frame


def test_once_prints_one_finished_picture():
    result = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == tree.picture() + "\n"
    assert "\033[H" not in result.stdout
    assert result.stderr == ""
