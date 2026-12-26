import importlib.util
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('parade', PATH)
parade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parade)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_change():
    first, second = parade.frame(0), parade.frame(1)
    assert first != second
    for image in (first, second):
        lines = ANSI.sub('', image).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert 'TOY PARADE' in lines[1]
        assert any('[====]' in line for line in lines)


def test_once_prints_color_and_exits():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'TOY PARADE' in result.stdout
    assert not result.stderr


def test_ctrl_c_restores_cursor():
    process = subprocess.Popen([sys.executable, str(PATH)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        output, error = process.communicate(timeout=2)
        assert process.returncode == 0
        assert '\x1b[?25h' in output
        assert not error
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
