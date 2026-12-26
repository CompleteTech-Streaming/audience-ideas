import importlib.util
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('rooftop', PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_loop():
    for frame in range(25):
        rows = plain(scene.picture(frame)).splitlines()
        assert len(rows) == 18
        assert all(len(row) <= 60 for row in rows)
        assert any('o.o' in row for row in rows)
        assert any('====' in row for row in rows)
    assert scene.picture(0) == scene.picture(25)
    assert scene.picture(0) != scene.picture(1)


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert 'ROOFTOP RUN' in plain(result.stdout)
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(PATH)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=2)
        assert process.returncode == 0
        assert '\x1b[?25h' in out
        assert not err
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
