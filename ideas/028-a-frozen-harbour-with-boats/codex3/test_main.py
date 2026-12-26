import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(main.__file__)


def test_frames_fit_and_animate():
    frames = [main.frame(tick) for tick in range(4)]
    assert len(set(frames)) == 4
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) == 60 for line in lines)
        assert 'F R O S T   H A R B O U R' in lines[0]


def test_once_prints_color_and_exits():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert result.stderr == ''
