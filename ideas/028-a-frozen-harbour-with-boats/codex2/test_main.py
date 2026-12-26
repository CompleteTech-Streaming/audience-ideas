import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def plain(text):
    return ANSI.sub('', text)


def test_scene_fits_and_animation_preserves_picture():
    first = main.render(0)
    second = main.render(1)
    assert first != second
    assert plain(first) == plain(second)
    lines = plain(first).splitlines()
    assert len(lines) <= 18
    assert max(map(len, lines)) <= 60
    assert sum(line.count('o') for line in lines[7:13]) >= 20


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert plain(result.stdout).splitlines() == list(main.SCENE)
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, 'sleep', interrupt)
    main.main([])
    output = capsys.readouterr().out
    assert '\x1b[?25l' in output
    assert output.endswith('\x1b[0m\x1b[?25h\n')
