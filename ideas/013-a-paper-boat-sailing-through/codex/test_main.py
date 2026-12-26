import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('boat', HERE / 'main.py')
boat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boat)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_move():
    frames = [boat.frame(tick) for tick in range(25)]
    assert len(set(frames)) > 1
    for picture in frames:
        lines = ANSI.sub('', picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '╲__________╱' in picture
        assert '\x1b[38;5;' in picture


def test_once_finishes_with_coloured_picture():
    result = subprocess.run([sys.executable, str(HERE / 'main.py'), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert '\x1b[38;5;' in result.stdout
    assert not result.stderr


def test_interrupt_restores_cursor(capsys):
    with patch.object(sys, 'argv', ['main.py']), patch.object(boat.time, 'sleep', side_effect=KeyboardInterrupt):
        boat.main()
    assert '\x1b[?25h' in capsys.readouterr().out
