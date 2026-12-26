import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT = Path(__file__).with_name("main.py")


def plain(picture):
    return ANSI.sub("", picture)


def test_frames_fit_and_dance():
    frames = [plain(main.frame(step)) for step in range(4)]
    assert len(set(frames)) == 4
    assert plain(main.frame(4)) == frames[0]
    for picture in frames:
        lines = picture.splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert all(len(lines[row]) == 45 and lines[row].endswith("|") for row in (8, 9, 10))


def test_once_is_coloured_and_exits():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "THE DANCING CRUMB" in plain(result.stdout)
    assert len(plain(result.stdout).splitlines()) <= 18
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, "sleep", interrupt)
    main.main([])
    output = capsys.readouterr().out
    assert "\033[?25l" in output
    assert output.endswith(main.RESET + "\033[?25h\n")
