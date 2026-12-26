import importlib.util
import pathlib
import re
import subprocess
import sys

PATH = pathlib.Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('winter_flight', PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_animate():
    frames = [scene.picture(i) for i in (0, 1, 9, 30, 100)]
    for frame in frames:
        lines = plain(frame).splitlines()
        assert len(lines) == 22
        assert max(map(len, lines)) <= 60
        assert 'SWEET DREAMS' in lines[-1]
    assert len(set(frames)) >= 4


def test_canvas_clips_at_edges():
    canvas = scene.Canvas()
    canvas.put(-2, 0, 'abcd')
    canvas.put(59, 21, 'xyz')
    canvas.put(0, 22, 'outside')
    lines = plain(canvas.render()).splitlines()
    assert lines[0].startswith('cd')
    assert lines[-1][-1] == 'x'


def test_once_is_colored_and_finishes():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 22
    assert result.stderr == ''
