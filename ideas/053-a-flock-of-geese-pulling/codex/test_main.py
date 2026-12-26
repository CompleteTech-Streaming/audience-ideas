import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('goose_main', PATH)
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_flap():
    frames = [main.frame(tick) for tick in (0, 1)]
    assert frames[0] != frames[1]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert sum(line.count('>(o)___') for line in lines) == 3
        assert any('\\____/' in line for line in lines)
        assert '\x1b[' in frame


def test_once_exits_with_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert result.stdout.rstrip('\n') == main.frame()
    assert not result.stderr
