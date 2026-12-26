import importlib.util
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import patch

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('snowman', PATH)
snowman = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snowman)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def test_frames_fit_and_have_three_ornaments():
    for tick in range(24):
        picture = snowman.frame(tick)
        lines = ANSI.sub('', picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert sum(line.count("'") for line in lines) == 3
        assert '\x1b[91m' in picture and '\x1b[92m' in picture
    assert snowman.frame(0) == snowman.frame(24)
    assert snowman.frame(0) != snowman.frame(1)


def test_once_finishes_and_prints_color():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'SNOW DAY SHOW' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18


def test_interrupt_restores_cursor(capsys):
    with patch.object(snowman.time, 'sleep', side_effect=KeyboardInterrupt):
        snowman.main([])
    output = capsys.readouterr().out
    assert '\x1b[?25l' in output
    assert output.endswith('\x1b[0m\x1b[?25h\n')
