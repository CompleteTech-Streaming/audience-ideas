import importlib.util
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('train_scene', HERE / 'main.py')
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_move():
    frames = [scene.draw(i) for i in range(100)]
    for frame in frames:
        lines = plain(frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'CHRISTMAS EXPRESS' in lines[0]
        assert '<●>' in frame
    assert frames[0] != frames[10]


def test_once_prints_one_colored_picture():
    result = subprocess.run([sys.executable, str(HERE / 'main.py'), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert plain(result.stdout) == plain(scene.draw()) + '\n'
    assert not result.stderr
