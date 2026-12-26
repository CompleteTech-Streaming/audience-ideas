import contextlib
import io
from pathlib import Path
import re
import subprocess
import sys
from unittest import mock

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_move():
    for frame in range(56):
        lines = ANSI.sub("", main.picture(frame)).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
    assert main.picture(0) != main.picture(1)
    assert main.picture(0) == main.picture(28)


def test_finished_picture_fits_and_is_coloured():
    image = main.picture(finished=True)
    lines = ANSI.sub("", image).splitlines()
    assert len(lines) <= 18
    assert max(map(len, lines)) <= 60
    assert "FINISH!" in image
    assert "\x1b[38;5;" in image


def test_once_command():
    result = subprocess.run(
        [sys.executable, str(Path(main.__file__)), "--once"],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert "FINISH!" in result.stdout
    assert "\x1b[38;5;" in result.stdout
    assert result.stderr == ""


def test_interrupt_restores_cursor():
    output = io.StringIO()
    with contextlib.redirect_stdout(output), mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
        main.main([])
    assert "\x1b[?25l" in output.getvalue()
    assert output.getvalue().endswith("\x1b[0m\x1b[?25h\n")
