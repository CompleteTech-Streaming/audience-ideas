import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('train_scene', PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_move():
    first = scene.frame(0)
    for tick in (0, 1, 20, 60, 1000):
        lines = plain(scene.frame(tick)).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'O--O--O' in lines[11]
        assert '=' * 50 in lines[12]
    assert first != scene.frame(20)


def test_canvas_clips_and_opaque_spaces():
    canvas = scene.Canvas()
    canvas.put(-2, 0, 'abcd', 'train')
    canvas.put(0, 0, ' ', 'sky', opaque=True)
    canvas.put(59, 17, 'xyz', 'snow')
    canvas.put(0, -1, 'ignored', 'snow')
    assert canvas.cells[0][:2] == [(' ', 'sky'), ('d', 'train')]
    assert canvas.cells[17][-1] == ('x', 'snow')


def test_once_command():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr
