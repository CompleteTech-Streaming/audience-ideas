import importlib.util
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('winter_train', HERE / 'main.py')
train = importlib.util.module_from_spec(spec)
spec.loader.exec_module(train)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(picture):
    return ANSI.sub('', picture)


def test_frames_fit_and_change():
    for tick in (0, 1, 20, 35, 36, 1000):
        picture = train.frame(tick)
        rows = plain(picture).splitlines()
        assert len(rows) == 18
        assert all(len(row) <= 60 for row in rows)
        assert '\x1b[' in picture
        assert 'FROZEN RIVER' in rows[16]
    assert train.frame(0) != train.frame(1)


def test_once_exits_with_picture():
    result = subprocess.run([sys.executable, str(HERE / 'main.py'), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert len(plain(result.stdout).splitlines()) == 18
    assert 'WINTER EXPRESS' in result.stdout
    assert '\x1b[' in result.stdout


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(HERE / 'main.py')],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(0.2)
    process.send_signal(signal.SIGINT)
    out, err = process.communicate(timeout=2)
    assert process.returncode == 0, err
    assert b'\x1b[?25h' in out
