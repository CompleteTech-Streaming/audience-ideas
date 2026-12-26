import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('bakery', PATH)
bakery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bakery)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def test_frames_fit_and_change():
    frames = [bakery.render(i) for i in range(12)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert 'GINGERBREAD' in frame and 'OVEN' in frame
        assert '\x1b[' in frame


def test_once_exits_with_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout.rstrip('\n') == bakery.render(0)
    assert not result.stderr


def test_animation_restores_cursor_on_interrupt(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['main.py'])
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(bakery.time, 'sleep', interrupt)
    bakery.main()
    output = capsys.readouterr().out
    assert '\x1b[?25l' in output and '\x1b[?25h' in output
