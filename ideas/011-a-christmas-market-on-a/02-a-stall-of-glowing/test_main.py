import importlib.util
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('star_stall', PATH)
stall = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stall)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_animate():
    frames = [stall.frame(tick) for tick in range(8)]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'PAPER  STARS' in lines[5]
        assert '✦' in frame
    assert frames[0] != frames[1]
    assert frames[0] != frames[2]  # the stars change colour


def test_once_finishes_with_colour():
    result = subprocess.run([sys.executable, str(PATH), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert result.stderr == ''


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(PATH)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=2)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    assert process.returncode == 0
    assert '\x1b[?25h' in stdout
    assert stderr == ''
