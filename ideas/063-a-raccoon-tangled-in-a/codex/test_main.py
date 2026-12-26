import contextlib
import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT = Path(__file__).with_name("main.py")


def test_frames_fit_and_twinkle():
    first = main.render_frame(0)
    second = main.render_frame(1)
    assert first != second
    assert ANSI.sub("", first) == ANSI.sub("", second)
    lines = ANSI.sub("", first).splitlines()
    assert len(lines) <= 18
    assert max(map(len, lines)) <= 60
    assert "●" in first
    assert "\x1b[" in first


def test_once_command():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == main.render_frame() + "\n"
    assert result.stderr == ""


def test_interrupt_restores_cursor():
    out = io.StringIO()
    with contextlib.redirect_stdout(out), mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
        main.main([])
    assert "\x1b[?25l" in out.getvalue()
    assert out.getvalue().endswith(main.RESET + "\x1b[?25h\n")
