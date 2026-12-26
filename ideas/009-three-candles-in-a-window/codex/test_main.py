import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;]*m')
SCRIPT = Path(__file__).with_name('main.py')


def plain(frame):
    return ANSI.sub('', frame)


def test_frame_dimensions_and_candles():
    for tick in range(3):
        rows = plain(main.picture(tick)).splitlines()
        assert len(rows) <= 18
        assert all(len(row) <= 60 for row in rows)
        assert sum(row.count('┌─┐') for row in rows) == 3
        assert '/\\   /\\' in '\n'.join(rows)
    assert main.picture(0) != main.picture(1)


def test_once_prints_color_and_exits_promptly():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert plain(result.stdout).count('┌─┐') == 3
    assert result.stderr == ''


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, 'sleep', interrupt)
    main.main([])
    assert '\x1b[?25h' in capsys.readouterr().out
