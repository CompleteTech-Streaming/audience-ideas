import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(text):
    return ANSI.sub("", text)


def test_frames_fit_and_include_ornament():
    for step in range(4):
        picture = main.frame(step)
        lines = plain(picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert sum(line.count("(o)") for line in lines) == 1
        assert "\x1b[38;5;203m" in picture
    assert main.frame(0) != main.frame(3)
    assert main.frame(99) == main.frame(3)


def test_once_prints_finished_picture():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == main.frame(3) + "\n"
    assert result.stderr == ""


def test_interrupt_restores_cursor(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, "sleep", interrupt)
    main.main()
    assert capsys.readouterr().out.endswith(main.RESET + "\033[?25h\n")
