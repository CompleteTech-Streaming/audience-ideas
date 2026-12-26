import importlib.util
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

SCRIPT = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('festival', SCRIPT)
festival = importlib.util.module_from_spec(spec)
spec.loader.exec_module(festival)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_change():
    frames = [festival.picture(n) for n in (0, 3, 12, 999)]
    assert frames[0] != frames[1]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'L A N T E R N' in lines[2]


def test_canvas_clips_at_edges():
    canvas = festival.Canvas()
    canvas.put(-2, 0, 'abcd', 'gold')
    canvas.put(58, 17, 'xyz', 'gold')
    canvas.put(0, -1, 'ignored', 'gold')
    lines = ANSI.sub('', canvas.render()).splitlines()
    assert lines[0] == 'cd'
    assert lines[17].endswith('x')
    assert len(lines[17]) == 59


def test_once_runs_in_color():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        time.sleep(0.3)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b'\x1b[?25h' in out
        assert not err
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
