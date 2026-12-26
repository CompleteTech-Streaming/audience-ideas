import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_wobble():
    frames = [plain(main.picture(i)) for i in range(8)]
    for frame in frames:
        lines = frame.splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'THE WOBBLY PRESENT WORKSHOP' in frame
    assert len(set(frames)) >= 4


def test_canvas_clips_at_edges():
    canvas = main.Canvas()
    canvas.text(-2, 0, 'abcd')
    canvas.text(59, 17, 'xyz')
    canvas.text(0, 18, 'outside')
    lines = plain(canvas.render()).splitlines()
    assert lines[0].startswith('cd')
    assert lines[17].endswith('x')
    assert all(len(line) <= 60 for line in lines)


def test_once_command():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert 'wobble, wobble!' in result.stdout
    assert not result.stderr
