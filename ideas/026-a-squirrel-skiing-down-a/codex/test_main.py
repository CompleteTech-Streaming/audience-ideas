import importlib.util
import re
import subprocess
import sys
from pathlib import Path

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('rooftop', PATH)
rooftop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rooftop)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_move():
    frames = [plain(rooftop.frame(step)) for step in range(31)]
    for frame in frames:
        lines = frame.splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '( •ᴥ•)' in frame
        assert '╱══════╲' in frame
    assert frames[0] != frames[15]
    assert rooftop.frame(0) == rooftop.frame(31)


def test_once_runs_in_color():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr
