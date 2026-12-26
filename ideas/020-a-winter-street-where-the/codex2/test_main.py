import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def plain(frame):
    return ANSI.sub('', frame)


def test_frames_fit_and_lamps_light_in_order():
    for lamps in range(4):
        frame = plain(main.picture(lamps, tick=2))
        lines = frame.splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert lines[6].count('◆') == lamps
        for i, x in enumerate((13, 29, 47)):
            assert lines[6][x] == ('◆' if i < lamps else '·')


def test_canvas_clips_at_edges():
    canvas = main.Canvas()
    canvas.put(-1, 0, 'abc', 'snow')
    canvas.put(59, 17, 'xyz', 'snow')
    canvas.put(0, 18, 'ignored', 'snow')
    lines = plain(canvas.render()).splitlines()
    assert lines[0].startswith('bc')
    assert lines[17].endswith('x')


def test_once_exits_with_coloured_finished_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert plain(result.stdout).count('◆') == 3
    assert len(plain(result.stdout).splitlines()) == 18
