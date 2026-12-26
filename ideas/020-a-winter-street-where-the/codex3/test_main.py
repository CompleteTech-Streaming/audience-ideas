import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_picture_fits_and_lamps_light_in_order():
    for lit in range(4):
        lines = plain(main.picture(lit)).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert [lines[6][x] for x in main.LAMP_X] == ['●'] * lit + ['·'] * (3 - lit)
    assert plain(main.picture(-1)) == plain(main.picture(0))
    assert plain(main.picture(9)) == plain(main.picture(3))


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert result.stdout.count('●') == 3
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, 'sleep', interrupt)
    main.main([])
    output = capsys.readouterr().out
    assert '\x1b[?25l' in output
    assert output.endswith('\x1b[0m\x1b[?25h\n')
