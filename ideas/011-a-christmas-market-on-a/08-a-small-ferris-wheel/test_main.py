import importlib.util
import pathlib
import re
import subprocess
import sys

PATH = pathlib.Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('wheel', PATH)
wheel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wheel)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_have_eight_cabins():
    for frame in range(48):
        picture = wheel.render(frame)
        rows = plain(picture).splitlines()
        assert len(rows) == 18
        assert all(len(row) <= 60 for row in rows)
        assert picture.count('╰─╯') == 8
        assert all(color in picture for color in wheel.COLORS)
    assert wheel.render(0) != wheel.render(1)


def test_once_runs_and_prints_coloured_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'THE LITTLE WHEEL' in plain(result.stdout)
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr
