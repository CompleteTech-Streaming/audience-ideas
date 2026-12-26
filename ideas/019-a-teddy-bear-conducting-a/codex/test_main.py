import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def test_frames_fit_and_move():
    frames = [main.picture(i) for i in range(2)]
    assert frames[0] != frames[1]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'THE LITTLE BRASS BAND' in lines[0]
        assert '\x1b[38;5;' in frame


def test_once_completes_with_colored_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stderr == ''
    assert result.stdout.rstrip('\n') == main.picture()


def test_interrupt_restores_cursor(capsys):
    with patch.object(main.time, 'sleep', side_effect=KeyboardInterrupt):
        main.main([])
    output = capsys.readouterr().out
    assert '\x1b[?25l' in output
    assert output.endswith(main.RESET + '\x1b[?25h\n')
