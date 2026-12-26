import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')


def plain(frame):
    return ANSI.sub('', frame)


def test_frames_fit_and_reveal_the_reindeer():
    for progress in (-1, 0, .5, 1, 2):
        lines = plain(main.render(progress)).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
    assert '@' not in plain(main.render(0))
    assert '@' in plain(main.render(1))
    assert main.render(2) == main.render(1)
    assert main.render(-1) == main.render(0)


def test_once_is_coloured_and_finishes():
    result = subprocess.run(
        [sys.executable, str(Path(main.__file__)), '--once'],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert '\x1b[' in result.stdout
    assert plain(result.stdout).rstrip() == plain(main.render()).rstrip()
    assert not result.stderr


def test_interrupt_restores_cursor():
    with mock.patch.object(main.time, 'sleep', side_effect=KeyboardInterrupt), mock.patch.object(main.sys, 'stdout') as out:
        main.animate()
    assert main.SHOW in ''.join(call.args[0] for call in out.write.call_args_list)
