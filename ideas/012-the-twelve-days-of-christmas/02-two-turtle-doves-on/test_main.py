import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_keep_both_doves():
    for offset in (-2, -1, 0, 1, 2):
        frame = main.picture(offset)
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '(o )' in lines[9] and '( o)' in lines[9]
        assert '♥' in frame


def test_once_prints_color_and_exits():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'TWO TURTLE DOVES' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, 'sleep', interrupt)
    main.main([])
    assert '\x1b[?25h' in capsys.readouterr().out
