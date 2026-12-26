import importlib.util
import re
import subprocess
import sys
from pathlib import Path

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('skating', PATH)
skating = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skating)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_animate():
    frames = [skating.frame(tick) for tick in range(24)]
    assert len(set(frames)) > 2
    for picture in frames:
        lines = ANSI.sub('', picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'Little steps, big dreams!' in lines[-1]


def test_once_is_coloured_and_exits():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert not result.stderr
