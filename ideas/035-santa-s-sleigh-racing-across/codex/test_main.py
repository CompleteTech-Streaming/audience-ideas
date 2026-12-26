import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('santa_scene', PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_move():
    frames = [plain(scene.frame(t)) for t in range(50)]
    assert len(set(frames)) > 10
    for frame in frames:
        lines = frame.splitlines()
        assert len(lines) == 17
        assert all(len(line) <= 59 for line in lines)
        assert lines[-1] == '~' * 59


def test_canvas_clips_and_preserves_underlying_spaces():
    canvas = scene.Canvas()
    canvas.text(-2, 0, 'ABCDE', 'star')
    canvas.text(58, 0, 'XY', 'star')
    canvas.text(0, -1, 'bad', 'star')
    canvas.text(0, 17, 'bad', 'star')
    assert plain(canvas.render()).splitlines()[0] == 'CDE' + ' ' * 55 + 'X'


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 17
    assert '_===_' in result.stdout
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(scene.time, 'sleep', interrupt)
    scene.main([])
    assert '\x1b[?25h' in capsys.readouterr().out
