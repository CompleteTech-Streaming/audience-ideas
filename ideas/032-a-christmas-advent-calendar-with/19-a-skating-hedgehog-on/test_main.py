import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;]*m')


def plain(frame):
    return ANSI.sub('', frame)


def test_frames_fit_and_skater_moves():
    frames = [plain(main.render(i)) for i in range(32)]
    for frame in frames:
        lines = frame.splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert '(   o    .  >' in frame
    assert frames[0].splitlines()[9].index('(') != frames[16].splitlines()[9].index('(')
    assert frames[0].splitlines()[9].index('(') == plain(main.render(32)).splitlines()[9].index('(')


def test_once_is_colored_and_finishes():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'frozen pond' in plain(result.stdout)
    assert result.stderr == ''
    assert len(plain(result.stdout).splitlines()) <= 18
