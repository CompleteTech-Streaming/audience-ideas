import importlib.util
import re
import subprocess
import sys
from pathlib import Path

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('post_office', PATH)
post = importlib.util.module_from_spec(spec)
spec.loader.exec_module(post)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_move():
    frames = [post.picture(n) for n in range(57)]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert 'THE LITTLE POST OFFICE' in lines[1]
        assert '╔' in lines[12] and '╝' in lines[13]
    assert frames[0] != frames[1]
    assert post.picture(0) == post.picture(342)


def test_clipping_never_wraps():
    canvas = post.Canvas()
    canvas.put(-2, 0, 'abcdef', clip=(1, 3))
    canvas.put(57, 1, 'xyz')
    canvas.put(0, -1, 'oops')
    lines = ANSI.sub('', canvas.render()).splitlines()
    assert lines[0] == ' de'
    assert lines[1][-1] == 'x'


def test_once_runs_and_is_coloured():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    lines = ANSI.sub('', result.stdout).splitlines()
    assert len(lines) <= 18 and all(len(line) <= 60 for line in lines)
    assert 'SOMEWHERE WONDERFUL' in result.stdout
