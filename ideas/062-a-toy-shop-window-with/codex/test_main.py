import importlib.util
import re
import subprocess
import sys
from pathlib import Path

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('toy_window', PATH)
window = importlib.util.module_from_spec(spec)
spec.loader.exec_module(window)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def plain(frame):
    return ANSI.sub('', window.picture(frame))


def test_frames_fit_and_keep_window_borders():
    for frame in range(65):
        rows = plain(frame).splitlines()
        assert len(rows) == 18
        assert all(len(row) == 58 for row in rows)
        assert all(row[0] == '║' and row[-1] == '║' for row in rows[3:16])
        assert rows[0].startswith('╔') and rows[-1].endswith('╝')


def test_train_moves_and_tops_spin():
    first, second = plain(24).splitlines(), plain(25).splitlines()
    assert first[13] != second[13]
    assert first[8:11] != second[8:11]
    assert plain(24) == plain(24 + 260)


def test_once_prints_coloured_picture_and_exits():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert ANSI.sub('', result.stdout).rstrip('\n') == plain(24)
    assert result.stderr == ''
