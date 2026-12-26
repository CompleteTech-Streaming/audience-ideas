import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def plain(picture):
    return ANSI.sub('', picture)


def test_frames_fit_and_travel_in_both_directions():
    frames = [plain(main.frame(t)) for t in range(64)]
    for picture in frames:
        lines = picture.splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert "'--___--'" in picture
        assert '____________________________________________________' in picture
    def sack_x(t):
        return next(line.index("'--___--'") for line in frames[t].splitlines() if "'--___--'" in line)
    assert sack_x(0) < sack_x(32) > sack_x(63)
    assert frames[0] != frames[2]


def test_canvas_clips_out_of_bounds():
    canvas = main.Canvas()
    canvas.put(-2, 0, 'abcd', 'red')
    canvas.put(57, 17, 'xyz', 'red')
    canvas.put(0, 18, 'outside')
    lines = plain(canvas.render()).splitlines()
    assert lines[0].startswith('cd')
    assert lines[17].endswith('x')


def test_once_exits_with_color_and_one_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert 'THE LITTLE SACK EXPRESS' in result.stdout
    assert not result.stderr


def test_interrupt_restores_terminal():
    with mock.patch.object(sys, 'argv', ['main.py']), mock.patch('main.time.sleep', side_effect=KeyboardInterrupt), mock.patch('sys.stdout') as out:
        main.main()
    written = ''.join(call.args[0] for call in out.write.call_args_list)
    assert '\x1b[?25l' in written
    assert written.endswith('\x1b[0m\x1b[?25h\x1b[?1049l')
