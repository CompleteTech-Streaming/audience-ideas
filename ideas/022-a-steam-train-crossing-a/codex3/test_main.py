import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def test_frames_fit_and_change():
    frames = [main.picture(i) for i in (0, 1, 36)]
    assert len(set(frames)) == 3
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) == 60 for line in lines)
        assert '====' in lines[10]


def test_once_exits_with_coloured_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, 'sleep', interrupt)
    main.main([])
    assert capsys.readouterr().out.endswith('\x1b[0m\x1b[?25h\n')
