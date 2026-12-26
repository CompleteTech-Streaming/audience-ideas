import importlib.util
from pathlib import Path
import re
import subprocess
import sys
from unittest import mock

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('farm', PATH)
farm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(farm)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_finished_picture_fits_and_has_lights():
    picture = farm.scene(finished=True)
    lines = plain(picture).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert 'EVERGREEN HOLLOW' in lines[0]
    assert '●' in picture and '\x1b[' in picture


def test_growth_and_twinkle():
    early = plain(farm.scene(0))
    mature = plain(farm.scene(30))
    assert early.count('♠') < mature.count('♠')
    assert farm.scene(30) != farm.scene(31)


def test_canvas_clips_at_edges():
    canvas = farm.Canvas()
    canvas.put(-2, 0, 'abcd', 'red')
    canvas.put(59, 17, 'xyz', 'blue')
    canvas.put(0, 18, 'outside')
    lines = plain(canvas.render()).splitlines()
    assert lines[0].startswith('cd')
    assert lines[17].endswith('x')
    assert all(len(line) <= 60 for line in lines)


def test_once_cli():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert result.stdout == farm.scene(finished=True) + '\n'
    assert result.stderr == ''


def test_interrupt_restores_cursor():
    with mock.patch.object(farm.time, 'sleep', side_effect=KeyboardInterrupt), \
         mock.patch.object(farm.sys, 'stdout') as output:
        farm.main([])
    assert '\x1b[?25h' in ''.join(call.args[0] for call in output.write.call_args_list)
