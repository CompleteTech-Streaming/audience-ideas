import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [main.frame(tick) for tick in range(6)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub("", frame).split("\n")
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert "><((°>" in frame
        assert "A LITTLE FISHMAS" in frame
        assert "\033[" in frame


def test_once_cli():
    result = subprocess.run(
        [sys.executable, str(Path(main.__file__)), "--once"],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert result.stdout == main.frame() + "\n"
    assert not result.stderr


def test_interrupt_restores_cursor(capsys):
    with patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
        main.main([])
    output = capsys.readouterr().out
    assert main.HIDE in output
    assert output.endswith(main.RESET + main.SHOW + "\n")
