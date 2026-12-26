import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('winter_street', PATH)
street = importlib.util.module_from_spec(spec)
spec.loader.exec_module(street)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def test_frames_fit_and_lamps_light_in_order():
    for count in range(5):
        frame = street.picture(count)
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert lines[9].count('◈') == count
        assert lines[9].count('◇') == 4 - count
        assert [lines[9][x] for x in (8, 22, 37, 52)] == ['◈'] * count + ['◇'] * (4 - count)


def test_once_exits_with_colored_finished_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert ANSI.sub('', result.stdout).count('◈') == 4
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert result.stderr == ''
