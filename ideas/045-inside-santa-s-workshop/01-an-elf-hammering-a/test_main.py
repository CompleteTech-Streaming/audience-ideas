import importlib.util
import re
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('workshop', SCRIPT)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_show_distinct_hammer_poses():
    frames = [scene.frame(raised) for raised in (True, False)]
    assert frames[0] != frames[1]
    for picture in frames:
        lines = ANSI.sub('', picture).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert 'WORKSHOP' in lines[0]
        assert '•‿•' in picture
        assert '\033[' in picture


def test_once_exits_with_colored_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert 'TAP!' in result.stdout
    assert '\033[' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) <= 18
    assert result.stderr == ''
