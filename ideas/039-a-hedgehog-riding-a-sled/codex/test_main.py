import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('sled', PATH)
sled = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sled)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_all_frames_fit_and_loop():
    for frame in range(12):
        plain = ANSI.sub('', sled.picture(frame))
        lines = plain.splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'SWISH!' in plain
        assert '(  o  . )' in plain
    assert sled.picture(0) == sled.picture(12)
    assert sled.picture(0) != sled.picture(1)


def test_once_prints_one_colored_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert result.stderr == ''
