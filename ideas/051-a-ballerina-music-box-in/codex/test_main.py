import importlib.util
import re
import subprocess
import sys
from pathlib import Path

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('music_box', PATH)
box = importlib.util.module_from_spec(spec)
spec.loader.exec_module(box)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def test_frames_fit_and_change():
    frames = [box.picture(i) for i in range(12)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'MUSIC' in frame
        assert '\x1b[' in frame


def test_once_exits_with_one_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert result.stderr == ''
    assert result.stdout.rstrip('\n') == box.picture(0)
    assert '\x1b[?25' not in result.stdout
