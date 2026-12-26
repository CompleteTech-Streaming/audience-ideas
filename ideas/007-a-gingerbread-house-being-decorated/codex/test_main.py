import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_all_stages_fit_and_decorations_accumulate():
    frames = [plain(main.picture(stage)) for stage in range(6)]
    for frame in frames:
        lines = frame.splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
    assert '[+]' not in frames[1] and '[+]' in frames[2]
    assert 'Made with holiday cheer!' not in frames[4]
    assert 'Made with holiday cheer!' in frames[5]
    assert frames[5].splitlines()[6].rstrip().endswith('\\')


def test_once_is_finished_colored_and_quick():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert 'Made with holiday cheer!' in plain(result.stdout)
    assert len(plain(result.stdout).splitlines()) == 18
    assert result.stderr == ''
