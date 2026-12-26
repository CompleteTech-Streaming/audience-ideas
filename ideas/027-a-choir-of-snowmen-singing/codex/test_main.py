import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('snow_choir', PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')


def test_frames_fit_and_change():
    frames = [scene.frame(tick) for tick in range(12)]
    for frame in frames:
        rows = ANSI.sub('', frame).splitlines()
        assert len(rows) == 18
        assert all(len(row) <= 60 for row in rows)
        assert 'THE LITTLE SNOW CHOIR' in rows[0]
        assert rows[8].count('•') == 6
    assert frames[0] != frames[1]


def test_once_finishes_with_coloured_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert 'a carol in the snow' in result.stdout
    assert '\x1b[?25l' not in result.stdout
    assert result.stderr == ''


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(scene.time, 'sleep', interrupt)
    scene.main([])
    output = capsys.readouterr().out
    assert '\x1b[?25l' in output
    assert output.endswith(scene.RESET + '\x1b[?25h\n')
